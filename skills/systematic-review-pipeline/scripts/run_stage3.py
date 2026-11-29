#!/usr/bin/env python3
"""Checkpointed Stage 3 controller for isolated dual-pass screening.

Model execution remains provider-specific. This controller prepares isolated
one-record model requests, registers immutable model outputs and raw inference
artifacts, runs deterministic audits, and blocks an unsupported Gate 3 freeze.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


HERE = Path(__file__).resolve().parent


def now(): return datetime.now(timezone.utc).isoformat()
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def run_dir(project, run_id): return Path(project).expanduser().resolve() / "screening" / "stage3_runs" / run_id


def load(project, run_id):
    root = run_dir(project, run_id); path = root / "run_manifest.json"
    if not path.exists(): raise SystemExit(f"Stage 3 run not prepared: {path}")
    return root, path, json.loads(path.read_text(encoding="utf-8"))


def save(path, manifest):
    manifest["updated_at_utc"] = now()
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def checkpoint(manifest, name, **extra):
    manifest["checkpoints"].append({"name": name, "timestamp": now(), **extra})


def verify_registered_artifacts(manifest):
    failures=[]
    for pid in ("A1","A2"):
        for field in ("model_requests","decisions","provenance","inference_events","raw_responses"):
            item=manifest["passes"][pid].get(field)
            if not item: failures.append(f"{pid}:{field}:missing"); continue
            path=Path(item["path"])
            if not path.is_file() or digest(path)!=item["sha256"]: failures.append(f"{pid}:{field}:hash_mismatch")
    if failures: raise SystemExit("Registered pass artifacts changed: "+", ".join(failures))


def copy_frozen(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(source, destination)
    destination.chmod(0o444); return digest(destination)


def cmd_prepare(args):
    root = run_dir(args.project_dir, args.run_id)
    if root.exists(): raise SystemExit(f"Refusing to overwrite existing run: {root}")
    root.mkdir(parents=True)
    sources = {"corpus": Path(args.corpus).resolve(), "rulebook": Path(args.rulebook).resolve(), "A1_prompt": Path(args.a1_prompt).resolve(), "A2_prompt": Path(args.a2_prompt).resolve()}
    rulebook = json.loads(sources["rulebook"].read_text(encoding="utf-8"))
    if rulebook.get("status") != "approved": raise SystemExit("Rulebook must be approved")
    common_hashes = {key: digest(path) for key, path in sources.items()}
    passes = {}
    for pid in ("A1", "A2"):
        input_dir = root / "passes" / pid / "input"; output_dir = root / "passes" / pid / "output"
        output_dir.mkdir(parents=True)
        prompt_key = f"{pid}_prompt"
        input_hashes = {
            "corpus": copy_frozen(sources["corpus"], input_dir / "corpus"),
            "rulebook": copy_frozen(sources["rulebook"], input_dir / "rulebook.json"),
            "prompt": copy_frozen(sources[prompt_key], input_dir / "prompt.txt"),
        }
        allowed = [str(input_dir / "corpus"), str(input_dir / "rulebook.json"), str(input_dir / "prompt.txt")]
        access = {"pass_id": pid, "allowed_read_paths": allowed, "allowed_write_path": str(output_dir), "a1_output_visible": pid == "A1", "other_pass_output_visible": False, "reference_answer_state": args.reference_answer_state, "human_review_mode_after_pass_freeze": args.review_mode}
        (root / "passes" / pid / "access_manifest.json").write_text(json.dumps(access, indent=2) + "\n", encoding="utf-8")
        requests_path = input_dir / "model_requests.jsonl"
        subprocess.run([
            sys.executable, str(HERE / "build_model_screening_requests.py"),
            "--corpus", str(input_dir / "corpus"), "--rulebook", str(input_dir / "rulebook.json"),
            "--prompt", str(input_dir / "prompt.txt"), "--pass-id", pid, "--run-id", args.run_id,
            "--reference-answer-state", args.reference_answer_state, "--out", str(requests_path)
        ], check=True)
        requests_path.chmod(0o444)
        allowed.append(str(requests_path))
        access["allowed_read_paths"] = allowed
        (root / "passes" / pid / "access_manifest.json").write_text(json.dumps(access, indent=2) + "\n", encoding="utf-8")
        passes[pid] = {
            "input_hashes": input_hashes, "access_manifest": str(root / "passes" / pid / "access_manifest.json"),
            "model_requests": {"path": str(requests_path), "sha256": digest(requests_path)},
            "decisions": None, "provenance": None, "inference_events": None, "raw_responses": None
        }
    manifest = {"schema_version": 3, "run_id": args.run_id, "topic_id": args.topic_id, "status": "prepared", "created_at_utc": now(), "updated_at_utc": now(), "review_mode": args.review_mode, "reference_answer_state": args.reference_answer_state, "judgment_backend": "llm", "records_per_inference": 1, "inputs": {k: {"source_path": str(v), "sha256": common_hashes[k]} for k, v in sources.items()}, "passes": passes, "checkpoints": []}
    checkpoint(manifest, "prepared")
    save(root / "run_manifest.json", manifest)
    subprocess.run([sys.executable, str(HERE / "audit_stage3_isolation.py"), "--run-dir", str(root)], check=True)
    print(root); return 0


def cmd_register_pass(args):
    root, path, manifest = load(args.project_dir, args.run_id)
    if manifest["status"] == "frozen": raise SystemExit("Run is frozen")
    pid = args.pass_id
    destination = root / "passes" / pid / "output" / "decisions.jsonl"
    if destination.exists(): raise SystemExit(f"Refusing to overwrite pass output: {destination}")
    shutil.copy2(Path(args.decisions), destination); destination.chmod(0o444)
    provenance = json.loads(Path(args.provenance).read_text(encoding="utf-8"))
    required = {"reviewer_id", "provider", "model_name", "model_version", "runtime_id", "prompt_version", "started_at_utc", "completed_at_utc", "judgment_backend", "decision_origin", "records_per_inference", "request_count", "response_count", "parameters"}
    missing = sorted(required - set(provenance))
    if missing: raise SystemExit("Missing provenance: " + ", ".join(missing))
    if provenance.get("judgment_backend") != "llm" or provenance.get("decision_origin") != "model_output":
        raise SystemExit("Stage 3 model pass must contain actual LLM judgments")
    if provenance.get("records_per_inference") != 1:
        raise SystemExit("Stage 3 benchmark contract requires one record per inference")
    prov_path = root / "passes" / pid / "output" / "provenance.json"
    prov_path.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8"); prov_path.chmod(0o444)
    event_path = root / "passes" / pid / "output" / "inference_events.jsonl"
    response_path = root / "passes" / pid / "output" / "raw_model_responses.jsonl"
    shutil.copy2(Path(args.inference_events), event_path); event_path.chmod(0o444)
    shutil.copy2(Path(args.raw_responses), response_path); response_path.chmod(0o444)
    audit_dir = root / "passes" / pid / "audit" / "model_provenance"
    audit = subprocess.run([
        sys.executable, str(HERE / "audit_model_screening_provenance.py"), "--pass-id", pid,
        "--corpus", str(root / "passes" / pid / "input" / "corpus"),
        "--requests", manifest["passes"][pid]["model_requests"]["path"],
        "--decisions", str(destination), "--events", str(event_path),
        "--raw-responses", str(response_path), "--out-dir", str(audit_dir)
    ])
    if audit.returncode:
        destination.chmod(0o644); prov_path.chmod(0o644); event_path.chmod(0o644); response_path.chmod(0o644)
        destination.unlink(); prov_path.unlink(); event_path.unlink(); response_path.unlink()
        raise SystemExit(f"{pid} model provenance audit failed")
    manifest["passes"][pid]["decisions"] = {"path": str(destination), "sha256": digest(destination)}
    manifest["passes"][pid]["provenance"] = {"path": str(prov_path), "sha256": digest(prov_path)}
    manifest["passes"][pid]["inference_events"] = {"path": str(event_path), "sha256": digest(event_path)}
    manifest["passes"][pid]["raw_responses"] = {"path": str(response_path), "sha256": digest(response_path)}
    manifest["passes"][pid]["model_provenance_audit"] = {"path": str(audit_dir / "model_provenance_summary.json"), "sha256": digest(audit_dir / "model_provenance_summary.json")}
    registered = [p for p in ("A1", "A2") if manifest["passes"][p]["decisions"]]
    manifest["status"] = "passes_frozen" if len(registered) == 2 else "passes_partial"
    checkpoint(manifest, f"{pid}_registered", sha256=digest(destination)); save(path, manifest)
    return 0


def cmd_audit(args):
    root, path, manifest = load(args.project_dir, args.run_id)
    if manifest["status"] not in {"passes_frozen", "pass_audit_passed"}: raise SystemExit("Both passes must be registered first")
    verify_registered_artifacts(manifest)
    isolation = subprocess.run([sys.executable, str(HERE / "audit_stage3_isolation.py"), "--run-dir", str(root)])
    if isolation.returncode: return isolation.returncode
    for pid in ("A1", "A2"):
        audit = subprocess.run([
            sys.executable, str(HERE / "audit_model_screening_provenance.py"), "--pass-id", pid,
            "--corpus", str(root / "passes" / pid / "input" / "corpus"),
            "--requests", manifest["passes"][pid]["model_requests"]["path"],
            "--decisions", manifest["passes"][pid]["decisions"]["path"],
            "--events", manifest["passes"][pid]["inference_events"]["path"],
            "--raw-responses", manifest["passes"][pid]["raw_responses"]["path"],
            "--out-dir", str(root / "passes" / pid / "audit" / "model_provenance")
        ])
        if audit.returncode: return audit.returncode
    out = root / "audit" / "screening_transparency"
    command = [sys.executable, str(HERE / "audit_screening_transparency.py"), "--pass-a1", manifest["passes"]["A1"]["decisions"]["path"], "--pass-a2", manifest["passes"]["A2"]["decisions"]["path"], "--rulebook", str(root / "passes" / "A1" / "input" / "rulebook.json"), "--corpus", str(root / "passes" / "A1" / "input" / "corpus"), "--review-mode", manifest["review_mode"], "--out-dir", str(out)]
    result = subprocess.run(command)
    if result.returncode: return result.returncode
    summary = out / "screening_transparency_summary.json"
    manifest["pass_audit"] = {"path": str(summary), "sha256": digest(summary)}; manifest["status"] = "pass_audit_passed"
    checkpoint(manifest, "pass_audit_passed"); save(path, manifest); return 0


def register_bundle(args, kind, status, allowed_status):
    root, path, manifest = load(args.project_dir, args.run_id)
    if manifest["status"] != allowed_status: raise SystemExit(f"{kind} requires status {allowed_status}; found {manifest['status']}")
    summary_src = Path(args.summary); summary = json.loads(summary_src.read_text(encoding="utf-8"))
    allowed_key = "stage3_freeze_allowed" if kind == "human_review" else "freeze_allowed"
    if summary.get(allowed_key) is not True: raise SystemExit(f"{kind} summary does not allow freeze")
    if kind == "human_review" and summary.get("review_mode") != manifest.get("review_mode"):
        raise SystemExit("Human-review mode does not match the prepared Stage 3 run")
    bundle_dir = root / kind; bundle_dir.mkdir(exist_ok=True)
    artifacts = {}
    for source in [summary_src] + [Path(x) for x in args.artifact]:
        destination = bundle_dir / source.name
        if destination.exists(): raise SystemExit(f"Refusing to overwrite: {destination}")
        shutil.copy2(source, destination); destination.chmod(0o444)
        artifacts[destination.name] = {"path": str(destination), "sha256": digest(destination)}
    manifest[kind] = {"artifacts": artifacts}; manifest["status"] = status
    checkpoint(manifest, f"{kind}_registered"); save(path, manifest); return 0


def cmd_human(args): return register_bundle(args, "human_review", "human_review_registered", "pass_audit_passed")
def cmd_reconciliation(args): return register_bundle(args, "reconciliation", "reconciliation_registered", "human_review_registered")


def cmd_close(args):
    root, path, manifest = load(args.project_dir, args.run_id)
    if manifest["status"] != "reconciliation_registered": raise SystemExit("Pass audit, human review, and reconciliation must be registered")
    verify_registered_artifacts(manifest)
    subprocess.run([sys.executable, str(HERE / "audit_stage3_isolation.py"), "--run-dir", str(root)], check=True)
    artifacts = {}
    for item in root.rglob("*"):
        if item.is_file() and item.name not in {"run_manifest.json", "stage3_freeze_manifest.json"}:
            artifacts[str(item.relative_to(root))] = digest(item)
    freeze = {"schema_version": 1, "run_id": manifest["run_id"], "topic_id": manifest["topic_id"], "frozen_at_utc": now(), "artifacts": artifacts, "pi_confirmation": args.pi_confirmation}
    freeze_path = root / "stage3_freeze_manifest.json"
    if freeze_path.exists(): raise SystemExit("Run already has a freeze manifest")
    freeze_path.write_text(json.dumps(freeze, indent=2) + "\n", encoding="utf-8")
    manifest["status"] = "frozen"; manifest["freeze_manifest"] = {"path": str(freeze_path), "sha256": digest(freeze_path)}
    checkpoint(manifest, "frozen"); save(path, manifest)
    print(json.dumps(freeze, indent=2)); return 0


def cmd_status(args):
    _, _, manifest = load(args.project_dir, args.run_id); print(json.dumps(manifest, indent=2)); return 0


def cmd_verify(args):
    root, _, manifest = load(args.project_dir, args.run_id)
    freeze_path = Path(manifest.get("freeze_manifest", {}).get("path", ""))
    if not freeze_path.exists(): raise SystemExit("No freeze manifest")
    freeze = json.loads(freeze_path.read_text(encoding="utf-8")); failed = []
    for relative, expected in freeze["artifacts"].items():
        item = root / relative
        if not item.exists() or digest(item) != expected: failed.append(relative)
    print(json.dumps({"verified": not failed, "failed_artifacts": failed}, indent=2)); return 0 if not failed else 2


def main():
    p = argparse.ArgumentParser(); sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("prepare"); s.add_argument("project_dir"); s.add_argument("--run-id", required=True); s.add_argument("--topic-id", required=True); s.add_argument("--corpus", required=True); s.add_argument("--rulebook", required=True); s.add_argument("--a1-prompt", required=True); s.add_argument("--a2-prompt", required=True); s.add_argument("--reference-answer-state", choices=["sealed", "not_available"], required=True); s.add_argument("--review-mode", choices=["operational_unblinded", "benchmark_blinded"], default="operational_unblinded"); s.set_defaults(func=cmd_prepare)
    s = sub.add_parser("register-pass"); s.add_argument("project_dir"); s.add_argument("--run-id", required=True); s.add_argument("--pass-id", choices=["A1", "A2"], required=True); s.add_argument("--decisions", required=True); s.add_argument("--provenance", required=True); s.add_argument("--inference-events", required=True); s.add_argument("--raw-responses", required=True); s.set_defaults(func=cmd_register_pass)
    s = sub.add_parser("audit-passes"); s.add_argument("project_dir"); s.add_argument("--run-id", required=True); s.set_defaults(func=cmd_audit)
    for name, func in (("register-human-review", cmd_human), ("register-reconciliation", cmd_reconciliation)):
        s = sub.add_parser(name); s.add_argument("project_dir"); s.add_argument("--run-id", required=True); s.add_argument("--summary", required=True); s.add_argument("--artifact", action="append", default=[]); s.set_defaults(func=func)
    s = sub.add_parser("close"); s.add_argument("project_dir"); s.add_argument("--run-id", required=True); s.add_argument("--pi-confirmation", required=True); s.set_defaults(func=cmd_close)
    for name, func in (("status", cmd_status), ("verify", cmd_verify)):
        s = sub.add_parser(name); s.add_argument("project_dir"); s.add_argument("--run-id", required=True); s.set_defaults(func=func)
    args = p.parse_args(); return args.func(args)


if __name__ == "__main__": raise SystemExit(main())
