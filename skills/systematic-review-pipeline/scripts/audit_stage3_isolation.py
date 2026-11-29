#!/usr/bin/env python3
"""Audit filesystem-level A1/A2 input separation and frozen hashes."""

import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    manifest_path = args.run_dir / "run_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    flags = []
    for pass_id in ("A1", "A2"):
        access_path = args.run_dir / "passes" / pass_id / "access_manifest.json"
        access = json.loads(access_path.read_text(encoding="utf-8"))
        allowed = [str(x) for x in access.get("allowed_read_paths", [])]
        forbidden_tokens = ["/passes/A1/output", "/passes/A2/output"]
        other = "A2" if pass_id == "A1" else "A1"
        if any(f"/passes/{other}/" in item for item in allowed):
            flags.append({"severity": "BLOCK", "code": "CROSS_PASS_PATH_VISIBLE", "detail": pass_id})
        if any(token in item for item in allowed for token in forbidden_tokens):
            flags.append({"severity": "BLOCK", "code": "PASS_OUTPUT_PATH_VISIBLE", "detail": pass_id})
        if access.get("a1_output_visible") is not (pass_id == "A1"):
            flags.append({"severity": "BLOCK", "code": "VISIBILITY_DECLARATION_INVALID", "detail": pass_id})
        filenames = {"corpus": "corpus", "rulebook": "rulebook.json", "prompt": "prompt.txt"}
        for name, expected in manifest["passes"][pass_id]["input_hashes"].items():
            path = args.run_dir / "passes" / pass_id / "input" / filenames[name]
            if not path.exists() or digest(path) != expected:
                flags.append({"severity": "BLOCK", "code": "PASS_INPUT_HASH_MISMATCH", "detail": f"{pass_id}:{name}"})
    for name in ("corpus", "rulebook"):
        if manifest["passes"]["A1"]["input_hashes"].get(name) != manifest["passes"]["A2"]["input_hashes"].get(name):
            flags.append({"severity": "BLOCK", "code": "PASS_INPUTS_NOT_IDENTICAL", "detail": name})
    summary = {"run_id": manifest["run_id"], "blocking_flags": len(flags), "isolation_pass": not flags, "flags": flags}
    out = args.out or (args.run_dir / "audit" / "stage3_isolation_summary.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if not flags else 2


if __name__ == "__main__":
    raise SystemExit(main())
