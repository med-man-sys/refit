"""Capture fictional event sequences for a dashboard review, without model calls."""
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
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root, out = args.source.resolve(), args.out.resolve()
    if out == root or root in out.parents:
        parser.error('output must be outside the source tree')
    out.mkdir(parents=True, exist_ok=False)
    source = root / 'tests/fixtures/dashboard_transitions'
    shutil.copytree(source, out / 'inputs')
    evidence = {'viewport': {'width': 960, 'height': 960}, 'cases': {}, 'sha256': {}}
    for path in sorted(source.iterdir()):
        evidence['sha256'][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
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
            for implementation in ('marsh', 'grove'):
                for sequence in ('sequence', 'empty'):
                    key = f'{implementation}-{sequence}'
                    page.goto((source / f'{implementation}.html').as_uri() + f'?sequence={sequence}')
                    actual = page.evaluate('({width: innerWidth, height: innerHeight})')
                    assert actual == evidence['viewport'], actual
                    page.screenshot(path=str(out / f'{key}.png'), full_page=True)
                    evidence['cases'][key] = {
                        'text': page.locator('body').inner_text(),
                        'events': page.evaluate('events'), 'views': page.evaluate('views'),
                    }
            assert not blocked, blocked
            assert not errors, errors
            evidence.update(blocked_requests=blocked, page_errors=errors)
            browser.close()
    (out / 'evidence.json').write_text(json.dumps(evidence, indent=2) + '\n')
    print('Captured four event-sequence pages with 18 visible steps')


if __name__ == '__main__':
    main()
