#!/usr/bin/env python3
"""Regression-test v1.2 search contracts and cluster-first deduplication."""

import hashlib, json, subprocess, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def write_jsonl(path,rows): path.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")

with tempfile.TemporaryDirectory() as td:
    t=Path(td); gate1=t/"gate1.json"; gate1.write_text('{"topic_id":"T1","version":"1.0"}\n'); gate_hash=hashlib.sha256(gate1.read_bytes()).hexdigest()
    handoff=t/"stage2-handoff.json"; handoff.write_text('{"topic_id":"T1"}\n'); handoff_hash=hashlib.sha256(handoff.read_bytes()).hexdigest()
    block=t/"blocks.json"; block.write_text(json.dumps({"topic_id":"T1","version":"1.0","available_blocks":["C1"],"system_proposed_blocks":["C1"],"adjustment_requested":False,"adjustment_request":None,"selected_blocks":["C1"],"omitted_blocks":[],"strategy_mode":"single_primary","sensitivity_warning":"PI accepted the proposed primary condition block without adjustment.","pi_approval":{"approved":True,"reviewer_id":"PI","timestamp":"2026-01-01"}}))
    ledger=t/"terms.jsonl"; write_jsonl(ledger,[{"term_id":"T1","block_id":"C1","term":"stroke","term_type":"free_text","vocabulary":None,"identifier":None,"expansion_step":"gate1_seed","source":{"source_type":"gate1_questionnaire","source_id":"POP-01","source_location":None},"database_applicability":["PUBMED"],"decision":"include","decision_reason":"Gate 1 term","human_review_status":"human_verified","reviewer_id":"H1"}])
    query="stroke[tiab]"; query_hash=hashlib.sha256(query.encode()).hexdigest()
    press=t/"press.jsonl"; write_jsonl(press,[{"source_id":"PUBMED","query_sha256":query_hash,"reviewer_id":"H1","reviewed_at":"2026-01-01","checks":{x:"pass" for x in ["concept_translation","controlled_vocabulary","free_text","boolean_and_proximity","syntax_and_field_codes","limits_and_filters","not_operator","spelling_and_acronyms","sentinel_recall"]},"comments":None,"overall_status":"human_verified"}])
    sentinel=t/"sentinel.jsonl"; write_jsonl(sentinel,[{"sentinel_id":"S1","source_id":"PUBMED","prespecified_before_validation":True,"expected_identifier":"PMID1","query_hit":True,"verification_method":"database_result","failure_explanation":None,"amendment_id":None,"verified_by":"H1","verified_at":"2026-01-01"}])
    plan={"topic_id":"T1","version":"1.3","status":"approved","gate1_version":"1.0","gate1_sha256":gate_hash,"stage2_handoff_sha256":handoff_hash,"search_objective":"Single primary sensitive search","block_selection_file":str(block),"term_ledger_file":str(ledger),"peer_review_file":str(press),"sentinel_validation_file":str(sentinel),"concept_blocks":[{"block_id":"C1","role":"condition","required":True,"controlled_terms":[],"free_text_terms":["stroke"],"provenance":["gate1_questionnaire"],"notes":None}],"translations":[{"source_id":"PUBMED","strategy_id":"PRIMARY","query_role":"primary_search","query_blocks":["C1"],"database":"MEDLINE","platform":"PubMed","interface":"web","adapter_version":"1.3","exact_query":query,"query_sha256":None,"peer_review_status":"human_verified","peer_reviewer_id":"H1","translation_notes":None}],"limits":{},"human_approval":{"approved":True,"reviewer_id":"PI","timestamp":"2026-01-01","statement":"Approved"},"amendment_id":None}
    plan_path=t/"plan.json"; plan_path.write_text(json.dumps(plan)); freeze=t/"freeze"
    assert subprocess.run(["python3",str(ROOT/"scripts"/"freeze_search_plan.py"),"--plan",str(plan_path),"--gate1",str(gate1),"--stage2-handoff",str(handoff),"--out-dir",str(freeze)],capture_output=True).returncode==0
    frozen=freeze/"search-plan.frozen.json"; frozen_plan=json.loads(frozen.read_text()); export=t/"raw.ris"; export.write_text("TY  - JOUR\n")
    run={"run_id":"S1","search_plan_version":"1.3","search_plan_sha256":hashlib.sha256(frozen.read_bytes()).hexdigest(),"source_id":"PUBMED","database":"MEDLINE","platform":"PubMed","interface":"web","adapter_version":"1.3","exact_query_sha256":frozen_plan["translations"][0]["query_sha256"],"executed_query":query,"executed_at":"2026-01-02","result_count":6,"raw_export_path":str(export),"raw_export_sha256":hashlib.sha256(export.read_bytes()).hexdigest(),"operator_id":"H1","deviations":[],"deviation_approval":{"required":False,"approved":False,"reviewer_id":None,"timestamp":None}}
    runs=t/"runs.jsonl"; write_jsonl(runs,[run]); assert subprocess.run(["python3",str(ROOT/"scripts"/"audit_search_runs.py"),"--frozen-plan",str(frozen),"--runs",str(runs),"--out-dir",str(t/"search_audit")],capture_output=True).returncode==0

    invalid_plan=json.loads(json.dumps(plan)); invalid_plan["translations"][0]["query_role"]="supplemental_precise"
    invalid_path=t/"invalid-plan.json"; invalid_path.write_text(json.dumps(invalid_plan))
    invalid_result=subprocess.run(["python3",str(ROOT/"scripts"/"audit_search_design.py"),"--plan",str(invalid_path),"--out-dir",str(t/"invalid_search_audit")],capture_output=True)
    assert invalid_result.returncode==2, "supplemental database strategies must be blocked in v1.3"

    records=t/"records.jsonl"; rows=[]
    for n in range(1,5): rows.append({"record_id":f"R{n}","title":"Same report","year":2020,"doi":"10.1/exact","pmid":"100","registry_id":"NCT1"})
    rows.extend([{"record_id":"R5","title":"Conference abstract from same trial","year":2019,"doi":"10.1/abstract","pmid":"101","registry_id":"NCT1"},{"record_id":"R6","title":"Other study","year":2021,"doi":"10.1/other","pmid":"102"}]); write_jsonl(records,rows)
    candidates=t/"candidates.jsonl"; subprocess.run(["python3",str(ROOT/"scripts"/"generate_dedup_candidates.py"),"--records",str(records),"--out",str(candidates)],check=True,capture_output=True)
    candidate_rows=[json.loads(x) for x in candidates.read_text().splitlines()]; pair_decisions=[]
    for c in candidate_rows:
        members={c["record_id_a"],c["record_id_b"]}; exact=members.issubset({"R1","R2","R3","R4"})
        pair_decisions.append({"candidate_id":c["candidate_id"],"decision":"confirmed_duplicate" if exact else "same_study_distinct_report","canonical_record_id":None,"proposed_study_id":None if exact else "STUDY-NCT1","reason":"Same exact report" if exact else "Companion report","evidence_compared":["doi","pmid","registry_id","title"],"reviewer_id":"H1","human_verified":True,"decision_timestamp":"2026-01-03"})
    pair_path=t/"pairs.jsonl"; write_jsonl(pair_path,pair_decisions)
    clusters=t/"clusters.jsonl"; subprocess.run(["python3",str(ROOT/"scripts"/"build_dedup_clusters.py"),"--records",str(records),"--candidates",str(candidates),"--pair-decisions",str(pair_path),"--out",str(clusters)],check=True,capture_output=True)
    cluster_rows=[json.loads(x) for x in clusters.read_text().splitlines()]; assert len(cluster_rows)==1 and cluster_rows[0]["member_count"]==4
    cluster_decisions=t/"cluster-decisions.jsonl"; write_jsonl(cluster_decisions,[{"cluster_id":cluster_rows[0]["cluster_id"],"member_record_ids":cluster_rows[0]["member_record_ids"],"canonical_record_id":"R1","reviewer_id":"H1","human_verified":True,"decision_timestamp":"2026-01-03","reason":"R1 has complete metadata"}])
    result=subprocess.run(["python3",str(ROOT/"scripts"/"audit_dedup.py"),"--records",str(records),"--candidates",str(candidates),"--pair-decisions",str(pair_path),"--clusters",str(clusters),"--cluster-decisions",str(cluster_decisions),"--out-dir",str(t/"dedup")],capture_output=True,text=True)
    assert result.returncode==0, result.stdout+result.stderr
    retained=[json.loads(x) for x in (t/"dedup"/"screening_corpus.jsonl").read_text().splitlines()]
    assert {x["record_id"] for x in retained}=={"R1","R5","R6"}
    assert len(records.read_text().splitlines())==6

print("v1.3 single-primary search and cluster-first dedup tests: PASS")
