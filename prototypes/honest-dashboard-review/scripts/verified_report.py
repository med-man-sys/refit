"""Render a checked review ledger from a completed Claude agent tool result.

The recording is trusted local evidence, not a cryptographic attestation. Only
public tool events and the returned ledger are used; thinking blocks are ignored.
"""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import tempfile


class InvalidReport(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InvalidReport(message)


def parse_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key: ' + key)
            result[key] = value
        return result

    def constant(value):
        raise InvalidReport('non-finite JSON number: ' + value)

    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)


def fields(value, expected, where):
    require(isinstance(value, dict) and set(value) == set(expected.split()),
            where + ': unexpected or missing fields')


def string(value, where):
    require(isinstance(value, str) and bool(value.strip()), where + ': nonempty text required')


def same(left, right):
    # JSON types matter: false must not compare equal to 0.
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def unique(values, where):
    require(isinstance(values, list), where + ': list required')
    for value in values:
        string(value, where)
    require(len(set(values)) == len(values), where + ': duplicate IDs')


def recording(path, call_id):
    raw = Path(path).read_bytes()
    calls, results, child_reads, read_results = [], [], {}, {}
    completed = False
    notifications, child_final, final_index, completion_index = [], None, -1, -1
    for event_index, line in enumerate(raw.decode('utf-8').splitlines()):
        if not line.strip():
            continue
        event = parse_json(line)
        require(isinstance(event, dict), 'recording event must be an object')
        parent = event.get('parent_tool_use_id')
        if event.get('type') == 'system' and event.get('subtype') == 'task_notification' and event.get('tool_use_id') == call_id:
            notifications.append((event_index, event))
        if event.get('type') == 'result':
            completion_index = event_index
            completed = event.get('subtype') == 'success' and event.get('is_error') is False
        if event.get('type') not in ('assistant', 'user'):
            continue
        content = event.get('message', {}).get('content', [])
        if not isinstance(content, list):
            continue
        if event.get('type') == 'assistant' and parent == call_id:
            texts = [b['text'] for b in content if isinstance(b, dict) and b.get('type') == 'text']
            if texts:
                child_final, final_index = ''.join(texts), event_index
            if any(isinstance(b, dict) and b.get('type') == 'tool_use' for b in content):
                child_final, final_index = None, -1
        for block in content:
            require(isinstance(block, dict), 'invalid recording content block')
            if block.get('type') == 'tool_use':
                if block.get('id') == call_id and parent is None:
                    calls.append(block)
                if parent == call_id:
                    require(block.get('name') in ('Read', 'Grep', 'Glob'),
                            'reviewer used a tool outside the read-only contract')
                    if block.get('name') == 'Read':
                        require(block['id'] not in child_reads, 'duplicate reviewer Read call')
                        child_reads[block['id']] = block.get('input', {}).get('file_path')
            if block.get('type') == 'tool_result':
                if block.get('tool_use_id') == call_id and parent is None:
                    results.append(block)
                if parent == call_id:
                    require(block.get('tool_use_id') not in read_results, 'duplicate reviewer tool result')
                    read_results[block.get('tool_use_id')] = not block.get('is_error', False)
    require(completed, 'recording has no successful completed session')
    require(len(calls) == len(results) == 1, 'expected one unique agent call and completed result')
    call, result = calls[0], results[0]
    require(call.get('name') in ('Agent', 'Task'), 'selected call is not an agent tool')
    args = call.get('input', {})
    require(args.get('subagent_type') == 'refit:evidence-verifier', 'unexpected reviewer role')
    require(not any(args.get(k) for k in ('resume', 'fork', 'fork_context')), 'resumed/forked reviewer not supported')
    string(args.get('prompt'), 'delegation prompt')
    require(not result.get('is_error', False), 'reviewer returned an error')
    blocks = result.get('content')
    require(isinstance(blocks, list) and blocks and isinstance(blocks[0], dict) and blocks[0].get('type') == 'text', 'missing reviewer ledger')
    ids = []
    for block in blocks:
        require(isinstance(block, dict), 'invalid reviewer metadata block')
        if block.get('type') == 'text':
            ids.extend(re.findall(r'^agentId: ([A-Za-z0-9_-]+)(?:\s|$)', block['text'], re.MULTILINE))
    require(len(ids) == 1, 'missing or ambiguous returned reviewer identifier')
    if notifications:
        require(len(notifications) == 1 and notifications[0][1].get('status') == 'completed'
                and notifications[0][1].get('task_id') == ids[0], 'missing or mismatched reviewer completion')
    mode = 'direct tool result'
    try:
        ledger = parse_json(blocks[0]['text'])
    except (ValueError, TypeError):
        # A background launch acknowledgement is not a review. Require the actual
        # final child message plus its matching completion notification.
        require(len(notifications) == 1 and child_final is not None
                and final_index < notifications[0][0] < completion_index,
                'reviewer result is not JSON and has no matched completed background result')
        ledger = parse_json(child_final)
        mode = 'completed background reviewer'
    reads = sorted({p for key, p in child_reads.items() if read_results.get(key) and isinstance(p, str)})
    return ledger, {'call_id': call_id, 'reviewer_id': ids[0], 'role': args['subagent_type'],
                    'successful_reads': reads, 'completion_mode': mode, 'stream_sha256': hashlib.sha256(raw).hexdigest()}


def checked_ledger(ledger, root):
    fields(ledger, 'schema_version artifacts cases findings unassessed', 'ledger')
    version = ledger['schema_version']
    require(type(version) is int and version in (1, 2), 'unsupported ledger version')
    root = Path(root).resolve()
    artifacts = ledger['artifacts']
    require(isinstance(artifacts, dict) and artifacts, 'artifacts required')
    loaded = {}
    for key, item in artifacts.items():
        string(key, 'artifact ID')
        fields(item, 'path sha256', 'artifact ' + key)
        string(item['path'], 'artifact path')
        relative = Path(item['path'])
        require(not relative.is_absolute() and '..' not in relative.parts, 'artifact path must stay under evidence root')
        path = (root / relative).resolve()
        require(root in path.parents and path.is_file(), 'artifact missing or escapes evidence root')
        data = path.read_bytes()
        require(hashlib.sha256(data).hexdigest() == item['sha256'], 'artifact hash mismatch: ' + key)
        loaded[key] = data

    def reference(ref, json_pointer=False):
        fields(ref, 'artifact pointer' if json_pointer else 'artifact line', 'evidence reference')
        require(ref['artifact'] in loaded, 'unknown artifact reference')
        data = loaded[ref['artifact']].decode('utf-8')
        if not json_pointer:
            line = ref['line']
            require(type(line) is int and 1 <= line <= len(data.splitlines()), 'source line does not exist')
            return
        pointer = ref['pointer']
        require(isinstance(pointer, str) and (pointer == '' or pointer.startswith('/')), 'invalid JSON pointer')
        value = parse_json(data)
        for token in pointer.split('/')[1:] if pointer else []:
            require(not re.search(r'~(?![01])', token), 'invalid JSON pointer escape')
            token = token.replace('~1', '/').replace('~0', '~')
            if isinstance(value, list):
                require(bool(re.fullmatch(r'0|[1-9][0-9]*', token)), 'invalid array index')
                require(int(token) < len(value), 'JSON pointer index missing')
                value = value[int(token)]
            else:
                require(isinstance(value, dict) and token in value, 'JSON pointer field missing')
                value = value[token]
        return value

    require(isinstance(ledger['cases'], list) and ledger['cases'], 'cases required')
    cases = {}
    for case in ledger['cases']:
        fields(case, 'id input observed expected', 'case')
        string(case['id'], 'case ID')
        require(case['id'] not in cases, 'duplicate case ID')
        observed = reference(case['observed'], True)
        input_value = reference(case['input'], True)
        require(isinstance(observed, dict) and observed, 'observed state must be a nonempty object')
        require(isinstance(case['expected'], dict) and set(case['expected']) == set(observed),
                'expected state must preserve all observed fields')
        cases[case['id']] = dict(case, input_value=input_value, observed_value=observed,
                                 mismatch=not same(observed, case['expected']))
    require(isinstance(ledger['findings'], list), 'findings must be a list')
    ids, confirmed = set(), set()
    for finding in ledger['findings']:
        finding_fields = 'id claim disposition case_ids source contract counterexamples'
        fields(finding, finding_fields + (' acceptance' if version == 1 else ''), 'finding')
        string(finding['id'], 'finding ID')
        require(finding['id'] not in ids, 'duplicate finding ID')
        ids.add(finding['id'])
        string(finding['claim'], 'claim')
        require(finding['disposition'] in ('supported', 'narrow', 'reject', 'unverified'), 'invalid disposition')
        unique(finding['case_ids'], 'case_ids')
        unique(finding['counterexamples'], 'counterexamples')
        require(set(finding['case_ids'] + finding['counterexamples']) <= set(cases), 'unknown case ID')
        reference(finding['source'])
        reference(finding['contract'])
        acceptance = set()
        if version == 1:
            require(isinstance(finding['acceptance'], list), 'acceptance must be a list')
            for test in finding['acceptance']:
                fields(test, 'case_id expected', 'acceptance check')
                require(test['case_id'] in cases and test['case_id'] not in acceptance, 'invalid/duplicate acceptance case')
                acceptance.add(test['case_id'])
                require(same(test['expected'], cases[test['case_id']]['expected']),
                        'acceptance must preserve the entire contract-expected state')
        if finding['disposition'] in ('supported', 'narrow'):
            require(finding['case_ids'] and finding['counterexamples'], 'confirmed finding needs cases and counterexamples')
            if version == 1:
                require(set(finding['case_ids'] + finding['counterexamples']) <= acceptance,
                        'confirmed finding missing acceptance checks for affected cases or controls')
            require(all(cases[key]['mismatch'] for key in finding['case_ids']), 'confirmed defect references a matching case')
            confirmed.update(finding['case_ids'])
    unique(ledger['unassessed'], 'unassessed limits')
    require(ledger['unassessed'], 'scope limits required')
    return cases, confirmed


def displayed_finding(finding, cases, version):
    """Expand v2 references after validation without editing the returned ledger."""
    if version == 1:
        return finding
    case_ids = dict.fromkeys(finding['case_ids'] + finding['counterexamples'])
    return dict(finding, acceptance=[{'case_id': key, 'expected': cases[key]['expected']}
                                     for key in case_ids])


def render(ledger, runtime, cases, confirmed, recording_kind):
    esc = lambda value: html.escape(str(value), quote=True)
    pre = lambda value: '<pre>' + esc(json.dumps(value, indent=2, ensure_ascii=False)) + '</pre>'
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">',
             '<title>Dashboard evidence review</title>',
             '<style>body{font:16px/1.5 system-ui;max-width:1000px;margin:2rem auto;padding:0 1rem;overflow-wrap:anywhere;color:#172327;background:#fff}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f1f4f5;padding:1rem}table{border-collapse:collapse;width:100%}td,th{border:1px solid #87979c;padding:.5rem;text-align:left;vertical-align:top;overflow-wrap:anywhere}h2{margin-top:2rem}</style>',
             '<h1>Dashboard evidence review</h1>']
    if recording_kind == 'fixture':
        parts.append('<p><strong>Constructed regression recording. No model review was run for this example.</strong></p>')
    parts.append('<p>Ledger format: version ' + str(ledger['schema_version']) + '.</p>')
    if ledger['schema_version'] == 2:
        parts.append('<p>Acceptance checks below are generated from every listed affected case and control '
                     'using its reviewed expected state. They are proposed checks, not executed tests. '
                     'The returned ledger is unchanged.</p>')
    parts += ['<p>Scope: the ' + str(len(cases)) + ' listed case IDs only. '
              + str(sum(f['disposition'] in ('supported', 'narrow') for f in ledger['findings']))
              + ' confirmed defect themes affect ' + str(len(confirmed)) + ' distinct cases.</p>',
              '<p>“Confirmed” means the recorded reviewer supported or narrowed the claim. '
              'Mechanical validation checks structure, references and consistency, not semantic correctness.</p>',
              '<h2>Recorded reviewer activity</h2>',
              '<p>Draft author: parent session. Reviewer: ' + esc(runtime['role']) + '; returned ID: '
              + esc(runtime['reviewer_id']) + '; call: ' + esc(runtime['call_id']) + '.</p>',
              '<p>Completion: ' + esc(runtime['completion_mode']) + '.</p>',
              '<p>The reviewer received the parent’s delegation prompt. This is not a blind-review claim. '
              'The selected call contains no resume/fork parameter. Artifacts below are supplied evidence; '
              'this report does not claim browser execution or pixel comparison by either model role.</p>',
              '<p>Successful reviewer Read paths recorded in the stream:</p>' + pre(runtime['successful_reads']),
              '<p>Recording SHA-256: ' + esc(runtime['stream_sha256']) + '</p>',
              '<h2>Cases and proposed acceptance results</h2>']
    for key, case in cases.items():
        parts += ['<h3>' + esc(key) + '</h3><p>'
                  + ('Observed state differs from reviewer expectation.' if case['mismatch'] else 'Observed state matches reviewer expectation.')
                  + '</p><p>Input</p>' + pre(case['input_value']),
                  '<p>Observed from supplied artifact</p>' + pre(case['observed_value']),
                  '<p>Contract-expected acceptance result (not a newly executed test)</p>' + pre(case['expected'])]
    for title, dispositions in [('Confirmed findings', ('supported', 'narrow')), ('Rejected or unverified claims', ('reject', 'unverified'))]:
        parts.append('<h2>' + title + '</h2>')
        for finding in ledger['findings']:
            if finding['disposition'] in dispositions:
                parts += ['<h3>' + esc(finding['id']) + ': ' + esc(finding['claim']) + '</h3>',
                          pre(displayed_finding(finding, cases, ledger['schema_version']))]
    parts += ['<h2>Unassessed</h2>' + pre(ledger['unassessed']),
              '<h2>Bound evidence artifacts</h2>' + pre(ledger['artifacts']), '</html>']
    return '\n'.join(parts) + '\n'


def write_report(stream, call_id, root, output, recording_kind='claude-code'):
    root, output, stream = Path(root).resolve(), Path(output).resolve(), Path(stream).resolve()
    require(recording_kind in ('claude-code', 'fixture'), 'unknown recording kind')
    require(output.suffix == '.html', 'output must be an HTML file')
    require(output != root and root not in output.parents and output != stream,
            'output must be outside the evidence root and must not replace the recording')
    # Invalidate a previous report before reading possibly invalid inputs.
    if output.exists():
        output.unlink()
    ledger, runtime = recording(stream, call_id)
    cases, confirmed = checked_ledger(ledger, root)
    page = render(ledger, runtime, cases, confirmed, recording_kind)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=output.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(page)
    try:
        temporary.replace(output)
    finally:
        if temporary.exists():
            temporary.unlink()
    return {'cases': len(cases), 'confirmed_cases': len(confirmed), 'reviewer_id': runtime['reviewer_id']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stream', type=Path, required=True)
    parser.add_argument('--call-id', required=True)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--recording-kind', choices=['claude-code', 'fixture'], default='claude-code')
    args = parser.parse_args()
    try:
        result = write_report(args.stream, args.call_id, args.root, args.output, args.recording_kind)
    except (ValueError, OSError, KeyError, TypeError, OverflowError, RecursionError) as error:
        parser.exit(2, 'verified_report: ' + str(error) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
