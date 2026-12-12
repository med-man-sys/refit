"""Regression tests use disposable repositories; never touch the user's LIVE copy."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/refit/scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("shots", SCRIPTS / "refit_shots.py")
shots = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shots)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="refit-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.dev = self.root / "dev"
        self.dev.mkdir()
        self.git(self.dev, "init", "-q")
        self.git(self.dev, "config", "user.name", "Refit test")
        self.git(self.dev, "config", "user.email", "test@example.invalid")
        (self.dev / "page.txt").write_text("before\n")
        self.git(self.dev, "add", ".")
        self.git(self.dev, "commit", "-qm", "base")
        self.base = self.git(self.dev, "rev-parse", "HEAD")
        self.live = self.root / "live with spaces"
        self.git(self.root, "clone", "-q", str(self.dev), str(self.live))
        (self.dev / "page.txt").write_text("after\n")
        self.git(self.dev, "commit", "-qam", "upgrade")
        self.target = self.git(self.dev, "rev-parse", "HEAD")
        self.gate = self.root / "checks.tsv"
        self.out = self.root / "results"
        self.receipt = self.out / "gate-result.json"

    def git(self, path, *args):
        return subprocess.check_output(["git", "-C", str(path), *args], text=True, stderr=subprocess.PIPE).strip()

    def run_gate(self, text="check\ttrue\n", *args):
        if text is None:
            self.gate.unlink(missing_ok=True)
        else:
            self.gate.write_text(text)
        return subprocess.run(["bash", str(SCRIPTS / "gate.sh"), str(self.gate), str(self.out),
                               str(self.dev), *args], capture_output=True, text=True)

    def install(self, *args):
        return subprocess.run(["bash", str(SCRIPTS / "install.sh"), "--dev", str(self.dev),
                               "--live", str(self.live), "--gate-result", str(self.receipt), *args],
                              capture_output=True, text=True)

    def test_invalid_gates_invalidate_previous_pass(self):
        for body in [None, "", "# only comments\n", "no tab", "x\ttrue\nx\ttrue\n", "../escape\ttrue\n", "gate\ttrue\n"]:
            with self.subTest(body=body):
                self.assertEqual(self.run_gate().returncode, 0)
                self.assertNotEqual(self.run_gate(body).returncode, 0)
                self.assertFalse(self.receipt.exists())
                self.assertNotEqual(self.install().returncode, 0)
                self.assertEqual(self.git(self.live, "rev-parse", "HEAD"), self.base)

    def test_failed_pipeline_and_failure_receipt(self):
        r = self.run_gate("broken\tfalse | true\nnext\ttrue\n")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("next 0", r.stdout)
        self.assertFalse(json.loads(self.receipt.read_text())["installable"])
        self.assertNotEqual(self.install().returncode, 0)

    def test_gate_file_cannot_be_overwritten_by_output(self):
        self.out.mkdir()
        self.gate = self.out / "gate.txt"
        body = "check\ttrue\n"
        self.assertNotEqual(self.run_gate(body).returncode, 0)
        self.assertEqual(self.gate.read_text(), body)

    def test_failed_command_before_success_is_not_masked(self):
        self.assertEqual(self.run_gate("broken\tfalse; true\n").returncode, 1)
        self.assertNotEqual(self.install().returncode, 0)

    def test_check_only_cannot_install(self):
        (self.dev / "page.txt").write_text("dirty")
        self.assertNotEqual(self.run_gate().returncode, 0)
        self.assertEqual(self.run_gate("check\ttrue\n", "--check-only").returncode, 0)
        self.assertNotEqual(self.install().returncode, 0)

    def test_untracked_sources_cannot_receive_receipt(self):
        (self.dev / "new.js").write_text("uncommitted")
        self.assertNotEqual(self.run_gate().returncode, 0)
        self.assertFalse(self.receipt.exists())

    def test_gate_mutating_worktree_cannot_authorize_install(self):
        self.assertNotEqual(self.run_gate("mutate\techo changed > page.txt\n").returncode, 0)
        self.assertFalse(self.receipt.exists())

    def test_gate_changing_commit_cannot_authorize_install(self):
        command = "git -c user.name=Test -c user.email=test@example.invalid commit --allow-empty -qm during-gate"
        self.assertNotEqual(self.run_gate("mutate\t" + command + "\n").returncode, 0)
        self.assertFalse(self.receipt.exists())

    def test_exact_commit_install_and_dry_run(self):
        self.assertEqual(self.run_gate().returncode, 0)
        self.assertEqual(self.install("--dry-run").returncode, 0)
        self.assertEqual(self.git(self.live, "rev-parse", "HEAD"), self.base)
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.git(self.live, "rev-parse", "HEAD"), self.target)

    def test_receipt_pins_commit_when_branch_moves(self):
        self.assertEqual(self.run_gate().returncode, 0)
        self.git(self.dev, "commit", "--allow-empty", "-qm", "untested")
        newer = self.git(self.dev, "rev-parse", "HEAD")
        self.assertNotEqual(self.install("--commit", newer).returncode, 0)
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(self.git(self.live, "rev-parse", "HEAD"), self.target)

    def test_failed_hook_prints_executable_recovery(self):
        self.assertEqual(self.run_gate().returncode, 0)
        r = self.install("--after", "false | true")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("LIVE was updated", r.stderr)
        self.assertEqual(self.git(self.live, "rev-parse", "HEAD"), self.target)
        recovery = next(x.split("go back with:  ", 1)[1] for x in r.stdout.splitlines() if x.startswith("go back with:"))
        subprocess.run(["bash", "-c", recovery], check=True, capture_output=True)
        self.assertEqual(self.git(self.live, "rev-parse", "HEAD"), self.base)

    def test_dirty_live_and_non_fast_forward_refused(self):
        self.assertEqual(self.run_gate().returncode, 0)
        (self.live / "note").write_text("owner work")
        self.assertNotEqual(self.install().returncode, 0)
        self.git(self.live, "add", ".")
        self.git(self.live, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "diverged")
        self.assertNotEqual(self.install().returncode, 0)

    def test_malformed_receipts_refused(self):
        self.out.mkdir()
        for data in [[], {}, {"version": 1, "passed": True, "installable": True, "commit": self.target, "checks": []}]:
            self.receipt.write_text(json.dumps(data))
            self.assertNotEqual(self.install().returncode, 0)


class ScreenshotTests(unittest.TestCase):
    def test_bad_configuration_invalidates_old_success(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = root / "config.json"
            for value in [None, "not JSON", "[]"]:
                if value is not None:
                    config.write_text(value)
                for suffix in ["-summary.json", "-report.html", "-390x844.json", "-390x844.png"]:
                    (root / ("page" + suffix)).write_text("stale success")
                argv = ["shots", "file:///unused", "--sizes", "390x844", "--out", folder,
                        "--config", str(config), "--lock", str(root / "lock")]
                with patch.object(sys, "argv", argv):
                    self.assertEqual(shots.main(), 2)
                self.assertFalse((root / "page-report.html").exists())
                self.assertFalse((root / "page-summary.json").exists())

    def test_actual_viewport_must_match(self):
        shots.verify_viewport([390, 844], 390, 844)
        with self.assertRaisesRegex(RuntimeError, "got 500x844"):
            shots.verify_viewport([500, 844], 390, 844)

    def test_failed_retry_clears_old_success_and_reports_untested(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ["page-summary.json", "page-report.html", "page-report.html.tmp", "page-390x844.json", "page-390x844.png"]:
                (root / name).write_text("stale evidence")
            def clamped(a, sizes, cfg, source, save):
                save(390, 844, {"size": [500, 844], "hard": [], "problems": {}})
            argv = ["shots", "file:///unused", "--driver", "selenium", "--sizes", "390x844", "--out", folder,
                    "--lock", str(root / "lock")]
            with patch.object(sys, "argv", argv), patch.object(shots, "run_selenium", clamped):
                self.assertEqual(shots.main(), 2)
            self.assertFalse((root / "page-summary.json").exists())
            self.assertFalse((root / "page-report.html").exists())
            self.assertFalse((root / "page-report.html.tmp").exists())
            self.assertFalse((root / "page-390x844.png").exists())


if __name__ == "__main__":
    unittest.main()
