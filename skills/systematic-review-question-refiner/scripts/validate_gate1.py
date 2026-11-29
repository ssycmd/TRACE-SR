#!/usr/bin/env python3
"""Validate core Gate 1 invariants without third-party dependencies."""

import argparse
import json
import sys
from pathlib import Path

REQUIRED = {"topic_id", "version", "date", "status", "review_type", "framework", "primary_question", "primary_estimand", "population", "focal_concept", "outcomes", "time_windows", "eligible_designs", "report_eligibility", "analysis_units", "evidence_strata", "non_pooling_rules", "governance", "questionnaire_responses", "unresolved_items"}


def validate(data):
    errors = []
    missing = sorted(REQUIRED - data.keys())
    if missing:
        errors.append("Missing required keys: " + ", ".join(missing))
    if data.get("status") not in {"provisional", "approved", "superseded"}:
        errors.append("status must be provisional, approved, or superseded")
    if data.get("status") == "approved" and not data.get("approval_statement"):
        errors.append("approved specifications require the exact approval_statement")
    for key in ("outcomes", "time_windows", "eligible_designs", "evidence_strata", "questionnaire_responses"):
        if key in data and not data[key]:
            errors.append(f"{key} must not be empty")
    names = {x.get("name") for x in data.get("outcomes", []) if isinstance(x, dict)}
    estimand = data.get("primary_estimand", {})
    primary = estimand.get("outcome") if isinstance(estimand, dict) else None
    if primary and primary not in names:
        errors.append("primary_estimand.outcome must match an outcome name")
    unresolved = [x for x in data.get("questionnaire_responses", []) if isinstance(x, dict) and x.get("resolution_status") == "unresolved"]
    if unresolved and not data.get("unresolved_items"):
        errors.append("unresolved responses require unresolved_items with downstream effects")
    for item in data.get("unresolved_items", []):
        if not isinstance(item, dict) or not item.get("item") or not item.get("downstream_effect"):
            errors.append("each unresolved item requires item and downstream_effect")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("gate1_json", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.gate1_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate(data)
    if errors:
        for error in errors:
            print("ERROR:", error)
        return 1
    print("Gate 1 core invariants: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
