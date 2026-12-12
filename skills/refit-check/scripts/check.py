#!/usr/bin/env python3
"""Use the shared Refit harness so both skills receive the same fixes."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "refit/scripts"))
from refit_shots import main

if __name__ == "__main__":
    sys.exit(main(default_sizes="1366x768,960x960,390x844", prog="refit-check"))
