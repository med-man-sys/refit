"""Capture fictional blind-review inputs; this does not grade a model's review."""
import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--out', type=Path, required=True, help='new evidence directory outside source')
    args = parser.parse_args()
    root, out = args.source.resolve(), args.out.resolve()
    if out == root or root in out.parents:
        parser.error('evidence must be outside the source tree')
    out.mkdir(parents=True, exist_ok=False)
    fixture = root / 'tests/fixtures/dashboard_review'
    shutil.copytree(fixture, out / 'inputs', ignore=shutil.ignore_patterns('willow.html'))
    # Preserve the exact skill and relative reference layout without exposing old demo answers.
    for relative in ('prototypes/honest-dashboard-review/SKILL.md', 'skills/refit/references/honesty.md', 'prototypes/honest-dashboard-review/references/claim-verification.md'):
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / relative, target)
    evidence = {'viewport': {'width': 960, 'height': 960}, 'cases': {}, 'sha256': {}}
    for path in sorted(fixture.iterdir()):
        evidence['sha256'][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    for relative in ('prototypes/honest-dashboard-review/SKILL.md', 'skills/refit/references/honesty.md', 'tests/capture_review_trials.py', 'prototypes/honest-dashboard-review/references/claim-verification.md'):
        evidence['sha256'][relative] = hashlib.sha256((root / relative).read_bytes()).hexdigest()
    lock_path = Path.home() / '.cache/refit/browser.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            evidence['browser'] = browser.version
            context = browser.new_context(viewport=evidence['viewport'])
            blocked, errors = [], []

            def route_request(route):
                if route.request.url.startswith(('file:', 'data:')):
                    route.continue_()
                else:
                    blocked.append(route.request.url)
                    route.abort()

            context.route('**/*', route_request)
            page = context.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            for case in ('cedar', 'birch', 'willow'):
                for snapshot in (('mixed', 'clear', 'empty') if case != 'willow' else ('only',)):
                    key = f'{case}-{snapshot}'
                    page.goto((fixture / f'{case}.html').as_uri() + (f'?snapshot={snapshot}' if case != 'willow' else ''))
                    page.screenshot(path=str(out / f'{key}.png'), full_page=True)
                    # Willow intentionally has no source, DOM dump or contract in the handoff.
                    if case != 'willow':
                        evidence['cases'][key] = {
                            'text': page.locator('body').inner_text(),
                            'view': page.evaluate('view'),
                            'snapshot': page.evaluate('snapshot'),
                        }
            assert not blocked, blocked
            assert not errors, errors
            evidence['blocked_requests'] = blocked
            evidence['page_errors'] = errors
            browser.close()
    (out / 'evidence.json').write_text(json.dumps(evidence, indent=2) + '\n')
    print(f'Captured seven screenshots and six source/DOM snapshots in {out}')


if __name__ == '__main__':
    main()
