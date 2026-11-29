#!/usr/bin/env python3
"""Audit full-text eligibility decisions and document provenance before Gate 4 closure."""

import argparse
import importlib.util
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--decisions", required=True, type=Path, help="JSONL full-text decisions")
    parser.add_argument("--rulebook", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument('--coverage-manifest',type=Path,help='v1.8.0 frozen candidates, routes and document identity manifest')
    parser.add_argument('--legacy-report-only',action='store_true',help='audit old records without allowing Gate4 closure')
    args = parser.parse_args()

    rulebook = json.loads(args.rulebook.read_text(encoding="utf-8"))
    rule_hash = hashlib.sha256(args.rulebook.read_bytes()).hexdigest()
    valid_rules = {str(x.get("rule_id")) for x in rulebook.get("rules", []) if x.get("rule_id")}
    flags = []
    rows = []
    seen = set()

    with args.decisions.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                flags.append({"report_id": "", "severity": "BLOCK", "code": "INVALID_JSON", "detail": f"line {line_no}: {exc}"})
                continue
            rows.append(row)
            report_id = str(row.get("report_id") or "")
            if not report_id:
                flags.append({"report_id": "", "severity": "BLOCK", "code": "MISSING_REPORT_ID", "detail": str(line_no)})
            elif report_id in seen:
                flags.append({"report_id": report_id, "severity": "BLOCK", "code": "DUPLICATE_REPORT_DECISION", "detail": ""})
            seen.add(report_id)

            if row.get('decision')=='citation_context':
                flags.append({'report_id':report_id,'severity':'BLOCK','code':'CITATION_CONTEXT_NOT_PRIMARY_DISPOSITION','detail':'Use protocol include/exclude/unresolved/link_only; retain citation_context_tag separately.'})
            if row.get('citation_context_tag') and not row.get('citation_context_reason'):
                flags.append({'report_id':report_id,'severity':'BLOCK','code':'CONTEXT_TAG_WITHOUT_REASON','detail':''})
            if row.get('decision') in {'include','exclude'} and (row.get('retrieval_status')!='retrieved_complete' or row.get('fulltext_review_completed') is not True or not row.get('sections_reviewed')):
                flags.append({'report_id':report_id,'severity':'BLOCK','code':'FULLTEXT_REVIEW_REQUIRED','detail':'A citation label or partial/absent document cannot replace full-text review.'})
            decision = row.get("decision")
            retrieval = row.get("retrieval_status")
            verification = row.get("human_verification_status")
            identity = row.get("identity_status")
            if row.get("rulebook_sha256") != rule_hash:
                flags.append({"report_id": report_id, "severity": "BLOCK", "code": "RULEBOOK_HASH_INVALID", "detail": ""})
            if decision in {"include", "exclude", "link_only"} and identity != "locked":
                flags.append({"report_id": report_id, "severity": "BLOCK", "code": "FINAL_DECISION_WITHOUT_LOCKED_IDENTITY", "detail": str(identity)})
            if decision in {"include", "exclude", "link_only"} and verification not in {"human_verified", "human_overridden"}:
                flags.append({"report_id": report_id, "severity": "BLOCK", "code": "FINAL_DECISION_NOT_HUMAN_VERIFIED", "detail": str(verification)})
            if decision == "include" and not row.get("study_id"):
                flags.append({"report_id": report_id, "severity": "BLOCK", "code": "INCLUDED_REPORT_WITHOUT_STUDY_ID", "detail": ""})
            if decision == "exclude":
                rule = row.get("primary_rule_id")
                if rule not in valid_rules:
                    flags.append({"report_id": report_id, "severity": "BLOCK", "code": "INVALID_EXCLUSION_RULE", "detail": str(rule)})
                if not row.get("exclusion_code"):
                    flags.append({"report_id": report_id, "severity": "BLOCK", "code": "FULLTEXT_EXCLUSION_NOT_AUDITABLE", "detail": "exclusion code required"})
            if decision in {"include", "exclude"}:
                assessed = set(row.get("rules_assessed") or [])
                criterion_rows = row.get("criterion_assessments") or []
                criterion_ids = [str(x.get("rule_id") or "") for x in criterion_rows]
                if not assessed or set(criterion_ids) != assessed or len(criterion_ids) != len(set(criterion_ids)):
                    flags.append({"report_id": report_id, "severity": "BLOCK", "code": "CRITERION_ASSESSMENT_COVERAGE_INVALID", "detail": f"rules={sorted(assessed)} assessments={criterion_ids}"})
                statuses = {str(x.get("rule_id")): x.get("status") for x in criterion_rows}
                if decision == "include" and any(value in {"not_met", "unclear"} for value in statuses.values()):
                    flags.append({"report_id": report_id, "severity": "BLOCK", "code": "INCLUSION_WITH_UNRESOLVED_OR_FAILED_CRITERION", "detail": str(statuses)})
                if decision == "exclude" and statuses.get(row.get("primary_rule_id")) != "not_met":
                    flags.append({"report_id": report_id, "severity": "BLOCK", "code": "PRIMARY_EXCLUSION_RULE_NOT_FAILED", "detail": str(statuses.get(row.get("primary_rule_id")))})
                for criterion in criterion_rows:
                    rule_id = criterion.get("rule_id")
                    if rule_id not in valid_rules:
                        flags.append({"report_id": report_id, "severity": "BLOCK", "code": "UNKNOWN_CRITERION_RULE", "detail": str(rule_id)})
                    anchors_for_rule = criterion.get("evidence_anchors") or []
                    if criterion.get("status") in {"met", "not_met", "unclear"} and not anchors_for_rule:
                        flags.append({"report_id": report_id, "severity": "BLOCK", "code": "CRITERION_WITHOUT_SOURCE_PASSAGE", "detail": str(rule_id)})
                    for anchor in anchors_for_rule:
                        if not anchor.get("location_label") or not anchor.get("excerpt"):
                            flags.append({"report_id": report_id, "severity": "BLOCK", "code": "CRITERION_ANCHOR_INCOMPLETE", "detail": str(rule_id)})
                document_path = Path(row.get("source_document_path") or "")
                expected_hash = row.get("source_document_sha256")
                if not document_path.is_file() or not expected_hash:
                    flags.append({"report_id": report_id, "severity": "BLOCK", "code": "SOURCE_DOCUMENT_NOT_AUDITABLE", "detail": str(document_path)})
                elif hashlib.sha256(document_path.read_bytes()).hexdigest() != expected_hash:
                    flags.append({"report_id": report_id, "severity": "BLOCK", "code": "SOURCE_DOCUMENT_HASH_INVALID", "detail": str(document_path)})
                if row.get("ocr_status") == "performed_unverified":
                    flags.append({"report_id": report_id, "severity": "BLOCK", "code": "UNVERIFIED_OCR_SUPPORTS_FINAL_DECISION", "detail": ""})
            if retrieval in {"not_retrieved", "no_publication_found", "pending_PI"} and decision == "exclude":
                flags.append({"report_id": report_id, "severity": "BLOCK", "code": "NONRETRIEVED_SCIENTIFIC_EXCLUSION", "detail": str(retrieval)})
            if retrieval in {"not_retrieved", "no_publication_found", "pending_PI"} and row.get("evidence_role") != "retrieval_unresolved":
                flags.append({"report_id": report_id, "severity": "BLOCK", "code": "RETRIEVAL_STATUS_ELIGIBILITY_CONFLATED", "detail": str(row.get("evidence_role"))})

    coverage_pass=False
    if args.coverage_manifest:
        spec=importlib.util.spec_from_file_location('coverage',Path(__file__).with_name('audit_stage4_coverage.py'));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        manifest=json.loads(args.coverage_manifest.read_text());cov=mod.audit(manifest,args.coverage_manifest.resolve().parent)
        coverage_pass=cov['passed'] and cov.get('decisions_sha256')==hashlib.sha256(args.decisions.read_bytes()).hexdigest()
        if not coverage_pass:flags.append({'report_id':'','severity':'BLOCK','code':'RETRIEVAL_COVERAGE_FAILED','detail':json.dumps(cov['errors'])})
    elif not args.legacy_report_only:flags.append({'report_id':'','severity':'BLOCK','code':'RETRIEVAL_COVERAGE_MANIFEST_REQUIRED','detail':''})

    args.out_dir.mkdir(parents=True, exist_ok=True)
    with (args.out_dir / "fulltext_transparency_flags.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["report_id", "severity", "code", "detail"])
        writer.writeheader(); writer.writerows(flags)

    counts = Counter(str(row.get("decision")) for row in rows)
    summary = {"reports": len(rows), "decision_counts": dict(counts), "blocking_flags": sum(x["severity"] == "BLOCK" for x in flags), "gate4_audit_pass": coverage_pass and not args.legacy_report_only and not any(x["severity"] == "BLOCK" for x in flags),"legacy_report_only":args.legacy_report_only}
    (args.out_dir / "fulltext_transparency_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["gate4_audit_pass"] or (args.legacy_report_only and not flags) else 2


if __name__ == "__main__":
    raise SystemExit(main())
