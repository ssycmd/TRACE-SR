#!/usr/bin/env python3
"""Audit mandatory prior-review reference checking and citation-search addenda."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path) -> tuple[list[dict], list[dict]]:
    rows, errors = [], []
    if not path.is_file():
        return rows, [{"severity": "BLOCK", "code": "FILE_MISSING", "item_id": "", "detail": str(path)}]
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("row is not an object")
            rows.append(row)
        except (json.JSONDecodeError, ValueError) as exc:
            errors.append({"severity": "BLOCK", "code": "INVALID_JSONL", "item_id": "", "detail": f"{path.name}:{line_no}: {exc}"})
    return rows, errors


def flag(flags: list[dict], code: str, item_id: str, detail: str, severity: str = "BLOCK") -> None:
    flags.append({"severity": severity, "code": code, "item_id": item_id, "detail": detail})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--runs", required=True, type=Path)
    parser.add_argument("--crosswalk", required=True, type=Path)
    parser.add_argument("--master-records", required=True, type=Path)
    parser.add_argument("--prisma-state", type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()

    flags: list[dict] = []
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        plan = {}
        flag(flags, "INVALID_PLAN", "", str(exc))

    runs, run_errors = read_jsonl(args.runs)
    crosswalk, crosswalk_errors = read_jsonl(args.crosswalk)
    master, master_errors = read_jsonl(args.master_records)
    flags.extend(run_errors + crosswalk_errors + master_errors)

    plan_hash = digest(args.plan) if args.plan.is_file() else ""
    applicability = plan.get("applicability")
    methods = set(plan.get("methods") or [])
    seeds = {
        str(row.get("seed_review_id")): row
        for row in plan.get("seed_reviews", [])
        if row.get("eligibility_for_seed_use") == "eligible"
    }

    if applicability not in {"required", "not_applicable"}:
        flag(flags, "APPLICABILITY_MISSING", "", "Plan must declare required or not_applicable")
    if applicability == "not_applicable":
        if not str(plan.get("not_applicable_reason") or "").strip():
            flag(flags, "NA_REASON_MISSING", "", "A human-readable reason is required")
        if seeds:
            flag(flags, "NA_CONTRADICTS_ELIGIBLE_SEED", "", "Eligible seed reviews exist")
    if applicability == "required":
        if not seeds:
            flag(flags, "ELIGIBLE_SEED_MISSING", "", "At least one human-verified eligible seed is required")
        if "reference_list" not in methods:
            flag(flags, "REFERENCE_LIST_METHOD_MISSING", "", "Backward reference-list checking is mandatory")
        if not plan.get("human_approval", {}).get("approved"):
            flag(flags, "PLAN_NOT_HUMAN_APPROVED", "", "Citation-search plan requires human approval")

    master_ids: set[str] = set()
    for row in master:
        rid = str(row.get("record_id") or row.get("Record_ID") or "")
        if not rid:
            flag(flags, "MASTER_RECORD_ID_MISSING", "", "Master record has no stable ID")
        elif rid in master_ids:
            flag(flags, "DUPLICATE_MASTER_RECORD_ID", rid, "Stable IDs must be unique")
        master_ids.add(rid)

    run_keys: set[tuple[str, str]] = set()
    discovered_ids: set[str] = set()
    for row in runs:
        run_id = str(row.get("run_id") or "")
        seed_id, method = str(row.get("seed_review_id") or ""), str(row.get("method") or "")
        key = (seed_id, method)
        if key in run_keys:
            flag(flags, "DUPLICATE_SEED_METHOD_RUN", run_id, f"{seed_id}/{method}")
        run_keys.add(key)
        if seed_id not in seeds:
            flag(flags, "UNPLANNED_OR_INELIGIBLE_SEED", run_id, seed_id)
        if method not in methods:
            flag(flags, "UNPLANNED_METHOD", run_id, method)
        if row.get("plan_version") != plan.get("version") or row.get("plan_sha256") != plan_hash:
            flag(flags, "PLAN_CONTRACT_MISMATCH", run_id, "Version or SHA-256 does not match plan")
        snapshot = Path(str(row.get("source_snapshot_path") or ""))
        if not snapshot.is_file():
            flag(flags, "SOURCE_SNAPSHOT_MISSING", run_id, str(snapshot))
        elif digest(snapshot) != row.get("source_snapshot_sha256"):
            flag(flags, "SOURCE_SNAPSHOT_HASH_INVALID", run_id, str(snapshot))
        if row.get("status") == "pending":
            flag(flags, "CITATION_SEARCH_PENDING", run_id, f"{seed_id}/{method}")
        if row.get("status") == "not_available" and not str(row.get("limitation") or "").strip():
            flag(flags, "LIMITATION_MISSING", run_id, "not_available requires a limitation")
        if not row.get("human_verification", {}).get("verified"):
            flag(flags, "RUN_NOT_HUMAN_VERIFIED", run_id, "")
        discovered_ids.update(str(x) for x in row.get("candidate_record_ids", []))

    if applicability == "required":
        for seed_id in seeds:
            if (seed_id, "reference_list") not in run_keys:
                flag(flags, "REFERENCE_LIST_RUN_MISSING", seed_id, "No completed or documented run")
            if "cited_by" in methods and (seed_id, "cited_by") not in run_keys:
                flag(flags, "CITED_BY_RUN_MISSING", seed_id, "No completed or documented run")

    for rid in discovered_ids:
        if rid not in master_ids:
            flag(flags, "DISCOVERED_RECORD_NOT_IN_MASTER", rid, "Citation-search candidate did not enter master corpus")

    crosswalk_keys: set[tuple[str, str]] = set()
    unresolved = 0
    for row in crosswalk:
        seed_id = str(row.get("seed_review_id") or "")
        ref_id = str(row.get("prior_review_reference_id") or "")
        key = (seed_id, ref_id)
        if key in crosswalk_keys:
            flag(flags, "DUPLICATE_CROSSWALK_ROW", ref_id, seed_id)
        crosswalk_keys.add(key)
        if seed_id not in seeds:
            flag(flags, "CROSSWALK_SEED_NOT_PLANNED", ref_id, seed_id)
        if not row.get("human_verified"):
            flag(flags, "CROSSWALK_NOT_HUMAN_VERIFIED", ref_id, "")
        mid = row.get("master_record_id")
        if mid is not None and str(mid) not in master_ids:
            flag(flags, "CROSSWALK_MASTER_RECORD_MISSING", ref_id, str(mid))
        disposition = row.get("eligibility_disposition")
        if disposition in {"unresolved", "awaiting_screening", "awaiting_full_text"}:
            unresolved += 1
            if not row.get("pi_exception_id"):
                flag(flags, "UNRESOLVED_PRIOR_REVIEW_STUDY", ref_id, str(row.get("rationale") or ""))
        if row.get("crosswalk_status") == "not_found" and not row.get("pi_exception_id"):
            flag(flags, "PRIOR_REVIEW_REFERENCE_NOT_FOUND", ref_id, str(row.get("rationale") or ""))

    prisma_other_count = None
    if args.prisma_state:
        try:
            prisma = json.loads(args.prisma_state.read_text(encoding="utf-8"))
            counts = prisma.get("other_methods", {}).get("source_counts", {})
            prisma_other_count = sum(v for k, v in counts.items() if "citation" in k.lower() or "reference" in k.lower())
            if prisma_other_count != len(discovered_ids):
                flag(flags, "PRISMA_OTHER_METHODS_MISMATCH", "", f"PRISMA={prisma_other_count}; unique citation candidates={len(discovered_ids)}")
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            flag(flags, "INVALID_PRISMA_STATE", "", str(exc))

    args.out_dir.mkdir(parents=True, exist_ok=True)
    with (args.out_dir / "citation_search_flags.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["severity", "code", "item_id", "detail"])
        writer.writeheader(); writer.writerows(flags)
    summary = {
        "applicability": applicability,
        "eligible_seed_reviews": len(seeds),
        "citation_search_runs": len(runs),
        "unique_candidate_records": len(discovered_ids),
        "crosswalk_rows": len(crosswalk),
        "unresolved_crosswalk_rows": unresolved,
        "prisma_citation_records": prisma_other_count,
        "blocking_flags": sum(x["severity"] == "BLOCK" for x in flags),
        "citation_search_audit_pass": not any(x["severity"] == "BLOCK" for x in flags),
    }
    (args.out_dir / "citation_search_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["citation_search_audit_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
