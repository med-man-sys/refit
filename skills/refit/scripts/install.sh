#!/usr/bin/env bash
# install.sh - move the LIVE copy forward to a commit of the DEV clone, and print the way back.
#
# Usage: install.sh --dev DEV --live LIVE --gate-result FILE [--branch BRANCH] [--commit SHA] [--dry-run] [--after "command"]
#   DEV and LIVE are git working trees. LIVE must be clean, and DEV's commit must be a descendant of LIVE's HEAD
#   (a fast-forward), so nothing in LIVE is ever overwritten silently.
#   --branch  the DEV branch to install (default: DEV's current branch); --commit installs one exact commit of it
#   --dry-run shows what would change and stops
#   --after   a command run in LIVE after the install (for example a reload of a user service the owner named).
#             Never put a production service here.
# Nothing is pushed anywhere. Recovery is printed before any after hook.
set -euo pipefail
DEV="" LIVE="" BRANCH="" COMMIT="" DRY=0 AFTER="" RECEIPT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --dev) DEV="$2"; shift 2 ;;
    --live) LIVE="$2"; shift 2 ;;
    --branch) BRANCH="$2"; shift 2 ;;
    --commit) COMMIT="$2"; shift 2 ;;
    --gate-result) RECEIPT="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    --after) AFTER="$2"; shift 2 ;;
    *) echo "install.sh: unknown argument $1" >&2; exit 2 ;;
  esac
done
[ -n "$DEV" ] && [ -n "$LIVE" ] && [ -n "$RECEIPT" ] || { echo "usage: install.sh --dev DEV --live LIVE --gate-result FILE [--branch B] [--commit SHA] [--dry-run] [--after CMD]" >&2; exit 2; }
TESTED="$(python3 "$(cd -- "$(dirname -- "$0")" && pwd)/gate_receipt.py" "$RECEIPT")"
DEV="$(cd "$DEV" && pwd)" && LIVE="$(cd "$LIVE" && pwd)" || exit 2      # absolute: git -C LIVE fetch DEV must not read DEV from inside LIVE
git -C "$DEV" rev-parse --git-dir >/dev/null
git -C "$LIVE" rev-parse --git-dir >/dev/null
[ -n "$BRANCH" ] || BRANCH="$(git -C "$DEV" rev-parse --abbrev-ref HEAD)"
if [ -n "$(git -C "$LIVE" status --porcelain --untracked-files=all)" ]; then
  echo "install.sh: LIVE has uncommitted changes; look at them first (git -C \"$LIVE\" status). Nothing done." >&2; exit 3
fi
if [ -n "$(git -C "$DEV" status --porcelain --untracked-files=no)" ]; then
  echo "install.sh: warning: DEV has uncommitted changes; only committed work is installed." >&2
fi
git -C "$LIVE" fetch --quiet "$DEV" "$BRANCH"
TARGET="${COMMIT:-$TESTED}"
TARGET="$(git -C "$LIVE" rev-parse "$TARGET^{commit}")"
[ "$TARGET" = "$TESTED" ] || { echo "install.sh: gate receipt does not match the requested commit; rerun the gate." >&2; exit 4; }
git -C "$LIVE" merge-base --is-ancestor "$TARGET" FETCH_HEAD || { echo "install.sh: tested commit is not on the fetched DEV branch." >&2; exit 4; }
FROM="$(git -C "$LIVE" rev-parse HEAD)"
if [ "$FROM" = "$TARGET" ]; then echo "install.sh: LIVE is already at $(git -C "$LIVE" log -1 --format='%h %s' HEAD). Nothing done."; exit 0; fi
if ! git -C "$LIVE" merge-base --is-ancestor "$FROM" "$TARGET"; then
  echo "install.sh: $TARGET is not a fast-forward of LIVE's $FROM. Refusing; reconcile by hand." >&2; exit 4
fi
echo "from   $(git -C "$LIVE" log -1 --format='%h %s' "$FROM")"
echo "to     $(git -C "$LIVE" log -1 --format='%h %s' "$TARGET")"
echo "commits:"; git -C "$LIVE" log --format='  %h %s' "$FROM..$TARGET"
echo "files:"; git -C "$LIVE" diff --stat "$FROM" "$TARGET" | tail -n 25
if [ "$DRY" -eq 1 ]; then echo "dry run: nothing changed"; exit 0; fi
git -C "$LIVE" merge --ff-only --quiet "$TARGET"
echo "installed: $(git -C "$LIVE" log -1 --format='%h %s' HEAD)"
echo "Rollback discards changes made after this install; inspect git status before using it."
printf 'go back with:  git -C %q reset --hard %q\n' "$LIVE" "$FROM"
if [ -n "$AFTER" ]; then
  echo "after: $AFTER"
  if ( cd "$LIVE" && bash -e -o pipefail -c "$AFTER" ); then :; else
    rc=$?
    echo "install.sh: after command failed ($rc). LIVE was updated to $TARGET; no automatic rollback was attempted. Use the recovery command above after inspecting LIVE." >&2
    exit "$rc"
  fi
fi
