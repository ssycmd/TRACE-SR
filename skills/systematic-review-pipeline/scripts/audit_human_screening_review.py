#!/usr/bin/env python3
"""Require risk-based human adjudication and sampled consensus audits."""

import argparse
import csv
import json
from pathlib import Path


def load_jsonl(path):
    rows = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line); rows[row["record_id"]] = row
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pass-a1", required=True, type=Path)
    parser.add_argument("--pass-a2", required=True, type=Path)
    parser.add_argument("--human-reviews", required=True, type=Path)
    parser.add_argument("--sample-manifest", required=True, type=Path)
    parser.add_argument("--context-sample-manifest", required=True, type=Path)
    parser.add_argument("--review-mode", choices=["operational_unblinded", "benchmark_blinded"], default="operational_unblinded")
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()

    a1, a2 = load_jsonl(args.pass_a1), load_jsonl(args.pass_a2)
    human = load_jsonl(args.human_reviews)
    manifest = json.loads(args.sample_manifest.read_text(encoding="utf-8"))
    context_manifest = json.loads(args.context_sample_manifest.read_text(encoding="utf-8"))
    flags = []
    if set(a1) != set(a2):
        flags.append({"record_id": "", "severity": "BLOCK", "code": "AI_RECORD_SET_MISMATCH", "detail": ""})
    disagreements = {rid for rid in set(a1) & set(a2) if a1[rid].get("decision") != a2[rid].get("decision")}
    unresolved = {rid for rid in set(a1) & set(a2) if "unresolved_retrieve" in {a1[rid].get("decision"), a2[rid].get("decision")}}
    article_type_risks = {rid for rid in set(a1) & set(a2) if a1[rid].get("human_review_required") is True or a2[rid].get("human_review_required") is True}
    mandatory_review = disagreements | unresolved | article_type_risks
    sampled = set(manifest.get("selected_record_ids", []))
    sampled_context = set(context_manifest.get("selected_record_ids", []))

    for rid in sorted(mandatory_review):
        row = human.get(rid)
        allowed_types = set()
        if rid in disagreements: allowed_types.add("ai_disagreement")
        if rid in unresolved: allowed_types.add("ai_unresolved")
        if rid in article_type_risks: allowed_types.add("article_type_risk")
        if rid in sampled: allowed_types.add("consensus_exclusion_sample")
        if rid in sampled_context: allowed_types.add("consensus_citation_context_sample")
        if not row or row.get("review_type") not in allowed_types:
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "MANDATORY_RECORD_NOT_HUMAN_ADJUDICATED", "detail": "|".join(sorted(allowed_types))})
        elif not row.get("reviewer_id"):
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "MISSING_HUMAN_REVIEWER", "detail": ""})
        elif row.get("review_mode") != args.review_mode or row.get("ai_outputs_visible") is not (args.review_mode == "operational_unblinded"):
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "HUMAN_REVIEW_MODE_MISMATCH", "detail": args.review_mode})
        elif not row.get("evidence_anchors") or not row.get("rationale"):
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "HUMAN_ADJUDICATION_NOT_SOURCE_ANCHORED", "detail": ""})
        elif row.get("human_decision") == "exclude" and not row.get("primary_rule_id"):
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "HUMAN_EXCLUSION_WITHOUT_RULE", "detail": ""})

    rescues = []
    for rid in sorted(sampled):
        row = human.get(rid)
        if not row or row.get("review_type") != "consensus_exclusion_sample":
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "SAMPLED_EXCLUSION_NOT_REVIEWED", "detail": ""})
            continue
        expected_visible = args.review_mode == "operational_unblinded"
        if row.get("review_mode") != args.review_mode or row.get("ai_outputs_visible") is not expected_visible:
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "HUMAN_REVIEW_MODE_MISMATCH", "detail": args.review_mode})
        if args.review_mode == "benchmark_blinded" and (row.get("blinded_to_ai_rationales") is not True or row.get("preliminary_decision_recorded_before_unblinding") is not True):
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "BENCHMARK_REVIEW_NOT_BLINDED", "detail": ""})
        if not row.get("evidence_anchors") or not row.get("rationale"):
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "HUMAN_SAMPLE_REVIEW_NOT_SOURCE_ANCHORED", "detail": ""})
        rescued = row.get("human_decision") in {"retrieve", "unresolved_retrieve"}
        if row.get("rescue") is not rescued:
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "RESCUE_FLAG_INCONSISTENT", "detail": ""})
        if rescued:
            rescues.append(rid)
            if not row.get("error_type") or not row.get("implicated_rule_stratum"):
                flags.append({"record_id": rid, "severity": "BLOCK", "code": "RESCUE_NOT_CLASSIFIED", "detail": ""})
            if row.get("remediation_status") not in {"completed", "pi_exception"}:
                flags.append({"record_id": rid, "severity": "BLOCK", "code": "RESCUE_REMEDIATION_INCOMPLETE", "detail": str(row.get("remediation_status"))})

    context_rescues = []
    context_reroutes = []
    for rid in sorted(sampled_context):
        row = human.get(rid)
        if not row or row.get("review_type") != "consensus_citation_context_sample":
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "SAMPLED_CITATION_CONTEXT_NOT_REVIEWED", "detail": ""})
            continue
        expected_visible = args.review_mode == "operational_unblinded"
        if row.get("review_mode") != args.review_mode or row.get("ai_outputs_visible") is not expected_visible:
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "HUMAN_REVIEW_MODE_MISMATCH", "detail": args.review_mode})
        if not row.get("evidence_anchors") or not row.get("rationale"):
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "HUMAN_CONTEXT_REVIEW_NOT_SOURCE_ANCHORED", "detail": ""})
        rescued = row.get("human_decision") in {"retrieve", "unresolved_retrieve"}
        rerouted = row.get("human_decision") != "citation_context"
        if row.get("rescue") is not rescued:
            flags.append({"record_id": rid, "severity": "BLOCK", "code": "RESCUE_FLAG_INCONSISTENT", "detail": ""})
        if rescued: context_rescues.append(rid)
        if rerouted:
            context_reroutes.append(rid)
            if not row.get("error_type") or not row.get("implicated_rule_stratum"):
                flags.append({"record_id": rid, "severity": "BLOCK", "code": "CONTEXT_REROUTE_NOT_CLASSIFIED", "detail": ""})
            if row.get("remediation_status") not in {"completed", "pi_exception"}:
                flags.append({"record_id": rid, "severity": "BLOCK", "code": "CONTEXT_REMEDIATION_INCOMPLETE", "detail": str(row.get("remediation_status"))})

    args.out_dir.mkdir(parents=True, exist_ok=True)
    with (args.out_dir / "human_screening_audit_flags.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["record_id", "severity", "code", "detail"])
        writer.writeheader(); writer.writerows(flags)
    summary = {"review_mode": args.review_mode, "ai_disagreements": len(disagreements), "unresolved_records_requiring_human_review": len(unresolved), "article_type_risk_records": len(article_type_risks), "mandatory_human_reviews": len(mandatory_review), "sampled_consensus_exclusions": len(sampled), "consensus_exclusion_rescues": len(rescues), "rescued_record_ids": rescues, "sampled_consensus_citation_context": len(sampled_context), "consensus_citation_context_reroutes": len(context_reroutes), "consensus_citation_context_rescues": len(context_rescues), "context_rerouted_record_ids": context_reroutes, "blocking_flags": sum(x["severity"] == "BLOCK" for x in flags), "stage3_freeze_allowed": not any(x["severity"] == "BLOCK" for x in flags)}
    (args.out_dir / "human_screening_audit_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["stage3_freeze_allowed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
