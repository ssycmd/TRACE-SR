#!/usr/bin/env python3
"""Build one-record Stage 3 model requests without making eligibility decisions."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


VISIBLE_FIELDS = ("title", "abstract", "publication_type", "identifier", "registry_link")


def canonical_hash(value) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(payload).hexdigest()


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", required=True, type=Path)
    parser.add_argument("--rulebook", required=True, type=Path)
    parser.add_argument("--prompt", required=True, type=Path)
    parser.add_argument("--pass-id", required=True, choices=["A1", "A2"])
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--reference-answer-state", required=True, choices=["sealed", "not_available"])
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    rulebook = json.loads(args.rulebook.read_text(encoding="utf-8"))
    if rulebook.get("status") != "approved":
        raise SystemExit("Rulebook must be approved")
    prompt_text = args.prompt.read_text(encoding="utf-8")
    prompt_sha = file_hash(args.prompt)
    rulebook_sha = file_hash(args.rulebook)
    rows = []
    seen = set()
    for record in load_jsonl(args.corpus):
        record_id = str(record.get("record_id") or "")
        if not record_id or record_id in seen:
            raise SystemExit(f"Missing or duplicate record_id: {record_id!r}")
        seen.add(record_id)
        request = {
            "schema_version": "1.0",
            "run_id": args.run_id,
            "pass_id": args.pass_id,
            "record_id": record_id,
            "input_record_sha256": canonical_hash(record),
            "reference_answer_state": args.reference_answer_state,
            "other_pass_output_visible": False,
            "prompt_sha256": prompt_sha,
            "rulebook_sha256": rulebook_sha,
            "prompt": prompt_text,
            "rulebook": rulebook,
            "record": {field: record.get(field) for field in VISIBLE_FIELDS},
            "required_response": "screening-decision-v1.4 structured model judgment"
        }
        request["model_request_sha256"] = canonical_hash(request)
        rows.append(request)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")
    print(json.dumps({"requests": len(rows), "pass_id": args.pass_id, "out": str(args.out)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
