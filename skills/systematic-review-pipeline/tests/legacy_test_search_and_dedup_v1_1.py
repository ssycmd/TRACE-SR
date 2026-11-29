#!/usr/bin/env python3
import hashlib, json, subprocess, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
    t=Path(td); gate1=t/"gate1.json"; gate1.write_text('{"topic_id":"T1","version":"1.0"}\n')
    gh=hashlib.sha256(gate1.read_bytes()).hexdigest()
    plan={"topic_id":"T1","version":"1.0","status":"approved","gate1_version":"1.0","gate1_sha256":gh,"search_objective":"Sensitive search","concept_blocks":[{"block_id":"C1","role":"condition","required":True,"controlled_terms":[],"free_text_terms":["stroke"],"provenance":["gate1_questionnaire"],"notes":None}],"translations":[{"source_id":"PUBMED","database":"MEDLINE","platform":"PubMed","interface":"web","adapter_version":"1.0","exact_query":"stroke[tiab]","query_sha256":None,"peer_review_status":"human_verified","peer_reviewer_id":"H1","translation_notes":None}],"limits":{},"human_approval":{"approved":True,"reviewer_id":"PI","timestamp":"2026-01-01","statement":"Approved"},"amendment_id":None}
    plan_path=t/"plan.json"; plan_path.write_text(json.dumps(plan)); freeze=t/"freeze"; freeze.mkdir()
    assert subprocess.run(["python3",str(ROOT/"scripts"/"freeze_search_plan.py"),"--plan",str(plan_path),"--gate1",str(gate1),"--out-dir",str(freeze)],capture_output=True).returncode==0
    frozen=freeze/"search-plan.frozen.json"; fp=json.loads(frozen.read_text()); export=t/"raw.ris"; export.write_text("TY  - JOUR\n")
    run={"run_id":"S1","search_plan_version":"1.0","search_plan_sha256":hashlib.sha256(frozen.read_bytes()).hexdigest(),"source_id":"PUBMED","database":"MEDLINE","platform":"PubMed","interface":"web","adapter_version":"1.0","exact_query_sha256":fp["translations"][0]["query_sha256"],"executed_query":"stroke[tiab]","executed_at":"2026-01-02","result_count":1,"raw_export_path":str(export),"raw_export_sha256":hashlib.sha256(export.read_bytes()).hexdigest(),"operator_id":"H1","deviations":[],"deviation_approval":{"required":False,"approved":False,"reviewer_id":None,"timestamp":None}}
    runs=t/"runs.jsonl"; runs.write_text(json.dumps(run)+"\n")
    assert subprocess.run(["python3",str(ROOT/"scripts"/"audit_search_runs.py"),"--frozen-plan",str(frozen),"--runs",str(runs),"--out-dir",str(t/"search_audit")],capture_output=True).returncode==0
    records=t/"records.jsonl"; records.write_text('\n'.join([json.dumps({"record_id":"R1","title":"Same study","year":2020,"doi":"10.1/x"}),json.dumps({"record_id":"R2","title":"Same study","year":2020,"doi":"10.1/x"}),json.dumps({"record_id":"R3","title":"Other study","year":2021,"doi":"10.1/y"})])+"\n")
    candidates=t/"candidates.jsonl"; subprocess.run(["python3",str(ROOT/"scripts"/"generate_dedup_candidates.py"),"--records",str(records),"--out",str(candidates)],check=True,capture_output=True)
    candidate=json.loads(candidates.read_text().splitlines()[0]); decisions=t/"decisions.jsonl"; decisions.write_text(json.dumps({"candidate_id":candidate["candidate_id"],"decision":"confirmed_duplicate","canonical_record_id":"R1","reason":"Same DOI and title","evidence_compared":["doi","title"],"reviewer_id":"H1","human_verified":True,"decision_timestamp":"2026-01-03"})+"\n")
    result=subprocess.run(["python3",str(ROOT/"scripts"/"audit_dedup.py"),"--records",str(records),"--candidates",str(candidates),"--decisions",str(decisions),"--out-dir",str(t/"dedup")],capture_output=True)
    assert result.returncode==0 and len((t/"dedup"/"screening_corpus.jsonl").read_text().splitlines())==2
    assert len(records.read_text().splitlines())==3, "raw records must never be deleted"
print("search contract and human-reviewed dedup tests: PASS")
