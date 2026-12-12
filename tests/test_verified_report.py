"""A report must retain verified fields and use recorded, not asserted, provenance."""
import copy
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'prototypes/honest-dashboard-review/scripts'))
from verified_report import InvalidReport, checked_ledger, recording, write_report
from build_verified_report_fixture import CALL_ID, make_recording


class Tags(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.tags = []
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class VerifiedReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        self.ledger = json.loads((ROOT / 'tests/fixtures/structured_review/ledger.json').read_text())
        self.stream = self.out / 'stream.jsonl'
        self.output = self.out / 'report.html'

    def save(self, events=None):
        events = make_recording(self.ledger, ROOT) if events is None else events
        self.stream.write_text(''.join(json.dumps(e) + '\n' for e in events))

    def render(self, events=None):
        self.save(events)
        return write_report(self.stream, CALL_ID, ROOT, self.output, 'fixture')

    def test_counts_distinct_cases_and_preserves_acceptance_controls(self):
        self.ledger['findings'][2]['case_ids'].append('flint.parked_only')
        self.ledger['findings'][2]['acceptance'].append({'case_id': 'flint.parked_only',
            'expected': {'state': 'unknown', 'total': 0, 'checked': 0, 'clear': False}})
        result = self.render()
        self.assertEqual(result['confirmed_cases'], 4)  # overlapping claims must not count twice
        self.assertEqual(result['cases'], 12)
        page = self.output.read_text()
        self.assertIn('3 confirmed defect themes affect 4 distinct cases', page)
        self.assertIn('fixture-reviewer-1', page)
        self.assertIn('Constructed regression recording', page)
        self.assertIn('Rejected or unverified claims', page)
        self.assertIn('flint.active_alarm', page)
        self.assertIn('&quot;state&quot;: &quot;critical&quot;', page)
        self.assertIn('not a newly executed test', page)

    def test_missing_or_weakened_acceptance_fails(self):
        variants = []
        removed = copy.deepcopy(self.ledger)
        removed['findings'][0]['acceptance'] = []
        variants.append(removed)
        weakened = copy.deepcopy(self.ledger)
        weakened['findings'][0]['acceptance'][-1]['expected']['state'] = 'unknown'
        variants.append(weakened)
        omitted_field = copy.deepcopy(self.ledger)
        del omitted_field['findings'][1]['acceptance'][0]['expected']['clear']
        variants.append(omitted_field)
        for ledger in variants:
            with self.subTest(ledger=ledger['findings'][0]['id']), self.assertRaises(InvalidReport):
                checked_ledger(ledger, ROOT)

    def test_bad_refs_hashes_duplicates_and_partial_states_fail(self):
        for mutation in (
            lambda d: d['artifacts']['capture'].update(sha256='0' * 64),
            lambda d: d['artifacts']['capture'].update(path='../outside.json'),
            lambda d: d['cases'][0]['observed'].update(pointer='/does-not-exist'),
            lambda d: d['findings'][0]['source'].update(line=9999),
            lambda d: d['findings'][0]['case_ids'].append('nonexistent'),
            lambda d: d['cases'].append(copy.deepcopy(d['cases'][0])),
            lambda d: d['cases'][0]['expected'].pop('clear'),
            lambda d: d.update(provenance={'independent': True}),
            lambda d: d.update(summary={'failed_cases': 3}),
        ):
            ledger = copy.deepcopy(self.ledger)
            mutation(ledger)
            with self.assertRaises(InvalidReport):
                checked_ledger(ledger, ROOT)

    def test_false_and_zero_are_not_interchangeable(self):
        self.ledger['findings'][0]['acceptance'][0]['expected']['clear'] = 1
        with self.assertRaises(InvalidReport):
            checked_ledger(self.ledger, ROOT)

    def test_reject_unverified_cannot_enter_confirmed_counts(self):
        self.ledger['findings'][0]['disposition'] = 'reject'
        self.ledger['findings'][1]['disposition'] = 'unverified'
        self.assertEqual(self.render()['confirmed_cases'], 1)

    def test_only_successful_child_reads_are_reported(self):
        events = make_recording(self.ledger, ROOT)
        events[2]['message']['content'][0]['is_error'] = True
        events.insert(-1, {'type': 'assistant', 'parent_tool_use_id': None, 'message': {'content': [
            {'type': 'text', 'text': 'I checked screenshots, ran a browser and performed a blind review.'},
            {'type': 'thinking', 'thinking': 'PRIVATE_SENTINEL_MUST_NOT_APPEAR'}]}})
        self.render(events)
        page = self.output.read_text()
        self.assertNotIn('PRIVATE_SENTINEL', page)
        self.assertNotIn('I checked screenshots', page)
        _, runtime = recording(self.stream, CALL_ID)
        self.assertEqual(len(runtime['successful_reads']), 2)
        self.assertNotIn(str(ROOT / self.ledger['artifacts']['capture']['path']), runtime['successful_reads'])
        self.assertIn('reviewer received the parent', page)

    def test_missing_failed_duplicate_or_resumed_handoff_rejected(self):
        original = make_recording(self.ledger, ROOT)
        variants = []
        missing = copy.deepcopy(original); del missing[-2]; variants.append(missing)
        failed = copy.deepcopy(original); failed[-2]['message']['content'][0]['is_error'] = True; variants.append(failed)
        duplicate = copy.deepcopy(original); duplicate.insert(-1, copy.deepcopy(duplicate[-2])); variants.append(duplicate)
        resumed = copy.deepcopy(original); resumed[0]['message']['content'][0]['input']['resume'] = 'old'; variants.append(resumed)
        incomplete = copy.deepcopy(original); incomplete.pop(); variants.append(incomplete)
        no_id = copy.deepcopy(original); no_id[-2]['message']['content'][0]['content'].pop(); variants.append(no_id)
        wrong_role = copy.deepcopy(original); wrong_role[0]['message']['content'][0]['input']['subagent_type'] = 'author'; variants.append(wrong_role)
        forbidden = copy.deepcopy(original); forbidden[1]['message']['content'][0]['name'] = 'Write'; variants.append(forbidden)
        duplicate_read = copy.deepcopy(original); duplicate_read.insert(3, copy.deepcopy(duplicate_read[2])); variants.append(duplicate_read)
        malformed = copy.deepcopy(original); malformed[1]['message']['content'] = ['invalid block']; variants.append(malformed)
        for events in variants:
            self.save(events)
            with self.assertRaises(InvalidReport):
                recording(self.stream, CALL_ID)

    def test_legacy_prose_invalid_json_and_duplicate_keys_fail_closed(self):
        for raw in ('A plausible free-form review.', '{"schema_version":1,"schema_version":1}', '{"number":NaN}'):
            events = make_recording(self.ledger, ROOT)
            events[-2]['message']['content'][0]['content'][0]['text'] = raw
            self.output.write_text('STALE_SUCCESS')
            self.save(events)
            result = subprocess.run([sys.executable, str(ROOT / 'prototypes/honest-dashboard-review/scripts/verified_report.py'),
                '--stream', str(self.stream), '--call-id', CALL_ID, '--root', str(ROOT), '--output', str(self.output),
                '--recording-kind', 'fixture'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(self.output.exists())

    def test_background_launch_requires_matched_completed_child_json(self):
        events = make_recording(self.ledger, ROOT)
        events[-2]['message']['content'][0]['content'] = [
            {'type': 'text', 'text': 'Async agent launched successfully.\nagentId: fixture-reviewer-1\n'}]
        child = {'type': 'assistant', 'parent_tool_use_id': CALL_ID,
                 'message': {'content': [{'type': 'text', 'text': json.dumps(self.ledger)}]}}
        notification = {'type': 'system', 'subtype': 'task_notification', 'tool_use_id': CALL_ID,
                        'task_id': 'fixture-reviewer-1', 'status': 'completed'}
        events[-1:-1] = [child, notification]
        self.assertEqual(self.render(events)['confirmed_cases'], 4)
        self.assertIn('completed background reviewer', self.output.read_text())
        for key, value in [('status', 'failed'), ('task_id', 'unrelated'), ('tool_use_id', 'unrelated')]:
            bad = copy.deepcopy(events); bad[-2][key] = value
            self.save(bad)
            with self.assertRaises(InvalidReport):
                recording(self.stream, CALL_ID)
        pending = copy.deepcopy(events); del pending[-2]
        self.save(pending)
        with self.assertRaises(InvalidReport):
            recording(self.stream, CALL_ID)
        # The parent's JSON cannot stand in for the missing child result.
        spoof = copy.deepcopy(events); spoof[-3]['parent_tool_use_id'] = None
        self.save(spoof)
        with self.assertRaises(InvalidReport):
            recording(self.stream, CALL_ID)

    def test_artifacts_and_recording_cannot_be_overwritten(self):
        self.save()
        original = self.stream.read_bytes()
        with self.assertRaises(InvalidReport):
            write_report(self.stream, CALL_ID, ROOT, self.stream)
        self.assertEqual(self.stream.read_bytes(), original)
        with self.assertRaises(InvalidReport):
            write_report(self.stream, CALL_ID, ROOT, ROOT / 'report.html')

    def test_real_background_recording_is_bound_and_bad_classification_blocked(self):
        trial = ROOT / 'docs/review-trials/structured-2026-12-12'
        stream = trial / 'runtime-excerpt.jsonl'
        call_id = 'toolu_0166yJsDgL7kpDtQGSjHVjJG'
        ledger, runtime = recording(stream, call_id)
        self.assertEqual(runtime['completion_mode'], 'completed background reviewer')
        self.assertEqual(runtime['reviewer_id'], 'a1ed1da69c8b99320')
        self.assertEqual(len(ledger['cases']), 12)
        self.output.write_text('STALE_SUCCESS')
        with self.assertRaisesRegex(InvalidReport, 'confirmed defect references a matching case'):
            write_report(stream, call_id, trial / 'inputs', self.output)
        self.assertFalse(self.output.exists())

    def test_untrusted_fields_are_inert_html(self):
        self.ledger['findings'][0]['claim'] = '</h3><script>alert(1)</script><img src="https://bad.invalid" onerror="alert(2)">'
        self.render()
        page = self.output.read_text()
        tags = Tags(page).tags
        self.assertFalse({'script', 'img', 'iframe'} & {tag for tag, _ in tags})
        self.assertFalse(any(key.startswith('on') for _, attrs in tags for key in attrs))
        self.assertIn('&lt;script&gt;', page)
        self.assertIn("default-src 'none'", page)

    def test_native_acknowledgement_result_requires_each_control_acceptance(self):
        trial = ROOT / 'docs/review-trials/acknowledgement-2026-12-12'
        stream = trial / 'runtime-excerpt.jsonl'
        call_id = 'toolu_013aaRNU91Xp7T9VbiKHseVD'
        ledger, runtime = recording(stream, call_id)
        self.assertEqual(runtime['reviewer_id'], 'a17cb6ae0fa7859d1')
        self.assertEqual(len(ledger['cases']), 12)
        missing = {finding['id']: sorted(
            (set(finding['case_ids']) | set(finding['counterexamples'])) -
            {check['case_id'] for check in finding['acceptance']})
            for finding in ledger['findings']}
        self.assertEqual(missing, {'F1': [], 'F2': [], 'F3': ['amber.acknowledged_fault']})
        self.output.write_text('STALE_SUCCESS')
        with self.assertRaisesRegex(InvalidReport, 'missing acceptance checks for affected cases or controls'):
            write_report(stream, call_id, trial / 'inputs', self.output)
        self.assertFalse(self.output.exists())


if __name__ == '__main__':
    unittest.main()
