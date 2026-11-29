#!/usr/bin/env python3
"""Safely install the two bundled SRMA skills into a Codex skills directory."""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path


SKILL_NAMES = (
    "systematic-review-question-refiner",
    "systematic-review-pipeline",
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--target",
        type=Path,
        default=Path.home() / ".codex" / "skills",
        help="destination skills directory (default: ~/.codex/skills)",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="replace existing skills after making timestamped backups",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    source_root = root / "skills"
    missing = [name for name in SKILL_NAMES if not (source_root / name / "SKILL.md").is_file()]
    if missing:
        print(f"ERROR: bundle is missing required skills: {', '.join(missing)}", file=sys.stderr)
        return 2

    conflicts = [name for name in SKILL_NAMES if (args.target / name).exists()]
    if conflicts and not args.replace:
        print("ERROR: existing skills would be overwritten:", file=sys.stderr)
        for name in conflicts:
            print(f"  {args.target / name}", file=sys.stderr)
        print("Run with --dry-run to preview or --replace for an intentional backed-up update.", file=sys.stderr)
        return 3

    print(f"Source: {source_root}")
    print(f"Target: {args.target}")
    for name in SKILL_NAMES:
        action = "replace with backup" if (args.target / name).exists() else "install"
        print(f"  {action}: {name}")
    if args.dry_run:
        print("DRY RUN: no files written.")
        return 0

    args.target.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for name in SKILL_NAMES:
        source = source_root / name
        destination = args.target / name
        if destination.exists():
            backup = args.target / f"{name}.backup-{timestamp}"
            if backup.exists():
                print(f"ERROR: backup path already exists: {backup}", file=sys.stderr)
                return 4
            destination.rename(backup)
            print(f"Backed up: {destination} -> {backup}")
        shutil.copytree(source, destination)
        print(f"Installed: {destination}")

    print("Installation complete. Restart Codex and test in a new task.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
