#!/usr/bin/env python3
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "run_stage3.py"
ISOLATION = ROOT / "scripts" / "audit_stage3_isolation.py"

with tempfile.TemporaryDirectory() as td:
    temp = Path(td); project = temp / "review"
    corpus = temp / "corpus.jsonl"; corpus.write_text('{"record_id":"R1","title":"Test"}\n')
    rulebook = temp / "rulebook.json"; rulebook.write_text(json.dumps({"topic_id":"T1","gate1_version":"1.0","status":"approved","rules":[{"rule_id":"POP-01"}]}))
    a1 = temp / "a1.txt"; a1.write_text("A1")
    a2 = temp / "a2.txt"; a2.write_text("A2")
    subprocess.run(["python3", str(RUNNER), "prepare", str(project), "--run-id", "RUN1", "--topic-id", "T1", "--corpus", str(corpus), "--rulebook", str(rulebook), "--a1-prompt", str(a1), "--a2-prompt", str(a2), "--reference-answer-state", "sealed"], check=True, capture_output=True)
    run_dir = project / "screening" / "stage3_runs" / "RUN1"
    assert subprocess.run(["python3", str(ISOLATION), "--run-dir", str(run_dir)], capture_output=True).returncode == 0
    access_path = run_dir / "passes" / "A2" / "access_manifest.json"
    access = json.loads(access_path.read_text()); access["allowed_read_paths"].append(str(run_dir / "passes" / "A1" / "output" / "decisions.jsonl")); access_path.write_text(json.dumps(access))
    assert subprocess.run(["python3", str(ISOLATION), "--run-dir", str(run_dir)], capture_output=True).returncode == 2

print("Stage 3 orchestrator/isolation tests: PASS")
