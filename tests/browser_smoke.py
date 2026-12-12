#!/usr/bin/env python3
"""Exercise the public CLI against good/bad fixtures using a real browser."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="refit-browser-test-") as folder:
    out = Path(folder)
    for name, page, expected in [("before", ROOT / "demo/before.html", 1),
                                 ("after", ROOT / "demo/after/index.html", 0)]:
        args = [sys.executable, str(ROOT / "refit-check"), page.as_uri(), "--driver", "playwright",
                "--offline", "--strict", "--out", str(out), "--name", name]
        result = subprocess.run(args, capture_output=True, text=True)
        print(result.stdout, end="")
        if result.returncode != expected:
            raise SystemExit(f"{name}: expected exit {expected}, got {result.returncode}: {result.stderr}")
        summary = json.loads((out / (name + "-summary.json")).read_text())
        assert len(summary) == 3
        for size in [(1366, 768), (960, 960), (390, 844)]:
            stem = out / f"{name}-{size[0]}x{size[1]}"
            assert json.loads(stem.with_suffix(".json").read_text())["size"] == list(size)
            assert struct.unpack(">II", stem.with_suffix(".png").read_bytes()[16:24]) == size
    print("PASS: before fails; after passes; all six actual viewports and PNG sizes match")
