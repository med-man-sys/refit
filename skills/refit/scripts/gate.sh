#!/usr/bin/env bash
# gate.sh - run the gate commands of a refit project and write one "name exitcode" line per command.
#
# Usage: gate.sh GATE_FILE OUTDIR [WORKDIR]
#   GATE_FILE  lines "name<TAB>command" (blank lines and lines starting with # are skipped)
#   OUTDIR     gets <name>.txt (the command's output) and gate.txt ("name exitcode" lines, then DONE)
#   WORKDIR    where the commands run (default: the folder GATE_FILE is in)
# Each command runs with bash -c and sees $OUTDIR (OUTDIR, absolute), e.g. to write screenshots: --out "$OUTDIR/shots"
# Exit code: 0 when every command exited 0, otherwise 1. Run it in the background; it can take a while.
set -u
GATE="${1:?usage: gate.sh GATE_FILE OUTDIR [WORKDIR]}"
OUT="${2:?usage: gate.sh GATE_FILE OUTDIR [WORKDIR]}"
WORK="${3:-$(dirname "$GATE")}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"                         # absolute, so commands can use it from WORKDIR
: > "$OUT/gate.txt"
fail=0
while IFS=$'\t' read -r name cmd || [ -n "${name:-}" ]; do
  case "${name:-}" in ''|\#*) continue ;; esac
  if [ -z "${cmd:-}" ]; then echo "gate.sh: line '$name' has no command (name<TAB>command)" >&2; exit 2; fi
  ( cd "$WORK" && OUTDIR="$OUT" bash -c "$cmd" ) > "$OUT/$name.txt" 2>&1
  rc=$?
  echo "$name $rc" >> "$OUT/gate.txt"
  [ "$rc" -eq 0 ] || fail=1
done < "$GATE"
echo DONE >> "$OUT/gate.txt"
cat "$OUT/gate.txt"
exit "$fail"
