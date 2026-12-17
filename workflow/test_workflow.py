"""CLI acceptance cases, all receipts here are synthetic test data."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest

SCRIPT = Path(__file__).with_name("humanity.py")

class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name)/"work.sqlite"
        self.cli("init")
        for alias, kind, domain, skill in [
            ("alice","human","first","reading"),("assist","agent","first","reading"),
            ("bob","human","second","reading"),("other","human","third","math"),
            ("steward","human","fourth","reading")
        ]:
            self.cli("register",alias,"--kind",kind,"--domain",domain,"--skill",skill,
                     *(("--steward",) if alias=="steward" else ()))

    def invoke(self,*args):
        return [sys.executable,str(SCRIPT),"--db",str(self.db),*map(str,args)]

    def cli(self,*args,ok=True):
        p = subprocess.run(self.invoke(*args),text=True,capture_output=True)
        self.assertEqual(p.returncode,0 if ok else 2,p.stderr or p.stdout)
        return json.loads(p.stdout) if ok else p.stderr

    def make(self,tid="one",locator="Summary",minutes=3,priority=0,source="https://example.org/report",unit="NGN/kg",digest=None):
        return self.cli("add-task",tid,"--question","One dated regional mean","--source",source,
                 "--locator",locator,"--unit",unit,"--skill","reading","--minutes",minutes,"--priority",priority,
                 *(("--edition-sha256",digest) if digest else ()))

    def take(self,who,role=None,minutes=5):
        return self.cli("take",who,"--minutes",minutes,*(("--role",role) if role else ()))

    def submit(self,who,form,value=None,outcome="value",ok=True):
        return self.cli("submit",who,form["id"],"--revision",form["revision"],"--role",form["role"],
                        "--intake-code",form["intake_code"],"--outcome",outcome,
                        *(("--value",value) if value is not None else ()),ok=ok)

    def complete(self,value):
        e=self.take("alice","extract")
        self.submit("alice",e,value)
        r=self.take("bob","review")
        self.submit("bob",r,value)

    def test_distinct_reviewer_and_blind_intake(self):
        self.make()
        f=self.take("alice")
        self.assertEqual("extract",f["role"])
        self.assertEqual("awaiting-review",self.submit("alice",f,"2600.00")["status"])
        self.assertNotIn("2600",json.dumps(self.cli("export")))
        self.assertEqual("no-matching-task",self.take("assist","review")["status"])
        self.assertEqual("no-matching-task",self.take("alice","review")["status"])
        r=self.take("bob","review")
        self.assertNotIn("2600",json.dumps(self.cli("form","bob","one")))
        self.assertIn("no active matching",self.submit("alice",r,"2600",ok=False))
        self.assertEqual("source-checked",self.submit("bob",r,"2600")["status"])
        bundle=json.dumps(self.cli("export"))
        self.assertIn("2600",bundle)
        for secret in ("intake_code","first","second",f["intake_code"],r["intake_code"]):
            self.assertNotIn(secret,bundle)

    def test_disagreement_and_correction_survive(self):
        self.make()
        e=self.take("alice","extract")
        self.submit("alice",e,"100")
        r=self.take("bob","review")
        self.assertEqual("contested",self.submit("bob",r,"90")["status"])
        self.assertIn("only the steward",self.cli("reopen","alice","one","--revision",1,
                "--reason","recheck",ok=False))
        self.cli("reopen","steward","one","--revision",1,"--reason","wrong-cell")
        self.assertIn("stale revision", self.submit("alice",e,"90",ok=False))
        self.complete("90")
        versions=self.cli("export")["records"][0]["revisions"]
        self.assertEqual(["contested","source-checked"],[x["status"] for x in versions])
        self.assertEqual([False,True],[x["current"] for x in versions])
        self.assertEqual("wrong-cell",versions[1]["correction_reason"])

    def test_priority_skill_time_and_review_queue(self):
        self.make("high",minutes=10,priority=9)
        self.make("small",minutes=3)
        self.assertEqual("no-matching-task",self.take("other")["status"])
        f=self.take("alice",minutes=5)
        self.assertEqual("small",f["id"])
        self.assertEqual(f,self.take("alice"))
        self.submit("alice",f,"1")
        r=self.take("bob",minutes=20)
        self.assertEqual("review",r["role"])
        self.assertEqual("small",r["id"])
        self.assertEqual("high",self.take("alice",minutes=20)["id"])

    def test_expiry_prevents_stale_submission_after_reacquire(self):
        self.make()
        f=self.take("alice")
        with sqlite3.connect(self.db) as c:
            c.execute("UPDATE lease SET expires=?",(int(time.time())-1,))
        next_f=self.take("alice")
        self.assertNotEqual(f["intake_code"],next_f["intake_code"])
        self.assertIn("no active matching",self.submit("alice",f,"1",ok=False))
        self.submit("alice",next_f,"1")

    def test_negative_and_unreadable_are_distinct(self):
        self.make()
        self.submit("alice", self.take("alice"), outcome="not-found")
        self.assertEqual("source-not-found",self.submit("bob",self.take("bob"),outcome="not-found")["status"])
        self.make("two")
        self.submit("alice", self.take("alice"), outcome="not-found")
        self.assertEqual("inconclusive",self.submit("bob",self.take("bob"),outcome="unreadable")["status"])

    def test_simultaneous_leases_do_not_duplicate(self):
        self.make()
        with subprocess.Popen(self.invoke("take","alice","--minutes",5),stdout=subprocess.PIPE,text=True) as a, \
             subprocess.Popen(self.invoke("take","bob","--minutes",5),stdout=subprocess.PIPE,text=True) as b:
            both=[json.loads(p.communicate(timeout=10)[0]) for p in (a,b)]
        self.assertEqual(1,sum(x.get("role")=="extract" for x in both))
        self.assertEqual(1,sum(x.get("status")=="no-matching-task" for x in both))

    def test_publisher_conflict_distinct_from_reviewer_conflict(self):
        self.make("first","Summary")
        self.make("second","Panel")
        self.assertIn("not recorded",self.cli("compare-locators","first","second",ok=False))
        self.cli("link-locators","second","first")
        self.complete("2249.08")
        self.assertEqual("awaiting-comparable-readings",self.cli("compare-locators","first","second")["status"])
        self.complete("2240.08")
        result=self.cli("compare-locators","first","second")
        self.assertEqual("within-source-conflict",result["status"])
        self.assertEqual(["2249.08","2240.08"],[p["value"] for p in result["readings"]])
        self.assertIn("distinct locators",self.cli("link-locators","first","first",ok=False))
        for command in ("status","export"):
            export=self.cli(command)
            self.assertEqual({"hold-within-source-conflict"},{r["claim_status"] for r in export["records"]})
            self.assertTrue(export["comparisons"][0]["current"]["claim_hold"])
            self.assertTrue(all(r["claim_hold"] for r in export["records"]))
            self.assertEqual("source-url-only-not-byte-pinned",result["edition_basis"])
        self.cli("reopen","steward","second","--revision",1,"--reason","recheck")
        export=self.cli("export")
        self.assertEqual({"hold-awaiting-comparison"},{r["claim_status"] for r in export["records"]})
        self.assertTrue(all(r["claim_hold"] for r in export["records"]))
        comp=export["comparisons"][0]
        self.assertEqual("awaiting-comparable-readings",comp["current"]["status"])
        self.assertEqual([1,2],[m["revision"] for m in comp["current"]["members"]])
        self.assertEqual([result],comp["history"])
        self.complete("2249.08")
        export=self.cli("export")
        self.assertEqual({"within-source-agreement"},{r["claim_status"] for r in export["records"]})
        self.assertFalse(export["comparisons"][0]["current"]["claim_hold"])
        self.assertEqual([result],export["comparisons"][0]["history"])

    def test_compare_links_only_same_url_and_operator_digest(self):
        self.make("anchor","A",digest="a"*64)
        self.make("unknown","B")
        self.make("other","C",digest="b"*64)
        self.make("same","D",digest="a"*64)
        for unrelated in ("other","unknown"):
            self.assertIn("digest if set",self.cli("link-locators","anchor",unrelated,ok=False))
        self.cli("link-locators","anchor","same")
        self.assertEqual("operator-supplied-sha256",
                         self.cli("status")["comparisons"][0]["current"]["edition_basis"])

    def test_public_url_and_decimal_input(self):
        for bad in ("http://example.org","https://who:pass@example.org","https://example.org/key?k=x"):
            e=self.cli("add-task","one","--question","Q","--source",bad,"--locator","A",
                       "--unit","NGN","--skill","reading","--minutes",3,ok=False)
            self.assertIn("public HTTPS",e)
        self.make()
        f=self.take("alice")
        for bad in ("nan","1e9","2,400","+5"):
            self.assertIn("finite decimal",self.submit("alice",f,bad,ok=False))
        precise="123456789012345678901234.0000000000000001"
        self.submit("alice",f,precise)
        self.assertEqual("source-checked",self.submit("bob",self.take("bob"),precise)["status"])
        self.assertIn(precise,json.dumps(self.cli("export")))

    def test_release_only_matching_assignment(self):
        self.make()
        f=self.take("alice")
        def release(code):
            return self.cli("release","alice","one","--role","extract","--revision",1,"--intake-code",code)
        self.assertFalse(release("wrong")["released"])
        self.assertTrue(release(f["intake_code"])["released"])
        self.assertEqual("extract",self.take("bob")["role"])

if __name__ == "__main__":
    unittest.main()
