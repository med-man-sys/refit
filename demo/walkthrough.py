#!/usr/bin/env python3
"""Run the public CLI, then build an offline walkthrough from its actual outputs."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1],
                        help='repository or unpacked release to check')
    parser.add_argument('--out', type=Path, required=True, help='new output folder')
    args = parser.parse_args()
    root, out = args.source.resolve(), args.out.resolve()
    # A new directory prevents old evidence being mistaken for this run.
    out.mkdir(parents=True, exist_ok=False)
    evidence = {'version': json.loads((root / '.claude-plugin/plugin.json').read_text())['version'],
                'recorded_utc': datetime.now(timezone.utc).isoformat(), 'checks': {}, 'sha256': {}}
    images = {}
    for name, page, expected in [('before', 'demo/before.html', 1),
                                  ('after', 'demo/after/index.html', 0)]:
        command = [sys.executable, str(root / 'refit-check'), (root / page).as_uri(),
                   '--driver', 'playwright', '--offline', '--strict', '--out', str(out), '--name', name]
        result = subprocess.run(command, capture_output=True, text=True)
        (out / (name + '-output.txt')).write_text(result.stdout + result.stderr)
        if result.returncode != expected:
            raise SystemExit(f'{name}: expected exit {expected}, got {result.returncode}; see output log')
        rows = json.loads((out / (name + '-summary.json')).read_text())
        if [row['size'] for row in rows] != ['1366x768', '960x960', '390x844']:
            raise SystemExit('Unexpected viewport coverage')
        for row in rows:
            stem = out / (name + '-' + row['size'])
            size = [int(n) for n in row['size'].split('x')]
            if json.loads(stem.with_suffix('.json').read_text())['size'] != size:
                raise SystemExit('Measured viewport mismatch')
            if list(struct.unpack('>II', stem.with_suffix('.png').read_bytes()[16:24])) != size:
                raise SystemExit('PNG dimensions mismatch')
        evidence['checks'][name] = {'exit': result.returncode,
            'viewports': [{'size': r['size'], 'hard': r['hard'], 'warnings': r['warnings']} for r in rows]}
        images[name] = base64.b64encode((out / (name + '-960x960.png')).read_bytes()).decode()
    result = subprocess.run(['node', str(root / 'demo/after/tests/test_logic.js')],
                            capture_output=True, text=True, cwd=root)
    (out / 'logic-output.txt').write_text(result.stdout + result.stderr)
    if result.returncode:
        raise SystemExit('Fixture behaviour tests failed; see logic-output.txt')
    evidence['logic_tests_exit'] = result.returncode
    for path in ['demo/before.html', 'demo/after/index.html', 'demo/after/logic.js',
                 'demo/after/tests/test_logic.js', 'refit-check', 'skills/refit-check/scripts/check.py',
                 'skills/refit/scripts/refit_shots.py', 'skills/refit/scripts/refit_lint.js']:
        evidence['sha256'][path] = hashlib.sha256((root / path).read_bytes()).hexdigest()
    report_module = 'skills/refit/scripts/refit_report.py'
    if (root / report_module).exists():
        evidence['sha256'][report_module] = hashlib.sha256((root / report_module).read_bytes()).hexdigest()
    (out / 'evidence.json').write_text(json.dumps(evidence, indent=2) + '\n')
    template = Path(__file__).with_name('walkthrough.html').read_text()
    payload = json.dumps({'evidence': evidence, 'images': images}).replace('<', '\\u003c')
    (out / 'refit-walkthrough.html').write_text(template.replace('/* WALKTHROUGH_DATA */', payload))
    print('PASS: CLI before=1, after=0; six actual viewports; fixture behaviour tests=0')
    print(out / 'refit-walkthrough.html')
    print('Share the HTML and evidence.json. Raw logs and reports can contain local paths.')


if __name__ == '__main__':
    main()
