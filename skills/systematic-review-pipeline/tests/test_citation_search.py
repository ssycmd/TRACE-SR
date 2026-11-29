#!/usr/bin/env python3
import hashlib, json, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

with tempfile.TemporaryDirectory() as td:
    t = Path(td)
    snapshot = t / "seed-references.txt"
    snapshot.write_text("Synthetic seed reference list\n", encoding="utf-8")
    plan = {
        "topic_id": "T1", "version": "1.0", "applicability": "required", "not_applicable_reason": None,
        "methods": ["reference_list", "cited_by"],
        "seed_reviews": [{"seed_review_id": "SEED-1", "citation": "Synthetic review", "identifier": "doi:10.x/seed", "discovery_stage": "gate1_overlap_check", "eligibility_for_seed_use": "eligible", "reason": "Overlap review", "human_verified": True}],
        "stopping_rule": "All eligible seeds and newly discovered eligible reviews are searched and all candidates complete the frozen pathway.",
        "date_limits": None, "platforms": ["reference list", "citation index"],
        "human_approval": {"approved": True, "reviewer_id": "PI", "timestamp": "2026-09-27", "statement": "Approved"}
    }
    plan_path = t / "plan.json"; plan_path.write_text(json.dumps(plan), encoding="utf-8")
    plan_hash = hashlib.sha256(plan_path.read_bytes()).hexdigest()
    verification = {"verified": True, "reviewer_id": "H1", "timestamp": "2026-09-27"}
    base = {"plan_version": "1.0", "plan_sha256": plan_hash, "seed_review_id": "SEED-1", "searched_at": "2026-09-27", "operator_id": "H1", "platform": "synthetic", "source_snapshot_path": str(snapshot), "source_snapshot_sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest(), "records_examined": 1, "candidate_record_ids": ["R1"], "status": "completed", "limitation": None, "addendum_batch_id": "ADD-1", "deviations": [], "human_verification": verification}
    runs = t / "runs.jsonl"
    runs.write_text(json.dumps({**base, "run_id": "RUN-REF", "method": "reference_list"}) + "\n" + json.dumps({**base, "run_id": "RUN-CITED", "method": "cited_by"}) + "\n", encoding="utf-8")
    crosswalk = t / "crosswalk.jsonl"
    crosswalk.write_text(json.dumps({"seed_review_id": "SEED-1", "prior_review_reference_id": "REF-1", "citation": "Synthetic primary study", "identifier": "doi:10.x/one", "master_record_id": "R1", "crosswalk_status": "matched", "eligibility_disposition": "included", "rationale": "Matched and eligible", "rule_id": None, "pi_exception_id": None, "human_verified": True}) + "\n", encoding="utf-8")
    master = t / "master.jsonl"; master.write_text(json.dumps({"record_id": "R1", "title": "Synthetic study"}) + "\n", encoding="utf-8")
    prisma = t / "prisma.json"; prisma.write_text(json.dumps({"other_methods": {"source_counts": {"Backward/forward citation searching": 1}}}), encoding="utf-8")
    command = ["python3", str(ROOT / "scripts/audit_citation_search.py"), "--plan", str(plan_path), "--runs", str(runs), "--crosswalk", str(crosswalk), "--master-records", str(master), "--prisma-state", str(prisma), "--out-dir", str(t / "audit")]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    summary = json.loads((t / "audit/citation_search_summary.json").read_text())
    assert summary["citation_search_audit_pass"] and summary["unique_candidate_records"] == 1

    broken = json.loads(crosswalk.read_text()); broken["eligibility_disposition"] = "unresolved"
    crosswalk.write_text(json.dumps(broken) + "\n", encoding="utf-8")
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 2, "unresolved prior-review study without PI exception must block"

print("citation-search plan, run, crosswalk, and omission audit tests: PASS")
