#!/usr/bin/env python3
"""Run named checks and record the exact clean Git commit that passed."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def git(work, *args):
    return subprocess.check_output(["git", "-C", str(work), *args], text=True).strip()


def snapshot(work):
    commit = git(work, "rev-parse", "HEAD")
    if git(work, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("worktree is dirty; commit source and tests first, or use --check-only. "
                         "Keep gate outputs outside the repo or in a Git-ignored directory.")
    return commit


def parse_gate(text):
    checks, names = [], set()
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, sep, command = line.partition("\t")
        if not sep or not command.strip():
            raise ValueError("each check needs name<TAB>command")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name) or name in {"gate", "gate-result"}:
            raise ValueError("invalid or reserved check name: " + name)
        if name in names:
            raise ValueError("duplicate check name: " + name)
        names.add(name)
        checks.append((name, command))
    if not checks:
        raise ValueError("gate contains no checks")
    return checks


def run(a, out):
    gate = Path(a.gate).resolve()
    work = Path(a.work).resolve() if a.work else gate.parent
    if gate.parent == out:
        raise ValueError("put the gate command file outside OUTDIR")
    raw = gate.read_bytes()
    checks = parse_gate(raw.decode("utf-8"))
    if not work.is_dir():
        raise ValueError("WORKDIR does not exist")
    commit = None if a.check_only else snapshot(work)
    results = []
    with (out / "gate.txt").open("w") as summary:
        for name, command in checks:
            with (out / (name + ".txt")).open("w") as log:
                result = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", command], cwd=work,
                                        env=dict(os.environ, OUTDIR=str(out)), stdout=log, stderr=subprocess.STDOUT)
            results.append({"name": name, "exit_code": result.returncode})
            line = f"{name} {result.returncode}"
            print(line, flush=True)
            summary.write(line + "\n")
        summary.write("DONE\n")
    passed = all(x["exit_code"] == 0 for x in results)
    if not a.check_only and snapshot(work) != commit:
        raise ValueError("HEAD changed during the gate; run it again on the intended commit")
    if gate.read_bytes() != raw:
        raise ValueError("gate command file changed during the run")
    record = {"version": 1, "commit": commit, "passed": passed,
              "installable": passed and not a.check_only,
              "gate_sha256": hashlib.sha256(raw).hexdigest(), "checks": results}
    temporary = out / "gate-result.json.tmp"
    temporary.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    temporary.replace(out / "gate-result.json")
    print("DONE" + (" (check-only; cannot authorize an install)" if a.check_only else ""))
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gate")
    parser.add_argument("out")
    parser.add_argument("work", nargs="?")
    parser.add_argument("--check-only", action="store_true")
    a = parser.parse_args()
    out = Path(a.out).resolve()
    if Path(a.gate).resolve().parent == out:
        parser.error("put the gate command file outside OUTDIR")
    out.mkdir(parents=True, exist_ok=True)
    with (out / ".gate.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        (out / "gate-result.json").unlink(missing_ok=True)
        (out / "gate-result.json.tmp").unlink(missing_ok=True)
        (out / "gate.txt").unlink(missing_ok=True)
        try:
            return run(a, out)
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            print("gate: " + str(error), file=sys.stderr)
            return 2


if __name__ == "__main__":
    sys.exit(main())
