# Structured report contract, version 2

Use this format for a native `refit:evidence-verifier` result that will be exported
by `scripts/verified_report.py` after the session completes. Return one JSON object,
without a Markdown fence, preamble or trailing narrative. The parent passes the
reference path, draft claims, input scope and artifact manifest to the fresh reviewer.
The reviewer must check the source and expected states; the draft is not an answer key.

The exporter reads the JSON directly from the completed agent tool result, not a
replacement file or the parent's final answer. It derives totals and provenance.
It does not prove semantic correctness, authenticate a recording, or certify a UI.

## Exact fields

Every object below accepts only the named fields. No `summary`, total, model identity,
blindness/independence claim, execution claim or other provenance belongs in this JSON.

- `schema_version`: integer `2`.
- `artifacts`: object keyed by a short artifact ID. Each value has `path` (relative
  to the evidence root, no traversal) and `sha256` (the file's SHA-256). Use the
  supplied artifact manifest, if available; never invent hashes. The exporter
  recomputes them. Include every referenced capture, source and contract.
- `cases`: nonempty list of objects with `id`, `input`, `observed`, `expected`.
  IDs must be unique across all implementations. `input` and `observed` each have
  `artifact` (ID from artifacts) and `pointer` (RFC 6901 JSON pointer into that
  artifact). `expected` is the complete contract-expected state object. Its keys
  must equal the captured observed state's keys; retain critical, count, value,
  cache, freshness and all-clear fields present in that contract. The exporter
  reads the actual input and observed state directly from the bound artifact.
- `findings`: list of objects with `id`, `claim`, `disposition`, `case_ids`, `source`,
  `contract`, `counterexamples`. Use scoped, corrected claim wording.
  `disposition` is `supported`, `narrow`, `reject` or `unverified`. `case_ids` and
  `counterexamples` are lists of known case IDs. `source` and `contract` each have
  `artifact` and `line` (existing, one-based source line). Positive matches belong in the cases table, not this defect-only
  findings list. Passing controls belong in `counterexamples`, not `case_ids`.
  Do not include an `acceptance` field. The exporter generates one acceptance check
  for each distinct ID in `case_ids` plus `counterexamples`, using that case's entire
  `expected` object. Shared cases retain the same expected result across findings.
  A supported/narrowed defect needs at least one mismatching case and one
  counterexample/control. Include a valid critical control when relevant. A control
  can exercise a correct field in a case with another defect; its full expected
  state still belongs in the case table. Rejected/unverified claims stay separate
  and do not contribute to confirmed totals.
- `unassessed`: nonempty list of scope limitations. State what the supplied evidence
  cannot establish. No invented monitoring history or universal trust claims.

Example case (artifact `capture` contains this input and captured state):

```json
{
  "id": "panel.unread",
  "input": {"artifact": "capture", "pointer": "/cases/panel/inputs/unread"},
  "observed": {"artifact": "capture", "pointer": "/cases/panel/views/unread"},
  "expected": {"state": "unknown", "total": 2, "checked": 1, "clear": false}
}
```

Expected states and claim wording still require source review. The exporter can
reject missing controls, unknown case references, incomplete expected states and
contradictory classifications; it cannot discover that the expected state itself violates
an arbitrary prose contract. Unsupported input shapes belong in `unassessed` rather
than fabricated JSON evidence. This version supports structured captured states;
it is not a screenshot-only report format.

## Export after the recorded session finishes

A trusted local runner saves Claude's `stream-json` output with `--verbose` and
`--forward-subagent-text`. Keep that raw recording private: it may contain owner
inputs and private model content. The exporter ignores thinking and parent narrative,
reads only public tool events and the selected returned JSON, and writes a local
HTML report. Do not postprocess or rewrite the JSON returned by the reviewer.

```sh
python scripts/verified_report.py \
  --stream /private/completed-stream.jsonl \
  --call-id ACTUAL_AGENT_TOOL_CALL_ID \
  --root /absolute/evidence-root \
  --output /absolute/report-output/review.html
```

Run from this skill directory. The output must be outside the evidence root and
must not replace the recording. Exit 2 means no valid new report; a previous output
at that path is removed before validation. Return the generated file/link as the
final deliverable, with only its validation outcome and scope limits. Do not append
a newly invented narrative summary. If there is no completed recording or authorized
local exporter, say the structured result has not been mechanically validated.

For backgrounded reviewers, a launch acknowledgement is insufficient. The exporter
requires the final child JSON message, its matching completed task notification and
a successful session result. Missing, failed or mismatched completion is rejected.

Successful Read paths and the reviewer identifier come from matched runtime events.
The report says the reviewer received the parent's prompt and makes no blind-review
claim. A recording is trusted input from the caller, not tamper-proof proof of origin.
Constructed regression recordings must use `--recording-kind fixture`; they receive
an explicit synthetic-example label and are never evidence of a model run.

## Historical version 1

The exporter still accepts version 1 under its original rules, including explicit
per-finding `acceptance` lists with complete expected objects for every affected
case and control. It never upgrades old recordings, fills their omissions or
reinterprets a version 1 failure as a version 2 success. New reviewers must emit
version 2 directly. Version 2 rejects an `acceptance` field instead of silently
ignoring a model-supplied second source of expected values.
