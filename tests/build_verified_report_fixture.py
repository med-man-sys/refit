"""Construct a labeled regression recording; this does not call any model."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

CALL_ID = 'fixture-review-call'


def make_recording(ledger, root):
    def event(kind, content, parent=None):
        return {'type': kind, 'parent_tool_use_id': parent, 'message': {'content': content}}
    events = [event('assistant', [{'type': 'tool_use', 'id': CALL_ID, 'name': 'Agent', 'input': {
        'subagent_type': 'refit:evidence-verifier', 'prompt': 'Constructed test: verify the supplied draft ledger.',
        'run_in_background': False}}])]
    for index, item in enumerate(ledger['artifacts'].values()):
        read_id = 'fixture-read-' + str(index)
        events.extend([
            event('assistant', [{'type': 'tool_use', 'id': read_id, 'name': 'Read',
                                 'input': {'file_path': str(root / item['path'])}}], CALL_ID),
            event('user', [{'type': 'tool_result', 'tool_use_id': read_id,
                            'content': 'Constructed successful read event.'}], CALL_ID)])
    events += [event('user', [{'type': 'tool_result', 'tool_use_id': CALL_ID, 'content': [
        {'type': 'text', 'text': json.dumps(ledger)}, {'type': 'text', 'text': 'agentId: fixture-reviewer-1\n'}]}]),
        {'type': 'result', 'subtype': 'success', 'is_error': False}]
    return events


def build(source, out, schema_version=2):
    out.mkdir(parents=True, exist_ok=False)
    root = out / 'inputs'
    root.mkdir()
    ledger = json.loads((source / 'tests/fixtures/structured_review/ledger.json').read_text())
    if schema_version == 2:
        # This is an explicitly constructed example, never a rewritten native result.
        ledger['schema_version'] = 2
        for finding in ledger['findings']:
            finding.pop('acceptance')
    for item in ledger['artifacts'].values():
        target = root / item['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / item['path'], target)
        assert hashlib.sha256(target.read_bytes()).hexdigest() == item['sha256']
    stream = out / 'constructed-recording.jsonl'
    stream.write_text(''.join(json.dumps(event) + '\n' for event in make_recording(ledger, root)))
    sys.path.insert(0, str(source / 'prototypes/honest-dashboard-review/scripts'))
    from verified_report import write_report
    result = write_report(stream, CALL_ID, root, out / 'report.html', 'fixture')
    print(json.dumps(result))
    return out / 'report.html'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--schema-version', type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    if args.source.resolve() == args.out.resolve() or args.source.resolve() in args.out.resolve().parents:
        parser.error('output must be outside source')
    build(args.source.resolve(), args.out.resolve(), args.schema_version)
