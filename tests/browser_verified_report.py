"""Render the constructed verified-report example at desktop and phone sizes."""
import argparse
import fcntl
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from build_verified_report_fixture import build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    source, out = args.source.resolve(), args.out.resolve()
    if out == source or source in out.parents:
        parser.error('output must be outside source')
    report = build(source, out)
    lock_path = Path.home() / '.cache/refit/browser.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    results = []
    with lock_path.open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            for width, height in ((1280, 900), (390, 844)):
                page = browser.new_page(viewport={'width': width, 'height': height})
                blocked, errors = [], []

                def route_request(route):
                    if route.request.url.startswith('file:'):
                        route.continue_()
                    else:
                        blocked.append(route.request.url)
                        route.abort()

                page.route('**/*', route_request)
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(report.as_uri())
                assert page.evaluate('innerWidth') == width
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
                text = page.locator('body').inner_text()
                assert '3 confirmed defect themes affect 4 distinct cases' in text
                assert 'Constructed regression recording' in text
                assert 'fixture-reviewer-1' in text and 'flint.active_alarm' in text
                assert 'not a newly executed test' in text
                assert page.locator('script,iframe,img').count() == 0
                assert not errors and not blocked, (errors, blocked)
                page.screenshot(path=str(out / f'report-{width}.png'))
                results.append({'width': width, 'height': height, 'horizontal_overflow': False,
                                'javascript_errors': errors, 'external_requests': blocked})
                page.close()
            browser.close()
    (out / 'browser-check.json').write_text(json.dumps(results, indent=2) + '\n')
    print('Structured report renders at desktop and phone widths; counts, provenance and controls retained.')


if __name__ == '__main__':
    main()
