#!/usr/bin/env python3
"""Verify the release checksum manifest and execute bundled regression tests."""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path


REQUIRED = (
    "RELEASE_NOTES_v1.7.0.zh-TW.md",
    "RELEASE_NOTES_v1.7.1.zh-TW.md",
    "RELEASE_NOTES_v1.8.0.zh-TW.md",
    "skills/systematic-review-pipeline/scripts/audit_source_package.py",
    "skills/systematic-review-pipeline/scripts/audit_stage4_coverage.py",
    "skills/systematic-review-pipeline/scripts/reference_lookup.py",
    "skills/systematic-review-pipeline/references/stage45-source-controls.md",
    "skills/systematic-review-pipeline/references/source-package.schema.json",
    "skills/systematic-review-pipeline/references/stage4-coverage-manifest.schema.json",
    "skills/systematic-review-pipeline/tests/stage45_fixtures.py",
    "skills/systematic-review-pipeline/tests/test_stage45_source_controls.py",
    "skills/systematic-review-pipeline/scripts/advanced_analysis_handoff.py",
    "skills/systematic-review-pipeline/references/advanced-analysis-handoff.md",
    "skills/systematic-review-pipeline/tests/test_advanced_analysis_handoff.py",
    "skills/systematic-review-pipeline/scripts/stage56_workflow.py",
    "skills/systematic-review-pipeline/tests/test_stage56_workflow.py",
    "skills/systematic-review-pipeline/references/stage56-workflow-contract.md",
    "skills/systematic-review-pipeline/references/stage56-contract.schema.json",
    "RELEASE_NOTES_v1.6.1.zh-TW.md",
    "skills/systematic-review-pipeline/scripts/run_pairwise.py",
    "skills/systematic-review-pipeline/scripts/pairwise_backend.R",
    "skills/systematic-review-pipeline/scripts/validate_pairwise.py",
    "skills/systematic-review-pipeline/scripts/audit_extraction_provenance.py",
    "skills/systematic-review-pipeline/references/extraction-self-verification.md",
    "skills/systematic-review-pipeline/references/pairwise-analysis-contract.md",
    "skills/systematic-review-pipeline/references/pairwise-input.schema.json",
    "skills/systematic-review-pipeline/references/pairwise-plan.schema.json",
    "skills/systematic-review-pipeline/references/extraction-provenance.schema.json",
    "RELEASE_NOTES_v1.6.0.zh-TW.md",
    "UPSTREAM_V151_PROTECTION.json",
    "skills/systematic-review-pipeline/references/reporting-and-analysis-contract.md",
    "skills/systematic-review-pipeline/references/reporting-profile.schema.json",
    "skills/systematic-review-pipeline/references/statistic-annotation.schema.json",
    "skills/systematic-review-pipeline/scripts/reporting_toolkit.py",
    "skills/systematic-review-pipeline/tests/test_reporting_toolkit.py",
    "plugin.json",
    ".codex-plugin/plugin.json",
    "README.zh-TW.md",
    "README.en.md",
    "skills/systematic-review-question-refiner/SKILL.md",
    "skills/systematic-review-pipeline/SKILL.md",
    "skills/systematic-review-pipeline/references/human-ai-responsibility-matrix.md",
    "skills/systematic-review-pipeline/references/citation-search-plan.schema.json",
    "skills/systematic-review-pipeline/references/citation-search-run.schema.json",
    "skills/systematic-review-pipeline/references/prior-review-crosswalk.schema.json",
    "skills/systematic-review-pipeline/references/stage2-handoff.schema.json",
    "skills/systematic-review-pipeline/references/search-block-selection.schema.json",
    "skills/systematic-review-pipeline/references/term-candidate-ledger.schema.json",
    "skills/systematic-review-pipeline/references/search-peer-review.schema.json",
    "skills/systematic-review-pipeline/references/sentinel-validation.schema.json",
    "skills/systematic-review-pipeline/references/dedup-cluster-decision.schema.json",
    "skills/systematic-review-pipeline/references/screening-decision-v1.4.schema.json",
    "skills/systematic-review-pipeline/references/model-screening-contract.md",
    "skills/systematic-review-pipeline/references/model-inference-event.schema.json",
    "skills/systematic-review-pipeline/templates/screening-decision-v1.4.template.jsonl",
    "skills/systematic-review-pipeline/templates/model-inference-event.template.jsonl",
    "skills/systematic-review-pipeline/references/article-type-routing-contract.md",
    "skills/systematic-review-pipeline/references/migration-v1.3-to-v1.4.md",
    "skills/systematic-review-pipeline/references/migration-v1.4-to-v1.5.md",
    "skills/systematic-review-pipeline/references/migration-v1.1-to-v1.2.md",
    "skills/systematic-review-pipeline/scripts/audit_citation_search.py",
    "skills/systematic-review-pipeline/scripts/audit_search_design.py",
    "skills/systematic-review-pipeline/scripts/build_dedup_clusters.py",
    "skills/systematic-review-pipeline/scripts/migrate_screening_v1_1_to_v1_2.py",
    "skills/systematic-review-pipeline/scripts/run_stage3.py",
    "skills/systematic-review-pipeline/scripts/build_model_screening_requests.py",
    "skills/systematic-review-pipeline/scripts/audit_model_screening_provenance.py",
    "skills/systematic-review-pipeline/scripts/sample_consensus_citation_context.py",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_checksums(root: Path) -> list[str]:
    errors: list[str] = []
    manifest = root / "SHA256SUMS"
    if not manifest.is_file():
        return ["missing SHA256SUMS"]
    listed = set()
    for line_number, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            expected, relative = line.split("  ", 1)
        except ValueError:
            errors.append(f"invalid checksum line {line_number}")
            continue
        path = root / relative
        if relative in listed:
            errors.append(f"duplicate checksum entry: {relative}")
        listed.add(relative)
        if not path.is_file():
            errors.append(f"missing: {relative}")
        elif sha256(path) != expected:
            errors.append(f"checksum mismatch: {relative}")
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*")
              if p.is_file() and p.name != "SHA256SUMS" and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    for item in sorted(actual - listed):
        errors.append(f"unlisted file: {item}")
    return errors


def verify_upstream_protection(root: Path) -> list[str]:
    import json
    manifest = root / "UPSTREAM_V151_PROTECTION.json"
    if not manifest.exists():
        return ["missing upstream protection manifest"]
    contract = json.loads(manifest.read_text(encoding="utf-8"))
    errors = []
    for relative, expected in contract["unchanged_files"].items():
        p = root / relative
        if not p.is_file() or sha256(p) != expected:
            errors.append(f"upstream protected file changed: {relative}")
    skill = (root / "skills/systematic-review-pipeline/SKILL.md").read_bytes()
    boundary = "before_stage4" if "before_stage4" in contract["pipeline_sections"] else "before_stage5"
    marker = b"## Stage 4" if boundary=="before_stage4" else b"## Stage 5"
    before5 = skill.split(marker, 1)[0]
    after6 = skill.split(b"## Pause, resume, and change control", 1)[1]
    for label, content in [(boundary, before5), ("after_stage6", after6)]:
        if hashlib.sha256(content).hexdigest() != contract["pipeline_sections"][label]:
            errors.append(f"protected pipeline section changed: {label}")
    return errors


def run_tests(root: Path) -> list[str]:
    errors: list[str] = []
    test_files = sorted((root / "skills").glob("*/tests/test_*.py"))
    if not test_files:
        return ["no regression tests found"]
    for test in test_files:
        result = subprocess.run(
            [sys.executable, str(test)],
            cwd=str(test.parents[1]),
            text=True,
            capture_output=True,
        )
        if result.returncode:
            errors.append(f"test failed: {test.relative_to(root)}\n{result.stdout}{result.stderr}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--require-pairwise-runtime",action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]

    errors = [f"missing required file: {item}" for item in REQUIRED if not (root / item).is_file()]
    errors.extend(verify_checksums(root))
    errors.extend(verify_upstream_protection(root))
    if args.require_pairwise_runtime:
        import shutil
        rscript=shutil.which("Rscript")
        if not rscript: errors.append("Rscript required for executable pairwise MA")
        else:
            probe=subprocess.run([rscript,"-e",'quit(status=if(requireNamespace("metafor",quietly=TRUE)) 0 else 1)'],capture_output=True)
            if probe.returncode: errors.append("R package metafor required for pairwise MA")
    if not args.skip_tests:
        errors.extend(run_tests(root))

    if errors:
        print("BUNDLE VERIFICATION FAILED", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("BUNDLE VERIFICATION PASSED")
    print("- required files: present")
    print("- SHA-256 manifest: verified")
    print(f"- regression tests: {'skipped' if args.skip_tests else 'passed'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
