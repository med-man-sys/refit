"""Verify completed HTML reports render offline and retain their evidence at narrow widths."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('folder', type=Path, help='folder containing before/after-report.html')
args = parser.parse_args()
with sync_playwright() as p:
    browser = p.chromium.launch()
    for name in ['before', 'after']:
        for width in [1366, 390]:
            page = browser.new_page(viewport={'width': width, 'height': 900})
            errors, requests = [], []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('request', lambda r: requests.append(r.url))
            page.goto((args.folder / (name + '-report.html')).resolve().as_uri())
            assert page.locator('.view img').count() == 3
            for img in page.locator('.view img').all():
                img.evaluate("(img) => img.loading = 'eager'")
                img.evaluate('(img) => img.decode()')
                assert img.evaluate('(img) => img.naturalWidth > 0')
            assert page.evaluate('document.documentElement.scrollWidth') == width
            title = page.locator('h1').inner_text()
            assert ('Hard failures at 3' in title) if name == 'before' else ('No configured hard failures' in title)
            if name == 'before':
                item = page.locator('.finding details').first
                item.locator('summary').click()
                assert item.get_attribute('open') is not None
                assert item.locator('pre').is_visible()
            assert not errors, errors
            assert all(url.startswith(('file:', 'data:')) for url in requests), requests
            page.close()
    browser.close()
print('PASS: reports render offline at desktop/phone widths; images and evidence expand correctly')
