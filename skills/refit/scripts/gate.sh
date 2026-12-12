#!/usr/bin/env bash
# Usage: gate.sh GATE_FILE OUTDIR [WORKDIR] [--check-only]
# --check-only permits uncommitted work but never authorizes an install.
set -euo pipefail
exec python3 "$(cd -- "$(dirname -- "$0")" && pwd)/gate.py" "$@"
