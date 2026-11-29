#!/usr/bin/env python3
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

parser = argparse.ArgumentParser(description="Initialize a PI-gated systematic-review project")
parser.add_argument("project_dir")
parser.add_argument("--topic", required=True)
args = parser.parse_args()

root = Path(args.project_dir).expanduser().resolve()
folders = ["protocol", "protocol/gate1", "searches", "searches/search_design", "searches/search_design/audit", "searches/search_freeze", "searches/raw_exports", "searches/dedup", "searches/dedup/audit", "searches/citation_search", "searches/citation_search/snapshots", "searches/citation_search/audit", "screening", "screening/stage3_runs", "full_texts", "full_texts/retrieval_audit", "extraction", "extraction/audit", "analysis", "reporting", "reporting/prisma"]
root.mkdir(parents=True, exist_ok=True)
for folder in folders:
    (root / folder).mkdir(exist_ok=True)

state_path = root / "review_state.json"
if state_path.exists():
    raise SystemExit(f"Refusing to overwrite existing state: {state_path}")

state = {
    "schema_version": 4,
    "topic": args.topic,
    "created_at_utc": datetime.now(timezone.utc).isoformat(),
    "current_stage": "stage_1_pico",
    "gate_status": {f"gate_{i}": "pending" for i in range(1, 7)},
    "last_completed_action": "project_initialized",
    "next_action": "initialize_standardized_gate1_questionnaire",
    "counts": {},
    "unresolved_items": [],
    "artifacts": {"project_root": str(root)},
}
state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
(root / "protocol" / "amendments.md").write_text("# Protocol amendments\n\n", encoding="utf-8")
print(state_path)
