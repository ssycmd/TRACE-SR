#!/usr/bin/env python3
import hashlib, json, subprocess, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; AUDIT = ROOT/"scripts"/"audit_retrieval.py"
with tempfile.TemporaryDirectory() as td:
    t=Path(td); pdf=t/"report.pdf"; pdf.write_bytes(b"PDF")
    attempt={"attempt_id":"A1","record_id":"R1","report_id":"P1","attempt_number":1,"route":"repository","locator":"x","attempted_at_utc":"2026-01-01T00:00:00Z","access_context":"public","result":"retrieved","http_status":200,"local_file_path":str(pdf),"local_file_sha256":hashlib.sha256(pdf.read_bytes()).hexdigest(),"completeness":"complete","failure_class":"none","retry_eligible":False,"next_action":"Verify report","actor_type":"ai","actor_id":"TEST","notes":None}
    closure={"record_id":"R1","report_id":"P1","retrieval_status":"retrieved_complete","required_routes":["repository"],"closed":True,"closed_by_pi":False,"pi_closure_statement":None,"closure_timestamp_utc":"2026-01-01T00:00:00Z","e08_assigned":False,"scientific_decision":None}
    (t/"attempts.jsonl").write_text(json.dumps(attempt)+"\n"); (t/"closures.jsonl").write_text(json.dumps(closure)+"\n")
    result=subprocess.run(["python3",str(AUDIT),"--attempts",str(t/"attempts.jsonl"),"--closures",str(t/"closures.jsonl"),"--out-dir",str(t/"out")],capture_output=True)
    assert result.returncode==0
print("retrieval audit tests: PASS")
