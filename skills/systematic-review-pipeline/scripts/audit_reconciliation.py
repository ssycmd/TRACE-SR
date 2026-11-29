#!/usr/bin/env python3
"""Audit dual-pass reconciliation transitions before candidate-set freeze."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def read_rows(path: Path, key: str) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fields = reader.fieldnames or []
    if key not in fields:
        raise ValueError(f"{path}: missing identifier column {key!r}")
    return rows, fields


def index_unique(rows: list[dict[str, str]], key: str, label: str, flags: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for row in rows:
        ident = (row.get(key) or "").strip()
        if not ident:
            flags.append({"record_id": "", "severity": "BLOCK", "code": "MISSING_ID", "detail": label})
            continue
        if ident in out:
            flags.append({"record_id": ident, "severity": "BLOCK", "code": "DUPLICATE_ID", "detail": label})
        out[ident] = row
    return out


def norm(value: str | None) -> str:
    return (value or "").strip().upper()


def is_context_allowed(row: dict[str, str], code_col: str) -> bool:
    code = norm(row.get(code_col))
    return any(token in code for token in ("SECONDARY_CONTEXT", "PROTOCOL_CONTEXT", "REGISTRY_CONTEXT", "GUIDELINE_CONTEXT"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pass-a1", required=True, type=Path)
    parser.add_argument("--pass-a2", required=True, type=Path)
    parser.add_argument("--reconciled", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--id-column", default="master_id")
    parser.add_argument("--a1-decision", default="a1_decision")
    parser.add_argument("--a2-decision", default="a2_decision")
    parser.add_argument("--final-decision", default="reconciled_decision")
    parser.add_argument("--final-code", default="reconciled_code")
    parser.add_argument("--protocol-criterion", default="protocol_criterion")
    parser.add_argument("--quoted-evidence", default="quoted_evidence")
    parser.add_argument("--adjudicator", default="adjudicator")
    parser.add_argument("--adjudication-date", default="adjudication_date")
    parser.add_argument("--confidence", default="confidence")
    parser.add_argument("--retrieval-inventory", type=Path)
    parser.add_argument("--retrieval-id-column", default="master_id")
    args = parser.parse_args()

    flags: list[dict[str, str]] = []
    a1_rows, _ = read_rows(args.pass_a1, args.id_column)
    a2_rows, _ = read_rows(args.pass_a2, args.id_column)
    rec_rows, rec_fields = read_rows(args.reconciled, args.id_column)
    a1 = index_unique(a1_rows, args.id_column, "pass_a1", flags)
    a2 = index_unique(a2_rows, args.id_column, "pass_a2", flags)
    rec = index_unique(rec_rows, args.id_column, "reconciled", flags)

    all_ids = set(a1) | set(a2) | set(rec)
    if set(a1) != set(a2) or set(a1) != set(rec):
        flags.append({
            "record_id": "", "severity": "BLOCK", "code": "IDENTIFIER_SET_MISMATCH",
            "detail": f"A1={len(a1)} A2={len(a2)} reconciled={len(rec)} union={len(all_ids)}",
        })

    transitions: Counter[tuple[str, str, str]] = Counter()
    required = [args.protocol_criterion, args.quoted_evidence, args.adjudicator, args.adjudication_date, args.confidence]
    for ident in sorted(set(a1) & set(a2) & set(rec)):
        d1 = norm(a1[ident].get(args.a1_decision))
        d2 = norm(a2[ident].get(args.a2_decision))
        final = norm(rec[ident].get(args.final_decision))
        transitions[(d1, d2, final)] += 1
        if d1 == d2 == "RETRIEVE" and final == "EXCLUDE":
            flags.append({"record_id": ident, "severity": "BLOCK", "code": "CONSENSUS_RETRIEVE_DOWNGRADED", "detail": "RETRIEVE|RETRIEVE -> EXCLUDE"})
        if d1 == d2 == "RETRIEVE" and final == "CONTEXT" and not is_context_allowed(rec[ident], args.final_code):
            flags.append({"record_id": ident, "severity": "BLOCK", "code": "CONSENSUS_RETRIEVE_INVALID_CONTEXT", "detail": rec[ident].get(args.final_code, "")})
        if d1 != d2:
            missing = [field for field in required if field not in rec_fields or not (rec[ident].get(field) or "").strip()]
            if missing:
                flags.append({"record_id": ident, "severity": "BLOCK", "code": "DISAGREEMENT_DECISION_UNDOCUMENTED", "detail": ",".join(missing)})

    if args.retrieval_inventory:
        inv_rows, _ = read_rows(args.retrieval_inventory, args.retrieval_id_column)
        inv = index_unique(inv_rows, args.retrieval_id_column, "retrieval_inventory", flags)
        expected = {ident for ident, row in rec.items() if norm(row.get(args.final_decision)) in {"RETRIEVE", "UNRESOLVED_RETRIEVE"}}
        if expected != set(inv):
            flags.append({"record_id": "", "severity": "BLOCK", "code": "RETRIEVAL_SET_MISMATCH", "detail": f"expected={len(expected)} inventory={len(inv)}"})

    args.out_dir.mkdir(parents=True, exist_ok=True)
    transition_rows = [
        {"a1_decision": key[0], "a2_decision": key[1], "final_decision": key[2], "n": value}
        for key, value in sorted(transitions.items())
    ]
    with (args.out_dir / "reconciliation_transition_matrix.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["a1_decision", "a2_decision", "final_decision", "n"])
        writer.writeheader()
        writer.writerows(transition_rows)
    with (args.out_dir / "reconciliation_audit_flags.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["record_id", "severity", "code", "detail"])
        writer.writeheader()
        writer.writerows(flags)

    summary = {
        "records": len(set(a1) & set(a2) & set(rec)),
        "transition_matrix": transition_rows,
        "blocking_flags": sum(flag["severity"] == "BLOCK" for flag in flags),
        "freeze_allowed": not any(flag["severity"] == "BLOCK" for flag in flags),
        "rule": "Freeze requires zero unresolved blocking flags or a dated, versioned PI exception.",
    }
    (args.out_dir / "reconciliation_audit_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["freeze_allowed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
