#!/usr/bin/env python3
import json, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; AUDIT=ROOT/"scripts"/"audit_report_study_linkage.py"
with tempfile.TemporaryDirectory() as td:
    t=Path(td)
    decision={"report_id":"REP1","study_id":"STU1","decision":"include"}
    link={"report_id":"REP1","study_id":"STU1","link_status":"locked","report_role":"primary_report","identifiers":{"doi":"10.1/test"},"linkage_evidence":[{"evidence_type":"doi","value":"10.1/test","source_location":"title page"}],"cohort_overlap_group":None,"overlap_disposition":"not_applicable","human_verification_status":"human_verified","outcome_source_priority":[{"outcome_id":"O1","rank":1,"reason":"complete report"}],"audit_note":None}
    (t/"decisions.jsonl").write_text(json.dumps(decision)+"\n"); (t/"links.jsonl").write_text(json.dumps(link)+"\n")
    r=subprocess.run(["python3",str(AUDIT),"--linkage",str(t/"links.jsonl"),"--fulltext-decisions",str(t/"decisions.jsonl"),"--out-dir",str(t/"out")],capture_output=True)
    assert r.returncode==0
print("report-study linkage audit tests: PASS")
