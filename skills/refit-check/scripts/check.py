#!/usr/bin/env python3
"""Use the shared Refit harness so both skills receive the same fixes."""
from pathlib import Path
import sys

shared = Path(__file__).resolve().parents[2] / "refit"
if not all((shared / name).is_file() for name in ("scripts/refit_shots.py", "references/honesty.md")):
    print("refit-check: missing sibling refit skill; install both with: npx skills add med-man-sys/refit", file=sys.stderr)
    sys.exit(2)
sys.path.insert(0, str(shared / "scripts"))
from refit_shots import main

if __name__ == "__main__":
    sys.exit(main(default_sizes="1366x768,960x960,390x844", prog="refit-check"))
