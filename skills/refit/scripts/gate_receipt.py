#!/usr/bin/env python3
"""Validate a local gate receipt; print its tested commit for install.sh."""
import json
from pathlib import Path
import re
import sys


def read_receipt(path):
    record = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("version") != 1:
        raise ValueError("unsupported gate receipt")
    if record.get("passed") is not True or record.get("installable") is not True:
        raise ValueError("gate did not pass on a clean committed worktree")
    commit = record.get("commit")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        raise ValueError("receipt has no full Git commit ID")
    checks = record.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ValueError("receipt contains no checks")
    names = set()
    for check in checks:
        if not isinstance(check, dict) or type(check.get("exit_code")) is not int or check["exit_code"] != 0:
            raise ValueError("receipt contains a failed or invalid check")
        name = check.get("name")
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name) or name in names:
            raise ValueError("receipt contains an invalid or duplicate check name")
        names.add(name)
    return commit


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: gate_receipt.py GATE_RESULT.json")
        print(read_receipt(sys.argv[1]))
    except (OSError, ValueError) as error:
        print("install: " + str(error), file=sys.stderr)
        sys.exit(2)
