#!/usr/bin/env python3
"""Smoke-test pass and blocking paths of the Stage 3 transparency audit."""

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "scripts" / "audit_screening_transparency.py"


def record_hash(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def decision(pass_id, rule_hash, input_hash, a1_visible=False):
    return {
        "run_id": f"RUN-{pass_id}", "pass_id": pass_id, "record_id": "REC-1",
        "input_record_sha256": input_hash, "decision": "exclude",
        "decision_basis": "explicit_exclusion", "primary_rule_id": "POP-01",
        "secondary_rule_ids": [], "evidence_field": "abstract",
        "evidence_excerpt": "Adults with a non-target condition were enrolled.",
        "evidence_anchors": [{"rule_id": "POP-01", "source_field": "abstract", "quote": "Adults with a non-target condition were enrolled.", "relation": "supports_exclusion"}],
        "rationale": "Explicit population exclusion.",
        "challenge_basis": ["none"] if pass_id == "A2" else None,
        "confidence": "high", "reviewer_type": "ai", "reviewer_id": f"AI-{pass_id}",
        "model_name": "test-model", "model_version": "test-version", "runtime_id": "test",
        "prompt_version": f"{pass_id}-v1", "prompt_sha256": "2" * 64,
        "rulebook_version": "1.0", "rulebook_sha256": rule_hash,
        "visible_fields": ["title", "abstract"], "a1_output_visible": a1_visible,
        "reference_answer_state": "sealed", "decision_timestamp": "2026-01-01T00:00:00Z",
        "verification_status": "unverified",
    }


def run_case(a2_visible):
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        rulebook = temp / "rulebook.json"
        rulebook.write_text(json.dumps({"topic_id": "TEST", "gate1_version": "1.0", "status": "approved", "rules": [{"rule_id": "POP-01"}], "ambiguity_policy": {"default_action": "retrieve", "workload_may_narrow_criteria": False}, "secondary_evidence_policy": {"citation_context_types": []}}, separators=(",", ":")), encoding="utf-8")
        rule_hash = hashlib.sha256(rulebook.read_bytes()).hexdigest()
        record = {"record_id": "REC-1", "title": "Test", "abstract": "Adults with a non-target condition were enrolled."}
        corpus = temp / "corpus.jsonl"; corpus.write_text(json.dumps(record) + "\n", encoding="utf-8")
        input_hash = record_hash(record)
        a1 = temp / "a1.jsonl"; a2 = temp / "a2.jsonl"; out = temp / "out"
        a1.write_text(json.dumps(decision("A1", rule_hash, input_hash)) + "\n", encoding="utf-8")
        a2.write_text(json.dumps(decision("A2", rule_hash, input_hash, a2_visible)) + "\n", encoding="utf-8")
        return subprocess.run(["python3", str(AUDIT), "--pass-a1", str(a1), "--pass-a2", str(a2), "--rulebook", str(rulebook), "--corpus", str(corpus), "--out-dir", str(out)], capture_output=True, text=True).returncode


assert run_case(False) == 0, "valid isolated passes should be allowed to freeze"
assert run_case(True) == 2, "A2 exposure to A1 output must block freeze"
print("screening transparency audit tests: PASS")
