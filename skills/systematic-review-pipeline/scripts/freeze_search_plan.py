#!/usr/bin/env python3
"""Freeze a human-approved, database-specific search plan without executing it."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--plan", required=True, type=Path)
    p.add_argument("--gate1", required=True, type=Path)
    p.add_argument("--stage2-handoff", required=True, type=Path)
    p.add_argument("--out-dir", required=True, type=Path)
    a = p.parse_args()
    if a.out_dir.exists() and any(a.out_dir.iterdir()):
        raise SystemExit("Refusing to overwrite a non-empty search freeze directory")
    plan = json.loads(a.plan.read_text(encoding="utf-8"))
    gate1_hash = sha_bytes(a.gate1.read_bytes())
    handoff_hash = sha_bytes(a.stage2_handoff.read_bytes())
    if plan.get("status") != "approved" or not plan.get("human_approval", {}).get("approved"):
        raise SystemExit("Search plan must be human approved")
    if plan.get("gate1_sha256") != gate1_hash:
        raise SystemExit("Gate 1 hash mismatch")
    if plan.get("stage2_handoff_sha256") != handoff_hash:
        raise SystemExit("Stage 2 handoff hash mismatch")
    source_ids = []
    for t in plan.get("translations", []):
        sid = str(t.get("source_id") or "")
        if not sid or sid in source_ids:
            raise SystemExit(f"Missing or duplicate source_id: {sid}")
        source_ids.append(sid)
        if t.get("peer_review_status") not in {"human_verified", "human_corrected"} or not t.get("peer_reviewer_id"):
            raise SystemExit(f"Search translation {sid} lacks human peer review")
        query = str(t.get("exact_query") or "")
        if not query.strip():
            raise SystemExit(f"Search translation {sid} has no exact query")
        t["query_sha256"] = sha_bytes(query.encode("utf-8"))
    a.out_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="search-design-audit-", dir=str(a.out_dir.parent)) as temporary:
        design_audit = Path(temporary)
        result = subprocess.run([sys.executable, str(Path(__file__).with_name("audit_search_design.py")), "--plan", str(a.plan), "--out-dir", str(design_audit)])
        if result.returncode:
            raise SystemExit("Search design audit failed; correct the blocking flags before freeze")
        a.out_dir.mkdir(parents=True, exist_ok=True)
        artifacts = a.out_dir / "design_artifacts"; artifacts.mkdir()
        for key in ("block_selection_file", "term_ledger_file", "peer_review_file", "sentinel_validation_file"):
            source = Path(plan[key]).expanduser()
            if not source.is_absolute(): source = (a.plan.parent / source).resolve()
            destination = artifacts / source.name
            shutil.copy2(source, destination)
            plan[key] = str(destination.relative_to(a.out_dir))
        shutil.copytree(design_audit, a.out_dir / "design_audit")
    shutil.copy2(a.stage2_handoff, artifacts / "stage2-handoff.json")
    qdir = a.out_dir / "queries"; qdir.mkdir()
    for t in plan["translations"]:
        (qdir / f"{t['source_id']}.txt").write_text(t["exact_query"] + ("" if t["exact_query"].endswith("\n") else "\n"), encoding="utf-8")
    frozen = a.out_dir / "search-plan.frozen.json"
    frozen.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest = {
        "topic_id": plan["topic_id"], "version": plan["version"],
        "gate1_sha256": gate1_hash, "stage2_handoff_sha256": handoff_hash, "search_plan_sha256": sha_bytes(frozen.read_bytes()),
        "design_artifacts": {path.name: sha_bytes(path.read_bytes()) for path in sorted(artifacts.iterdir())},
        "sources": [{"source_id": t["source_id"], "query_sha256": t["query_sha256"]} for t in plan["translations"]],
        "human_approval": plan["human_approval"],
    }
    (a.out_dir / "search-freeze-manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
