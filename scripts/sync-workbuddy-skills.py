#!/usr/bin/env python3
"""Sync the WorkBuddy production adapter from the canonical workflow source.

`skills/full-company-analysis-workbuddy.md` is the only source. This script
byte-copies it to `workbuddy-skills/full-company-analysis-workbuddy/SKILL.md`,
the form WorkBuddy discovers as a skill. There is no transformation: the
adapter must stay an exact copy so the two never drift.

Usage:
    python3 scripts/sync-workbuddy-skills.py           # write the adapter
    python3 scripts/sync-workbuddy-skills.py --check   # exit 1 on drift

Codex and Claude Code entry points were removed in v3.11.0 (ADR-0004); this
script is the only generated-artifact sync left in the repository.
"""

from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills" / "full-company-analysis-workbuddy.md"
TARGET_DIR = ROOT / "workbuddy-skills" / "full-company-analysis-workbuddy"
TARGET = TARGET_DIR / "SKILL.md"


def adapter_is_current(source: Path = SOURCE, target: Path = TARGET) -> bool:
    """True iff the adapter exists and is byte-identical to the source."""
    return target.is_file() and target.read_bytes() == source.read_bytes()


def main() -> int:
    args = sys.argv[1:]
    if args not in ([], ["--check"]):
        raise SystemExit(f"Unknown argument(s): {', '.join(args)}")

    if not SOURCE.is_file():
        print(f"Missing canonical source: {SOURCE.relative_to(ROOT)}", file=sys.stderr)
        return 2

    if args == ["--check"]:
        if not adapter_is_current():
            print(f"WorkBuddy adapter is out of date: {TARGET.relative_to(ROOT)}")
            print("  rerun: python3 scripts/sync-workbuddy-skills.py")
            return 1
        print(f"Checked WorkBuddy adapter {TARGET.relative_to(ROOT)}")
        return 0

    TARGET_DIR.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(SOURCE.read_bytes())
    print(f"Generated WorkBuddy adapter {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
