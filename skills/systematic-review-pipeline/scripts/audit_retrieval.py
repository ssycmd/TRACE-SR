#!/usr/bin/env python3
"""Audit retrieval attempts and prevent access status from becoming eligibility."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path


def load_jsonl(path, key, flags, label):
    rows, seen = [], set()
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip(): continue
            try: row = json.loads(line)
            except json.JSONDecodeError as exc:
                flags.append({"report_id":"", "severity":"BLOCK", "code":"INVALID_JSON", "detail":f"{label}:{line_no}:{exc}"}); continue
            value = str(row.get(key) or "")
            if not value: flags.append({"report_id":str(row.get("report_id") or ""), "severity":"BLOCK", "code":f"MISSING_{key.upper()}", "detail":f"{label}:{line_no}"})
            elif value in seen: flags.append({"report_id":str(row.get("report_id") or ""), "severity":"BLOCK", "code":f"DUPLICATE_{key.upper()}", "detail":value})
            seen.add(value); rows.append(row)
    return rows


def main():
    p = argparse.ArgumentParser(); p.add_argument("--attempts", required=True, type=Path); p.add_argument("--closures", required=True, type=Path); p.add_argument("--out-dir", required=True, type=Path); args = p.parse_args()
    flags = []; attempts = load_jsonl(args.attempts, "attempt_id", flags, "attempts"); closures = load_jsonl(args.closures, "report_id", flags, "closures")
    by_report = defaultdict(list)
    for row in attempts:
        rid = str(row.get("report_id") or ""); by_report[rid].append(row)
        forbidden = [key for key in ("decision", "exclusion_code", "primary_rule_id", "eligible") if row.get(key) not in (None, "")]
        if forbidden: flags.append({"report_id":rid, "severity":"BLOCK", "code":"ELIGIBILITY_FIELD_IN_RETRIEVAL_LOG", "detail":",".join(forbidden)})
        if row.get("result") == "retrieved":
            file = Path(row.get("local_file_path") or "")
            if row.get("completeness") != "complete" or not file.is_file():
                flags.append({"report_id":rid, "severity":"BLOCK", "code":"RETRIEVED_FILE_INCOMPLETE_OR_MISSING", "detail":str(file)})
            elif hashlib.sha256(file.read_bytes()).hexdigest() != row.get("local_file_sha256"):
                flags.append({"report_id":rid, "severity":"BLOCK", "code":"RETRIEVED_FILE_HASH_MISMATCH", "detail":str(file)})
        if row.get("result") == "technical_failure" and row.get("retry_eligible") is not True:
            flags.append({"report_id":rid, "severity":"BLOCK", "code":"TECHNICAL_FAILURE_NOT_RETRYABLE", "detail":str(row.get("attempt_id"))})
    for rid, rows in by_report.items():
        numbers = sorted(x.get("attempt_number") for x in rows if isinstance(x.get("attempt_number"), int))
        if numbers != list(range(1, len(rows)+1)):
            flags.append({"report_id":rid, "severity":"BLOCK", "code":"ATTEMPT_NUMBER_SEQUENCE_INVALID", "detail":str(numbers)})

    for row in closures:
        rid = str(row.get("report_id") or ""); rows = by_report.get(rid, []); status = row.get("retrieval_status")
        routes = {str(x.get("route")) for x in rows}; required = set(row.get("required_routes") or [])
        success_complete = any(x.get("result") == "retrieved" and x.get("completeness") == "complete" for x in rows)
        if row.get("scientific_decision") not in (None, ""):
            flags.append({"report_id":rid, "severity":"BLOCK", "code":"RETRIEVAL_CLOSURE_HAS_SCIENTIFIC_DECISION", "detail":str(row.get("scientific_decision"))})
        if status == "retrieved_complete" and not success_complete:
            flags.append({"report_id":rid, "severity":"BLOCK", "code":"COMPLETE_STATUS_WITHOUT_COMPLETE_ATTEMPT", "detail":""})
        if status in {"not_retrieved", "no_publication_found"}:
            exhausted = bool(rows) and required.issubset(routes) and not any(x.get("retry_eligible") for x in rows)
            pi_closed = row.get("closed_by_pi") is True and bool(row.get("pi_closure_statement"))
            if row.get("closed") is not True or not (exhausted or pi_closed):
                flags.append({"report_id":rid, "severity":"BLOCK", "code":"UNSUPPORTED_RETRIEVAL_CLOSURE", "detail":f"routes={sorted(routes)} required={sorted(required)}"})
            if row.get("e08_assigned") is not True:
                flags.append({"report_id":rid, "severity":"BLOCK", "code":"CLOSED_NONRETRIEVAL_WITHOUT_E08", "detail":""})
        elif row.get("e08_assigned") is True:
            flags.append({"report_id":rid, "severity":"BLOCK", "code":"E08_ASSIGNED_TO_NON_E08_STATUS", "detail":str(status)})

    args.out_dir.mkdir(parents=True, exist_ok=True)
    with (args.out_dir / "retrieval_audit_flags.csv").open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=["report_id","severity","code","detail"]); w.writeheader(); w.writerows(flags)
    summary = {"attempts":len(attempts), "reports_with_attempts":len(by_report), "closures":len(closures), "blocking_flags":sum(x["severity"]=="BLOCK" for x in flags), "retrieval_audit_pass":not any(x["severity"]=="BLOCK" for x in flags)}
    (args.out_dir / "retrieval_audit_summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary, indent=2)); return 0 if summary["retrieval_audit_pass"] else 2


if __name__ == "__main__": raise SystemExit(main())
