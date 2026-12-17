#!/usr/bin/env python3
"""Replay actual published values through synthetic workflow roles; no network."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

SOURCE = "https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1229/Selected_Food_Report_Apr25.pdf"
RICE = "April 2025 Enugu state mean for one kg local rice sold loose"
YAM = "April 2025 Nigeria national mean for one kg yam tuber"
MATERIAL = (
    ("enugu-rice-summary", RICE, "Printed page 4, state profile, local rice highest state", "2600"),
    ("enugu-rice-panel", RICE, "Printed page 6, national rice panel, Enugu highest (not national value)", "2600"),
    ("national-yam-summary", YAM, "Printed page 3, executive summary, national 1 kg yam", "2249.08"),
    ("national-yam-panel", YAM, "Printed page 6, national yam panel, April 2025 value", "2240.08"),
)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,required=True)
    options = p.parse_args()
    if options.db.exists():
        p.error("choose a new database path for the replay")
    cli = [sys.executable,str(Path(__file__).with_name("humanity.py")),"--db",str(options.db)]
    def call(*args):
        return json.loads(subprocess.check_output([*cli,*map(str,args)],text=True))
    call("init")
    for alias, domain in [("demo-extractor","fixture-one"),("demo-reviewer","fixture-two")]:
        call("register",alias,"--kind","agent","--domain",domain,"--skill","source-reading")
    for tid, question, locator, value in MATERIAL:
        call("add-task",tid,"--question",question,"--source",SOURCE,"--locator",locator,
             "--unit","NGN per kg","--skill","source-reading","--minutes",5)
        for alias, role in [("demo-extractor","extract"),("demo-reviewer","review")]:
            task = call("take",alias,"--minutes",10,"--role",role)
            if task.get("id")!=tid:
                raise RuntimeError("unexpected assignment in replay")
            call("submit",alias,tid,"--revision",task["revision"],"--role",role,
                 "--intake-code",task["intake_code"],"--outcome","value","--value",value)
    for a,b in [("enugu-rice-summary","enugu-rice-panel"),("national-yam-summary","national-yam-panel")]:
        call("link-locators",a,b)
    print(json.dumps({
        "method": "Historical published facts replayed with synthetic actor IDs. Real-world independent human workflow not yet exercised.",
        "source": SOURCE,
        "rice": call("compare-locators","enugu-rice-summary","enugu-rice-panel"),
        "yam": call("compare-locators","national-yam-summary","national-yam-panel"),
    }, indent=2))

if __name__=="__main__":
    main()
