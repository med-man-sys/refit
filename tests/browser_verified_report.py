"""Render the constructed verified-report example at desktop and phone sizes."""
import argparse
import fcntl
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
from build_verified_report_fixture import build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--schema-version', type=int, choices=(1, 2), default=2)
    parser.add_argument('--native', action='store_true', help='replay the recorded version 2 trial')
    args = parser.parse_args()
    source, out = args.source.resolve(), args.out.resolve()
    if out == source or source in out.parents:
        parser.error('output must be outside source')
    if args.native:
        sys.path.insert(0, str(source / 'prototypes/honest-dashboard-review/scripts'))
        from verified_report import write_report
        trial = source / 'docs/review-trials/format-v2-2026-12-12'
        metadata = json.loads((trial / 'metrics.json').read_text())
        report = out / 'report.html'
        result = write_report(trial / 'runtime-excerpt.jsonl', metadata['call_id'],
                              trial / 'inputs', report, 'claude-code')
        assert result['cases'] == 9 and result['confirmed_cases'] == 3, result
        expected = ['2 confirmed defect themes affect 3 distinct cases', metadata['reviewer_id'],
                    'amber.ringing', 'birch.acknowledged_fault', 'Ledger format: version 2',
                    'Acceptance checks below are generated']
    else:
        report = build(source, out, args.schema_version)
        expected = ['3 confirmed defect themes affect 4 distinct cases', 'Constructed regression recording',
                    'fixture-reviewer-1', 'flint.active_alarm', f'Ledger format: version {args.schema_version}']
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
                assert all(value in text for value in expected)
                if args.native:
                    assert 'Constructed regression recording' not in text
                assert 'not a newly executed test' in text
                if args.native or args.schema_version == 2:
                    assert 'Acceptance checks below are generated' in text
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
