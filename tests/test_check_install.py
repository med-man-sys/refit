"""Exercise copies of the installed skill, without relying on the checkout's siblings."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CheckInstallTests(unittest.TestCase):
    def test_single_skill_fails_clearly_and_pair_can_start(self):
        with tempfile.TemporaryDirectory() as folder:
            skills = Path(folder) / 'skills'
            shutil.copytree(ROOT / 'skills/refit-check', skills / 'refit-check')
            command = [sys.executable, str(skills / 'refit-check/scripts/check.py'), '--help']
            single = subprocess.run(command, capture_output=True, text=True, cwd=folder)
            self.assertEqual(single.returncode, 2)
            self.assertEqual(len(single.stderr.splitlines()), 1)
            self.assertIn('npx skills add med-man-sys/refit', single.stderr)
            self.assertNotIn('Traceback', single.stderr)
            shutil.copytree(ROOT / 'skills/refit', skills / 'refit')
            paired = subprocess.run(command, capture_output=True, text=True, cwd=folder)
            self.assertEqual(paired.returncode, 0, paired.stderr)
            self.assertIn('--driver', paired.stdout)
            (skills / 'refit/references/honesty.md').unlink()
            partial = subprocess.run(command, capture_output=True, text=True, cwd=folder)
            self.assertEqual(partial.returncode, 2)
            self.assertNotIn('Traceback', partial.stderr)
