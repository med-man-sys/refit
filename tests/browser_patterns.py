"""Prove visual and behavior boundaries using broken/corrected fictional patterns."""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from playwright.sync_api import sync_playwright

SIZES = [(1366, 768), (960, 960), (390, 844)]
BROKEN = {
    'form': {'accessible_name', 'invalid_rejected', 'error_explained', 'error_associated', 'error_focus'},
    'dialog': {'opening_focus', 'forward_wrap', 'reverse_wrap', 'background_inert', 'escape_closes', 'closing_focus'},
    'status': {'stale_labeled', 'failed_distinct', 'missing_not_zero', 'critical_preserved',
               'history_not_invented', 'summary_matches_evidence', 'age_visible', 'unknown_not_healthy'},
}


def form_checks(page):
    field = page.locator('#email')
    checks = {'accessible_name': page.get_by_role('textbox', name='Email address', exact=True).count() == 1}
    field.fill('not-an-email')
    page.get_by_role('button', name='Preview signup').click()
    checks.update(
        invalid_rejected=page.locator('#result').inner_text() == '',
        error_explained=page.locator('#error').is_visible() and bool(page.locator('#error').text_content()),
        error_associated=field.get_attribute('aria-invalid') == 'true' and
                         'error' in (field.get_attribute('aria-describedby') or '').split(),
        error_focus=page.evaluate("document.activeElement.id === 'email'"),
        input_preserved=field.input_value() == 'not-an-email',
    )
    field.fill('visitor@example.invalid')
    page.get_by_role('button', name='Preview signup').click()
    checks['recovery_succeeds'] = ('Preview accepted' in page.locator('#result').inner_text()
                                  and not page.locator('#error').is_visible()
                                  and field.get_attribute('aria-invalid') != 'true')
    return checks


def dialog_checks(page):
    panel = page.locator('#preview')
    page.locator('#open').click()
    checks = {'opening_focus': page.evaluate("document.activeElement.id === 'nickname'")}
    page.locator('#confirm').focus()
    page.keyboard.press('Tab')
    checks['forward_wrap'] = page.evaluate("document.activeElement.id === 'nickname'")
    page.locator('#nickname').focus()
    page.keyboard.press('Shift+Tab')
    checks['reverse_wrap'] = page.evaluate("document.activeElement.id === 'confirm'")
    page.locator('#outside').evaluate('(element) => element.focus()')
    checks['background_inert'] = page.evaluate("document.activeElement.id !== 'outside'")
    page.locator('#nickname').focus()
    page.keyboard.press('Escape')
    checks['escape_closes'] = not panel.is_visible()
    if panel.is_visible():
        page.locator('#cancel').click()
    page.locator('#open').click()
    page.locator('#cancel').click()
    # Native dialog close events are queued; wait for that event before observing focus.
    page.wait_for_function("() => !document.querySelector('#preview').checkVisibility()")
    checks['closing_focus'] = page.evaluate("document.activeElement.id === 'open'")
    return checks


def status_checks(page):
    def content(selector):
        return page.locator(selector).inner_text().lower()
    return {
        'zero_preserved': content('#north .value') == '0 units',
        'stale_labeled': 'stale' in content('#east .state') and 'last known' in content('#east .value'),
        'failed_distinct': 'no reading' in content('#south .state') and 'last known: 22' in content('#south .value'),
        'missing_not_zero': 'no data' in content('#west .state') and content('#west .value') == 'no value available',
        'critical_preserved': 'critical' in content('#reserve .state') and 'stale' in content('#reserve .state'),
        'history_not_invented': content('#history') == 'history: not recorded',
        'summary_matches_evidence': content('#summary') == '5 sources · 1 healthy · 1 stale · 2 unknown · 1 critical',
        'age_visible': content('#east .age') == 'read 16 min before snapshot',
        'unknown_not_healthy': page.locator('#south .state.unknown, #west .state.unknown').count() == 2
                              and page.locator('#south .healthy, #west .healthy').count() == 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--out', type=Path, required=True, help='new output directory outside the source')
    args = parser.parse_args()
    root, out = args.source.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    evidence = {'recorded_utc': datetime.now(timezone.utc).isoformat(), 'visual': [], 'behavior': [], 'sha256': {}}
    # Each CLI owns its browser lock. Finish all CLI calls before opening the behavior browser.
    for pattern in BROKEN:
        for version in ['before', 'after']:
            name = pattern + '-' + version
            source = root / 'demo/patterns' / pattern / (version + '.html')
            expected = 1 if name == 'form-before' else 0
            result = subprocess.run([sys.executable, str(root / 'refit-check'), source.as_uri(),
                '--driver', 'playwright', '--offline', '--strict', '--name', name, '--out', str(out)],
                capture_output=True, text=True)
            (out / (name + '-cli.txt')).write_text(result.stdout + result.stderr)
            if result.returncode != expected:
                raise AssertionError(f'{name}: CLI exit {result.returncode}, expected {expected}; see {out}')
            summary = json.loads((out / (name + '-summary.json')).read_text())
            assert [row['size'] for row in summary] == [f'{w}x{h}' for w, h in SIZES]
            if name == 'form-before':
                assert all('unnamed_control' in row['hard'] for row in summary)
                assert 'page_wider_than_window' in summary[-1]['hard']
            evidence['visual'].append({'fixture': name, 'exit': result.returncode, 'viewports': summary})
    lock_path = Path.home() / '.cache/refit/browser.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open('a') as lock, sync_playwright() as p:
        fcntl.flock(lock, fcntl.LOCK_EX)
        browser = p.chromium.launch()
        for pattern, check in [('form', form_checks), ('dialog', dialog_checks), ('status', status_checks)]:
            for version in ['before', 'after']:
                for width, height in SIZES:
                    context = browser.new_context(viewport={'width': width, 'height': height}, reduced_motion='reduce')
                    external, errors = [], []
                    def route(request):
                        if request.request.url.startswith(('file:', 'data:')):
                            request.continue_()
                        else:
                            external.append(request.request.url)
                            request.abort()
                    context.route('**/*', route)
                    page = context.new_page()
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.goto((root / 'demo/patterns' / pattern / (version + '.html')).as_uri())
                    checks = check(page)
                    failed = {key for key, passed in checks.items() if not passed}
                    expected = BROKEN[pattern] if version == 'before' else set()
                    row = {'fixture': pattern + '-' + version, 'size': [width, height], 'checks': checks,
                           'errors': errors, 'external_requests': external}
                    evidence['behavior'].append(row)
                    (out / 'evidence.json').write_text(json.dumps(evidence, indent=2) + '\n')
                    assert not errors and not external, row
                    assert failed == expected, f'{row}: expected failed checks {sorted(expected)}'
                    if pattern == 'dialog':
                        page.locator('#open').click()
                    elif pattern == 'form':
                        page.locator('#email').fill('not-an-email')
                        page.get_by_role('button', name='Preview signup').click()
                    page.screenshot(path=str(out / f'{pattern}-{version}-interaction-{width}x{height}.png'), full_page=True)
                    context.close()
        browser.close()
    sources = list((root / 'demo/patterns').rglob('*')) + [root / 'tests/browser_patterns.py',
        root / 'tests/pattern_state.cjs', root / 'skills/refit/scripts/refit_lint.js']
    for path in sorted(sources):
        if path.is_file():
            evidence['sha256'][str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    (out / 'evidence.json').write_text(json.dumps(evidence, indent=2) + '\n')
    print('PASS: six fixtures at three widths; broken behavior fails expected checks; corrected behavior passes')
    print('PASS: dialog/status baselines pass visual lint while failing behavior/truth checks')


if __name__ == '__main__':
    main()
