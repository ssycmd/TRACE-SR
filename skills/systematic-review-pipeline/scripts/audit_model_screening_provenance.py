#!/usr/bin/env python3
"""Block Stage 3 pass outputs that lack a real one-record model inference trail."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


def canonical_hash(value) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(payload).hexdigest()


def read_jsonl(path: Path, id_field: str, flags: list[dict], label: str) -> dict[str, dict]:
    rows = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            flags.append({"record_id": "", "code": "INVALID_JSON", "detail": f"{label}:{number}:{exc}"})
            continue
        key = str(row.get(id_field) or "")
        if not key or key in rows:
            flags.append({"record_id": str(row.get("record_id") or ""), "code": "MISSING_OR_DUPLICATE_ID", "detail": f"{label}:{key}"})
        rows[key] = row
    return rows


def flag(flags, record_id, code, detail=""):
    flags.append({"record_id": record_id, "code": code, "detail": detail})


MODEL_JUDGMENT_FIELDS = (
    "decision", "decision_basis", "primary_rule_id", "secondary_rule_ids",
    "criterion_assessments", "rationale", "confidence",
    "article_type_evidence_strength", "primary_trial_signals",
    "human_review_required", "human_review_reasons", "review_priority"
)


def semantic_value(field, value):
    """Ignore only deterministic character offsets added after model judgment."""
    if field != "criterion_assessments" or not isinstance(value, list):
        return value
    normalized = []
    for assessment in value:
        item = dict(assessment)
        item["evidence_anchors"] = [
            {key: val for key, val in anchor.items() if key not in {"char_start", "char_end"}}
            for anchor in item.get("evidence_anchors") or []
        ]
        normalized.append(item)
    return normalized


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pass-id", required=True, choices=["A1", "A2"])
    parser.add_argument("--corpus", required=True, type=Path)
    parser.add_argument("--requests", required=True, type=Path)
    parser.add_argument("--decisions", required=True, type=Path)
    parser.add_argument("--events", required=True, type=Path)
    parser.add_argument("--raw-responses", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()

    flags: list[dict] = []
    corpus = read_jsonl(args.corpus, "record_id", flags, "corpus")
    requests = read_jsonl(args.requests, "record_id", flags, "requests")
    decisions = read_jsonl(args.decisions, "record_id", flags, "decisions")
    events = read_jsonl(args.events, "inference_event_id", flags, "events")
    responses = read_jsonl(args.raw_responses, "inference_event_id", flags, "raw_responses")

    expected = set(corpus)
    for label, rows in (("requests", requests), ("decisions", decisions)):
        if set(rows) != expected:
            flag(flags, "", "RECORD_SET_MISMATCH", f"{label}={len(rows)} corpus={len(corpus)}")
    event_record_ids = [str(row.get("record_id") or "") for row in events.values()]
    if len(events) != len(corpus) or set(event_record_ids) != expected or len(event_record_ids) != len(set(event_record_ids)):
        flag(flags, "", "EVENT_RECORD_SET_MISMATCH", f"events={len(events)} corpus={len(corpus)}")
    if set(responses) != set(events):
        flag(flags, "", "RAW_RESPONSE_EVENT_SET_MISMATCH", f"responses={len(responses)} events={len(events)}")

    events_by_record = {str(row.get("record_id") or ""): row for row in events.values()}
    for record_id in sorted(expected):
        request = requests.get(record_id, {})
        decision = decisions.get(record_id, {})
        event = events_by_record.get(record_id, {})
        event_id = str(event.get("inference_event_id") or "")
        response_row = responses.get(event_id, {})

        request_without_hash = dict(request)
        stated_request_hash = request_without_hash.pop("model_request_sha256", None)
        actual_request_hash = canonical_hash(request_without_hash)
        if stated_request_hash != actual_request_hash:
            flag(flags, record_id, "REQUEST_HASH_INVALID")
        raw_response = response_row.get("raw_response")
        actual_response_hash = canonical_hash(raw_response) if "raw_response" in response_row else ""
        if not isinstance(raw_response, dict):
            flag(flags, record_id, "RAW_RESPONSE_NOT_STRUCTURED_OBJECT")

        required_event = {
            "schema_version", "inference_event_id", "judgment_backend", "decision_origin",
            "pass_id", "record_id", "input_record_sha256", "provider", "model_name",
            "model_version", "parameters", "prompt_sha256", "rulebook_sha256",
            "model_request_sha256", "model_response_sha256", "started_at_utc",
            "completed_at_utc", "records_in_inference", "reference_answer_state",
            "other_pass_output_visible"
        }
        missing = sorted(required_event - set(event))
        if missing:
            flag(flags, record_id, "EVENT_FIELDS_MISSING", ",".join(missing))
        if event.get("judgment_backend") != "llm" or event.get("decision_origin") != "model_output":
            flag(flags, record_id, "NON_MODEL_JUDGMENT_BACKEND")
        if event.get("records_in_inference") != 1:
            flag(flags, record_id, "BENCHMARK_EVENT_NOT_SINGLE_RECORD")
        if event.get("pass_id") != args.pass_id or event.get("other_pass_output_visible") is not False:
            flag(flags, record_id, "PASS_ISOLATION_INVALID")
        if not event.get("provider") or not event.get("model_name") or not event.get("model_version"):
            flag(flags, record_id, "MODEL_IDENTITY_MISSING")
        if event.get("model_request_sha256") != actual_request_hash:
            flag(flags, record_id, "EVENT_REQUEST_HASH_MISMATCH")
        if event.get("model_response_sha256") != actual_response_hash:
            flag(flags, record_id, "EVENT_RESPONSE_HASH_MISMATCH")

        required_decision = {"judgment_backend", "decision_origin", "inference_event_id", "model_request_sha256", "model_response_sha256"}
        missing_decision = sorted(required_decision - set(decision))
        if missing_decision:
            flag(flags, record_id, "DECISION_INFERENCE_FIELDS_MISSING", ",".join(missing_decision))
        if decision.get("judgment_backend") != "llm" or decision.get("decision_origin") != "model_output":
            flag(flags, record_id, "DECISION_NOT_MODEL_OUTPUT")
        if decision.get("inference_event_id") != event_id:
            flag(flags, record_id, "DECISION_EVENT_LINK_INVALID")
        if decision.get("model_request_sha256") != actual_request_hash or decision.get("model_response_sha256") != actual_response_hash:
            flag(flags, record_id, "DECISION_MODEL_HASH_MISMATCH")
        if response_row.get("record_id") != record_id or response_row.get("pass_id") != args.pass_id:
            flag(flags, record_id, "RAW_RESPONSE_LINK_INVALID")
        if isinstance(raw_response, dict):
            missing_judgment = [field for field in MODEL_JUDGMENT_FIELDS if field not in raw_response]
            if missing_judgment:
                flag(flags, record_id, "RAW_MODEL_JUDGMENT_FIELDS_MISSING", ",".join(missing_judgment))
            for field in MODEL_JUDGMENT_FIELDS:
                if field in raw_response and semantic_value(field, raw_response.get(field)) != semantic_value(field, decision.get(field)):
                    flag(flags, record_id, "DECISION_DIFFERS_FROM_RAW_MODEL_OUTPUT", field)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    with (args.out_dir / "model_provenance_flags.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["record_id", "code", "detail"])
        writer.writeheader(); writer.writerows(flags)
    summary = {
        "schema_version": "1.0", "pass_id": args.pass_id, "corpus_records": len(corpus),
        "requests": len(requests), "decisions": len(decisions), "events": len(events),
        "raw_responses": len(responses), "blocking_flags": len(flags), "freeze_allowed": not flags
    }
    (args.out_dir / "model_provenance_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if not flags else 2


if __name__ == "__main__":
    raise SystemExit(main())
