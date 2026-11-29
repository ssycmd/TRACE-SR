#!/usr/bin/env python3
"""Create a reproducible rule-and-strength-stratified sample of consensus citation-context records."""

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path


def load(path):
    rows = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                rows[row["record_id"]] = row
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pass-a1", required=True, type=Path)
    parser.add_argument("--pass-a2", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--minimum", type=int, default=59)
    args = parser.parse_args()

    a1, a2 = load(args.pass_a1), load(args.pass_a2)
    if set(a1) != set(a2):
        raise SystemExit("A1 and A2 record sets differ")
    frame = []
    strata = defaultdict(list)
    for rid in sorted(a1):
        if a1[rid].get("decision") == a2[rid].get("decision") == "citation_context":
            rule = str(a1[rid].get("primary_rule_id") or a2[rid].get("primary_rule_id") or "UNSPECIFIED")
            strength = str(a1[rid].get("article_type_evidence_strength") or a2[rid].get("article_type_evidence_strength") or "UNSPECIFIED")
            stratum = rule + "::" + strength
            priorities={a1[rid].get("review_priority"),a2[rid].get("review_priority")}
            priority="P1" if "P1" in priorities else "P2" if "P2" in priorities else "P3"
            row = {"record_id": rid, "primary_rule_stratum": stratum, "input_record_sha256": a1[rid].get("input_record_sha256"), "review_priority": priority}
            frame.append(row); strata[stratum].append(row)

    rng = random.Random(args.seed)
    selected = []
    selected_ids = set()
    for rule in sorted(strata):
        row = rng.choice(strata[rule])
        selected.append(row); selected_ids.add(row["record_id"])
    target = min(len(frame), max(args.minimum, len(strata)))
    remaining = [row for row in frame if row["record_id"] not in selected_ids]
    rng.shuffle(remaining)
    selected.extend(remaining[: max(0, target - len(selected))])
    selected = sorted(selected, key=lambda row: row["record_id"])

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in (("consensus_citation_context_frame.csv", frame), ("consensus_citation_context_sample.csv", selected)):
        with (args.out_dir / name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["record_id", "primary_rule_stratum", "input_record_sha256", "review_priority"])
            writer.writeheader(); writer.writerows(rows)
    priority_counts={key:sum(row["review_priority"]==key for row in selected) for key in ("P1","P2","P3")}
    manifest = {"seed": args.seed, "minimum_requested": args.minimum, "frame_size": len(frame), "rule_strata": {key: len(value) for key, value in sorted(strata.items())}, "target_size": target, "sample_size": len(selected), "priority_counts": priority_counts, "selected_record_ids": [row["record_id"] for row in selected]}
    (args.out_dir / "consensus_citation_context_sample_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
