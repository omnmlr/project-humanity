#!/usr/bin/env python3
"""Single-steward, offline source-audit coordination prototype (Python 3.10+)."""
import argparse
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import time
from urllib.parse import urlsplit

SCHEMA = """
CREATE TABLE IF NOT EXISTS actor(
 id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('human','agent')),
 domain TEXT NOT NULL, skills TEXT NOT NULL, steward INTEGER NOT NULL CHECK(steward IN (0,1))
);
CREATE TABLE IF NOT EXISTS task(
 id TEXT PRIMARY KEY, question TEXT NOT NULL, source TEXT NOT NULL, locator TEXT NOT NULL,
 edition_sha256 TEXT, unit TEXT NOT NULL, skill TEXT NOT NULL, minutes INTEGER NOT NULL CHECK(minutes > 0),
 priority INTEGER NOT NULL, revision INTEGER NOT NULL DEFAULT 1 CHECK(revision > 0)
);
CREATE TABLE IF NOT EXISTS revision(
 task TEXT REFERENCES task(id), version INTEGER NOT NULL CHECK(version > 0),
 steward TEXT REFERENCES actor(id), reason TEXT,
 PRIMARY KEY(task,version)
);
CREATE TABLE IF NOT EXISTS lease(
 task TEXT NOT NULL, version INTEGER NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('extract','review')),
 actor TEXT NOT NULL REFERENCES actor(id), expires INTEGER NOT NULL,
 code TEXT NOT NULL UNIQUE,
 PRIMARY KEY(task,version,role),
 FOREIGN KEY(task,version) REFERENCES revision(task,version)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_lease_per_actor ON lease(actor);
CREATE TABLE IF NOT EXISTS receipt(
 task TEXT NOT NULL, version INTEGER NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('extract','review')),
 actor TEXT NOT NULL REFERENCES actor(id),
 outcome TEXT NOT NULL CHECK(outcome IN ('value','not-found','unreadable')),
 value TEXT, submitted INTEGER NOT NULL,
 PRIMARY KEY(task,version,role),
 FOREIGN KEY(task,version) REFERENCES revision(task,version),
 CHECK((outcome = 'value') = (value IS NOT NULL))
);
"""

COMPARISON_SCHEMA = """
CREATE TABLE IF NOT EXISTS comparison(
 left_task TEXT NOT NULL REFERENCES task(id), right_task TEXT NOT NULL REFERENCES task(id),
 PRIMARY KEY(left_task,right_task), CHECK(left_task < right_task)
);
CREATE TABLE IF NOT EXISTS comparison_history(
 left_task TEXT NOT NULL, right_task TEXT NOT NULL,
 left_version INTEGER NOT NULL, right_version INTEGER NOT NULL, snapshot TEXT NOT NULL,
 PRIMARY KEY(left_task,right_task,left_version,right_version),
 FOREIGN KEY(left_task,right_task) REFERENCES comparison(left_task,right_task),
 FOREIGN KEY(left_task,left_version) REFERENCES revision(task,version),
 FOREIGN KEY(right_task,right_version) REFERENCES revision(task,version)
);
"""
SCHEMA_VERSION = 2

class WorkflowError(ValueError):
    pass

def safe_id(value):
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", value):
        raise argparse.ArgumentTypeError("use 1–64 lowercase ASCII letters, numbers and hyphens; start with a letter")
    return value

def short(value):
    if not value.strip() or len(value) > 400 or any(not c.isprintable() for c in value):
        raise argparse.ArgumentTypeError("use 1–400 printable characters")
    return value.strip()

def positive(value):
    try:
        n = int(value)
    except ValueError:
        n = 0
    if not 1 <= n <= 1440:
        raise argparse.ArgumentTypeError("minutes must be between 1 and 1440")
    return n

def source_url(value):
    short(value)
    try:
        parsed = urlsplit(value)
        if parsed.scheme == "https" and parsed.hostname and not any(
            (parsed.username, parsed.password, parsed.query, "\\" in value, any(c.isspace() for c in value))
        ):
            return value
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("use a public HTTPS source URL without credentials or query strings")

def edition_digest(value):
    if not re.fullmatch(r"[0-9a-f]{64}",value):
        raise argparse.ArgumentTypeError("supply the 64 lowercase hexadecimal digits of the source SHA-256")
    return value

def number(value):
    if not re.fullmatch(r"-?[0-9]{1,24}(?:[.][0-9]{1,16})?", value):
        raise WorkflowError("value must be a finite decimal, without separators or exponents")
    try:
        d = Decimal(value)
    except InvalidOperation as exc:
        raise WorkflowError("invalid numeric value") from exc
    # Avoid Decimal.normalize(): the ambient context may round high precision values.
    s = format(d, "f")
    return "0" if d == 0 else s.rstrip("0").rstrip(".") if "." in s else s

def result(receipts):
    if "review" not in receipts:
        return "awaiting-review" if "extract" in receipts else "open"
    a, b = receipts["extract"], receipts["review"]
    if "unreadable" in (a["outcome"], b["outcome"]):
        return "inconclusive"
    if (a["outcome"], a["value"]) != (b["outcome"], b["value"]):
        return "contested"
    return "source-checked" if a["outcome"] == "value" else "source-not-found"

@contextmanager
def open_db(path, create=False, write=False):
    if not create and not Path(path).is_file():
        raise WorkflowError("database is not initialized; run init first")
    conn = sqlite3.connect(path, isolation_level=None, timeout=10)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if create and not version:
            tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            if tables:
                raise WorkflowError("refusing to initialize a non-empty unknown database")
            conn.executescript("BEGIN IMMEDIATE;" + SCHEMA + COMPARISON_SCHEMA +
                               f"PRAGMA user_version = {SCHEMA_VERSION}; COMMIT;")
        elif create and version == 1:
            conn.executescript("BEGIN IMMEDIATE; ALTER TABLE task ADD COLUMN edition_sha256 TEXT;" +
                               COMPARISON_SCHEMA + f"PRAGMA user_version = {SCHEMA_VERSION}; COMMIT;")
        elif version == 1:
            raise WorkflowError("database schema 1; back up the local database, then rerun init to upgrade")
        elif version != SCHEMA_VERSION:
            raise WorkflowError("unsupported database schema version")
        if not create:
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield conn
        if conn.in_transaction:
            conn.commit()
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()

def require_row(c, sql, args, msg):
    row = c.execute(sql, args).fetchone()
    if row is None:
        raise WorkflowError(msg)
    return row

def actor(c, identity):
    return require_row(c, "SELECT * FROM actor WHERE id=?", (identity,), "unknown actor")

def task(c, identity):
    return require_row(c, "SELECT * FROM task WHERE id=?", (identity,), "unknown task")

def get_receipts(c, tid, rev):
    return {r["role"]: dict(r) for r in c.execute(
        """SELECT r.role,r.outcome,r.value,r.actor,a.kind,r.submitted
        FROM receipt r JOIN actor a ON a.id=r.actor
        WHERE r.task=? AND r.version=? ORDER BY r.role""", (tid, rev)
    )}

def card(t):
    return {k: t[k] for k in ("id","revision","question","source","edition_sha256","locator","unit","skill","minutes")}

def compare(c, first, second):
    members = [{"task":t["id"],"revision":t["revision"],"locator":t["locator"]} for t in (first,second)]
    out = {"members":members, "unit":first["unit"], "source":first["source"],
           "edition_sha256":first["edition_sha256"],
           "edition_basis":"operator-supplied-sha256" if first["edition_sha256"] else "source-url-only-not-byte-pinned",
           "evidence_scope":"distinct locators in one source; neither value adjudicated"}
    values = []
    for t in (first,second):
        receipts = get_receipts(c,t["id"],t["revision"])
        if result(receipts) != "source-checked":
            return {**out,"status":"awaiting-comparable-readings","claim_hold":True}
        values.append(receipts["extract"]["value"])
    agreement = values[0] == values[1]
    return {**out,"status":"within-source-agreement" if agreement else "within-source-conflict",
            "claim_hold":not agreement,"readings":[{**m,"value":v} for m,v in zip(members,values)]}

def linked_comparison(c, pair):
    first,second=(task(c,k) for k in pair)
    return compare(c,first,second)

def archive_comparisons(c, changed):
    for p in c.execute("SELECT * FROM comparison WHERE left_task=? OR right_task=?",(changed,changed)).fetchall():
        pair = (p["left_task"],p["right_task"])
        old = linked_comparison(c,pair)
        c.execute("INSERT INTO comparison_history VALUES(?,?,?,?,?)", (
            *pair,*(m["revision"] for m in old["members"]),json.dumps(old)))

def comparison_registry(c):
    rows=[]
    for p in c.execute("SELECT * FROM comparison ORDER BY left_task,right_task").fetchall():
        pair=(p["left_task"],p["right_task"])
        history=[json.loads(r["snapshot"]) for r in c.execute(
            """SELECT snapshot FROM comparison_history WHERE left_task=? AND right_task=?
            ORDER BY left_version,right_version""",pair)]
        rows.append({"task_ids":list(pair),"current":linked_comparison(c,pair),"history":history})
    return rows

def dispatch(c, a):
    cmd = a.command
    now = int(time.time())
    if cmd == "init":
        return {"schema":SCHEMA_VERSION}
    if cmd == "register":
        c.execute("INSERT INTO actor VALUES(?,?,?,?,?)", (
            a.actor, a.kind, a.domain, json.dumps(sorted(set(a.skill))), int(a.steward)))
        return {"actor":a.actor, "kind":a.kind}
    if cmd == "add-task":
        c.execute("""INSERT INTO task(id,question,source,edition_sha256,locator,unit,skill,minutes,priority)
         VALUES(?,?,?,?,?,?,?,?,?)""", (a.task,a.question,a.source,a.edition_sha256,a.locator,a.unit,a.skill,a.minutes,a.priority))
        c.execute("INSERT INTO revision(task,version) VALUES(?,1)", (a.task,))
        return {"task":a.task, "revision":1, "status":"open"}
    if cmd in ("take","submit","reopen"):
        c.execute("DELETE FROM lease WHERE expires <= ?", (now,))
    if cmd == "take":
        who = actor(c, a.actor)
        ongoing = c.execute("SELECT * FROM lease WHERE actor=?", (a.actor,)).fetchone()
        if ongoing:
            if a.role and ongoing["role"] != a.role:
                raise WorkflowError("an assignment for the other role is already active")
            return {**card(task(c, ongoing["task"])), "role":ongoing["role"], "expires":ongoing["expires"], "intake_code":ongoing["code"]}
        skills = set(json.loads(who["skills"]))
        rows = c.execute("""SELECT t.*,e.actor AS extractor,u.domain AS extractor_domain,v.actor AS reviewer,
                     el.actor AS extract_claim,vl.actor AS review_claim
            FROM task t
            LEFT JOIN receipt e ON e.task=t.id AND e.version=t.revision AND e.role='extract'
            LEFT JOIN actor u ON u.id=e.actor
            LEFT JOIN receipt v ON v.task=t.id AND v.version=t.revision AND v.role='review'
            LEFT JOIN lease el ON el.task=t.id AND el.version=t.revision AND el.role='extract'
            LEFT JOIN lease vl ON vl.task=t.id AND vl.version=t.revision AND vl.role='review'
            WHERE t.minutes<=? ORDER BY t.priority DESC,t.minutes,t.id""", (a.minutes,)).fetchall()
        candidates = []
        for t in rows:
            if t["skill"] not in skills:
                continue
            if t["extractor"] is None and not t["extract_claim"] and a.role in (None,"extract"):
                candidates.append(("extract",t))
            elif (t["extractor"] is not None and t["reviewer"] is None and not t["review_claim"]
                  and t["extractor"] != a.actor and t["extractor_domain"] != who["domain"]
                  and a.role in (None,"review")):
                candidates.append(("review",t))
        if candidates:
            # Finish existing evidence before starting equally qualified new work.
            role, t = min(candidates,key=lambda p:(p[0] != "review",-p[1]["priority"],p[1]["minutes"],p[1]["id"]))
            expires = now + max(300, a.minutes*60+300)
            code = "ph-" + secrets.token_urlsafe(18)
            c.execute("INSERT INTO lease VALUES(?,?,?,?,?,?)",(t["id"],t["revision"],role,a.actor,expires,code))
            return {**card(t), "role":role, "expires":expires, "intake_code":code}
        return {"status":"no-matching-task"}
    if cmd == "submit":
        who = actor(c, a.actor)
        t = task(c, a.task)
        if t["revision"] != a.revision:
            raise WorkflowError("the form belongs to a stale revision")
        require_row(c, "SELECT * FROM lease WHERE task=? AND version=? AND role=? AND actor=? AND code=?",
                    (a.task,a.revision,a.role,a.actor,a.intake_code), "no active matching assignment")
        prior = get_receipts(c, a.task,a.revision)
        if a.role == "review":
            original = prior.get("extract")
            if not original or original["actor"] == a.actor or actor(c,original["actor"])["domain"] == who["domain"]:
                raise WorkflowError("review requires a different extractor and declared independence domain")
        if (a.outcome == "value") != (a.value is not None):
            raise WorkflowError("supply --value only for outcome value")
        v = number(a.value) if a.value is not None else None
        c.execute("INSERT INTO receipt VALUES(?,?,?,?,?,?,?)", (a.task,a.revision,a.role,a.actor,a.outcome,v,now))
        c.execute("DELETE FROM lease WHERE task=? AND version=? AND role=?", (a.task,a.revision,a.role))
        return {"task":a.task,"revision":a.revision,"status":result(get_receipts(c,a.task,a.revision))}
    if cmd == "release":
        actor(c,a.actor)
        c.execute("DELETE FROM lease WHERE actor=? AND task=? AND version=? AND role=? AND code=?",
                  (a.actor,a.task,a.revision,a.role,a.intake_code))
        return {"released":bool(c.execute("SELECT changes()").fetchone()[0])}
    if cmd == "reopen":
        if not actor(c,a.actor)["steward"]:
            raise WorkflowError("only the steward can reopen a task")
        t = task(c,a.task)
        if t["revision"] != a.revision:
            raise WorkflowError("the form belongs to a stale revision")
        if c.execute("SELECT 1 FROM lease WHERE task=? AND version=?", (a.task,a.revision)).fetchone():
            raise WorkflowError("release or wait for active assignments before reopening")
        if not get_receipts(c,a.task,a.revision):
            raise WorkflowError("no prior receipt to correct")
        archive_comparisons(c,a.task)
        version = a.revision + 1
        c.execute("INSERT INTO revision VALUES(?,?,?,?)", (a.task,version,a.actor,a.reason))
        c.execute("UPDATE task SET revision=? WHERE id=?", (version,a.task))
        return {"task":a.task,"revision":version,"status":"open"}
    if cmd == "form":
        who = actor(c,a.actor)
        t = task(c,a.task)
        l = require_row(c,"SELECT * FROM lease WHERE task=? AND version=? AND actor=? AND expires>?",
                        (a.task,t["revision"],a.actor,now),"no active matching assignment")
        return {**card(t),"actor":who["id"],"role":l["role"],"intake_code":l["code"],"outcomes":["value","not-found","unreadable"]}
    if cmd in ("link-locators","compare-locators"):
        pair=tuple(sorted((a.first,a.second)))
        first,second=(task(c,k) for k in pair)
        if (any(first[k] != second[k] for k in ("question","source","unit","edition_sha256"))
                or first["locator"] == second["locator"]):
            raise WorkflowError("comparison requires matching question, exact source URL, digest if set, unit and distinct locators")
        if cmd == "link-locators":
            c.execute("INSERT OR IGNORE INTO comparison VALUES(?,?)",pair)
        else:
            require_row(c,"SELECT * FROM comparison WHERE left_task=? AND right_task=?",pair,
                        "comparison is not recorded; run link-locators first")
        return linked_comparison(c,pair)
    if cmd in ("status","export"):
        records = []
        comparisons = comparison_registry(c)
        constraints = {}
        for comp in comparisons:
            for tid in comp["task_ids"]:
                constraints.setdefault(tid,[]).append(comp["current"]["status"])
        for t in c.execute("SELECT * FROM task ORDER BY id"):
            revisions = []
            for rev in c.execute("SELECT * FROM revision WHERE task=? ORDER BY version",(t["id"],)):
                receipts = get_receipts(c,t["id"],rev["version"])
                item = {"version":rev["version"],"current":rev["version"]==t["revision"],
                        "status":result(receipts)}
                if cmd == "export":
                    # Unresolved individual receipts are withheld by default from shared output.
                    if "review" in receipts:
                        item["receipts"] = [ {k:r[k] for k in ("role","outcome","value","actor","kind")}
                            for r in receipts.values() ]
                    item["correction_reason"] = rev["reason"]
                revisions.append(item)
            linked = constraints.get(t["id"],[])
            claim_status = revisions[-1]["status"]
            if "within-source-conflict" in linked:
                claim_status = "hold-within-source-conflict"
            elif "awaiting-comparable-readings" in linked:
                claim_status = "hold-awaiting-comparison"
            elif linked:
                claim_status = "within-source-agreement"
            records.append({**card(t),"claim_status":claim_status,
                            "claim_hold":claim_status not in ("source-checked","within-source-agreement"),
                            "revisions":revisions})
        return {"schema":SCHEMA_VERSION,
                "evidence_scope":"two declared-independent readings of the same source, not independent source validation",
                "records":records,"comparisons":comparisons}
    raise WorkflowError("unknown command")

def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", default="humanity.sqlite3")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("init","status","export"):
        sub.add_parser(name)
    for name in ("link-locators","compare-locators"):
        q = sub.add_parser(name)
        q.add_argument("first",type=safe_id)
        q.add_argument("second",type=safe_id)
    q = sub.add_parser("register")
    q.add_argument("actor",type=safe_id)
    q.add_argument("--kind",required=True,choices=("human","agent"))
    q.add_argument("--domain",required=True,type=safe_id,help="Declare shared operator/sourcing lineage")
    q.add_argument("--skill",required=True,action="append",type=safe_id)
    q.add_argument("--steward",action="store_true",help="Local operator controlled")
    q = sub.add_parser("add-task")
    q.add_argument("task",type=safe_id)
    for key in ("question","locator","unit"):
        q.add_argument("--"+key,required=True,type=short)
    q.add_argument("--source",required=True,type=source_url)
    q.add_argument("--edition-sha256",type=edition_digest)
    q.add_argument("--skill",required=True,type=safe_id)
    q.add_argument("--minutes",required=True,type=positive)
    q.add_argument("--priority",type=int,default=0)
    q = sub.add_parser("take")
    q.add_argument("actor",type=safe_id)
    q.add_argument("--minutes",required=True,type=positive)
    q.add_argument("--role",choices=("extract","review"))
    for name in ("form","submit","release","reopen"):
        q = sub.add_parser(name)
        q.add_argument("actor",type=safe_id)
        q.add_argument("task",type=safe_id)
        if name != "form":
            q.add_argument("--revision",type=positive,required=True)
        if name in ("submit","release"):
            q.add_argument("--role",choices=("extract","review"),required=True)
            q.add_argument("--intake-code",required=True)
        if name == "submit":
            q.add_argument("--outcome",choices=("value","not-found","unreadable"),required=True)
            q.add_argument("--value")
        if name == "reopen":
            q.add_argument("--reason",choices=("wrong-cell","wrong-unit","source-restated","review-disputed","recheck"),required=True)
    return p

def main():
    a = parser().parse_args()
    os.umask(0o077)
    try:
        with open_db(a.db,a.command=="init",a.command not in ("status","export","form","compare-locators")) as conn:
            out = dispatch(conn, a)
        print(json.dumps(out,ensure_ascii=False,indent=2))
        return 0
    except (WorkflowError, sqlite3.Error) as exc:
        print("unavailable: " + str(exc), file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
