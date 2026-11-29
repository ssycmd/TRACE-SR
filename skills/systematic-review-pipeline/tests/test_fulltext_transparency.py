#!/usr/bin/env python3
"""Smoke-test full-text Gate 3 transparency checks."""

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from stage45_fixtures import coverage

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "scripts" / "audit_fulltext_transparency.py"


def run_case(verified):
    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)
        rulebook = temp / "rulebook.json"
        rulebook.write_text(json.dumps({"status": "approved", "rules": [{"rule_id": "POP-01"}]}, separators=(",", ":")), encoding="utf-8")
        digest = hashlib.sha256(rulebook.read_bytes()).hexdigest()
        source = temp / "report.pdf"; source.write_bytes(b"PDF")
        row = {"record_id": "REC-1", "report_id": "REP-1", "study_id": "STU-1", "identity_status": "locked", "retrieval_status": "retrieved_complete", "decision": "exclude", "evidence_role": "excluded", "rules_assessed": ["POP-01"], "criterion_assessments":[{"rule_id":"POP-01","status":"not_met","rationale":"Ineligible population","evidence_anchors":[{"page":2,"location_type":"page","location_label":"Methods, page 2","excerpt":"The study enrolled an ineligible population.","observation_mode":"direct_text"}]}], "primary_rule_id": "POP-01", "exclusion_code": "E01", "evidence_location": "Methods, page 2", "evidence_excerpt": "The study enrolled an ineligible population.", "evidence_anchors":[{"criterion_or_rule_id":"POP-01","page":2,"location_type":"page","location_label":"Methods, page 2","excerpt":"The study enrolled an ineligible population.","observation_mode":"direct_text"}], "source_document_path":str(source), "source_document_sha256":hashlib.sha256(source.read_bytes()).hexdigest(), "source_document_version":"publisher PDF", "ocr_status":"not_needed", "supplement_status":"not_applicable", "rationale": "Population criterion not met.", "reviewer_type": "hybrid", "reviewer_id": "TEST", "human_verification_status": "human_verified" if verified else "unverified", "decision_timestamp": "2026-01-01T00:00:00Z", "rulebook_version": "1.0", "rulebook_sha256": digest, "audit_note": None}
        coverage_manifest=coverage(temp,row,source)
        decisions = temp / "decisions.jsonl"
        decisions.write_text(json.dumps(row) + "\n", encoding="utf-8")
        result = subprocess.run(["python3", str(AUDIT), "--decisions", str(decisions), "--rulebook", str(rulebook), "--coverage-manifest",str(coverage_manifest),"--out-dir", str(temp / "out")], capture_output=True, text=True)
        return result.returncode


assert run_case(True) == 0, "verified auditable exclusion should pass"
assert run_case(False) == 2, "unverified final exclusion must block Gate 4"
print("full-text transparency audit tests: PASS")
