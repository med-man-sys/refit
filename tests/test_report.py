"""Report evidence must stay truthful and page content must never become executable HTML."""
import base64
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/refit/scripts'))
from refit_report import write_report

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl6PssAAAAASUVORK5CYII=')


class Markup(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)

    def fixture(self, problems, hard, size='390x844'):
        stem = self.out / ('page-' + size)
        stem.with_suffix('.png').write_bytes(PNG)
        stem.with_suffix('.json').write_text(json.dumps({
            'url': 'https://private.invalid/?secret=DO_NOT_COPY',
            'blocked_requests': ['https://private.invalid/blocked'],
            'problems': problems, 'hard': hard}))
        return {'size': size, 'hard': hard, 'warnings': {}}

    def test_warnings_are_visible_when_gate_passes(self):
        row = self.fixture({'text_clipped': {'count': 2, 'examples': [{'where': '#name'}]}}, [])
        html = write_report(self.out, 'page', [row]).read_text()
        self.assertIn('No configured hard failures', html)
        self.assertIn('Review warning', html)
        self.assertIn('2 detection(s)', html)
        self.assertIn('#name', html)
        self.assertIn('Human judgments — not assessed', html)
        self.assertNotIn('DO_NOT_COPY', html)
        self.assertNotIn('https://private.invalid/blocked', html)

    def test_untrusted_page_evidence_is_inert(self):
        hostile = '</pre><script>alert(1)</script><img src="https://bad.invalid" onerror="alert(2)">'
        row = self.fixture({hostile: {'count': 1, 'examples': [{'where': hostile, 'html': hostile}]}}, [hostile])
        html = write_report(self.out, 'page', [row], strict=True).read_text()
        tags = Markup(html).tags
        self.assertNotIn('script', [t for t, a in tags])
        for tag, attrs in tags:
            self.assertFalse(any(k.startswith('on') for k in attrs))
            if tag == 'img':
                self.assertTrue(attrs['src'].startswith('data:image/png;base64,'))
            if tag == 'a':
                self.assertTrue(attrs['href'].startswith('#'))
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('default-src &#x27;none&#x27;'.replace('&#x27;', "'"), html)

    def test_hard_level_and_widths_stay_distinct(self):
        problem = {'text_clipped': {'count': 1, 'examples': []}}
        rows = [self.fixture(problem, ['text_clipped']), self.fixture(problem, [], '960x960')]
        html = write_report(self.out, 'page', rows).read_text()
        self.assertIn('Hard failures at 1 of 2 viewports', html)
        self.assertIn('1 reported problem class(es)', html)
        self.assertEqual(html.count('data:image/png;base64,'), 2)
        self.assertIn('1 detection(s) · hard', html)
        self.assertIn('1 detection(s) · warning', html)

    def test_empty_or_incomplete_evidence_cannot_make_a_report(self):
        with self.assertRaises(ValueError):
            write_report(self.out, 'page', [])
        row = self.fixture({}, [])
        (self.out / 'page-390x844.png').unlink()
        with self.assertRaises(FileNotFoundError):
            write_report(self.out, 'page', [row])
        self.assertFalse((self.out / 'page-report.html').exists())


if __name__ == '__main__':
    unittest.main()
