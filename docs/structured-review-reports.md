# Structured dashboard review reports

The experimental dashboard-review workflow now has a Python exporter that builds
an HTML report directly from the structured result of a completed reviewer tool
call. It does not use a new parent-written summary as the final report.

Version 2 stores each expected state once in its case and generates each finding's
acceptance checks from the union of its affected case IDs and controls. The native
ledger is not edited. Version 1 remains supported with its original explicit
acceptance-list checks; old failed recordings are never converted or repaired.

This addresses the concrete failures in the [native handoff trial](native-reviewer-trial.md):
a wrong case count, dropped acceptance checks, and a false claim that the reviewer
had not seen the draft. The exporter derives distinct confirmed case IDs, requires
complete acceptance results for affected cases and controls, and reports the actual
returned reviewer identifier and successful Read paths from matched tool events.
The report always says the reviewer received the parent's delegation prompt.

## What is checked

- The selected agent call has a unique successful result in a completed session,
  matches the expected reviewer role, and does not resume/fork another context.
  For a background reviewer, its final child JSON must precede a matching completed
  task notification and successful session result; a launch acknowledgement is not
  accepted as a finished review.
- The result is a single strict JSON ledger, with no duplicate keys, unknown fields,
  narrative substitute, or model-supplied totals/provenance.
- Every referenced artifact remains under the evidence root and matches its hash.
  Source lines and JSON pointers must exist. Input and observed values are read
  directly from the hash-bound artifact, not copied from the model's summary.
- A confirmed finding references mismatching cases and counterexamples/controls.
  In version 2 every distinct referenced case automatically receives an acceptance
  check with its complete reviewed expected state. An explicit `acceptance` field
  is rejected, preventing a second, potentially conflicting copy. Version 1 still
  requires its explicit checks to cover every affected case and control.
  Rejected/unverified claims stay separate and never enter confirmed totals.
- Counts use distinct case IDs even when findings overlap. JSON types stay distinct:
  `false` cannot substitute for numeric `0` in an acceptance result.
- Only matched successful reviewer Read events enter the read-path list. Parent
  narrative and thinking blocks are ignored. Failed, missing, duplicate or resumed
  handoffs cannot produce a valid report.
- Untrusted report text is escaped, active content is blocked, and the exporter
  cannot overwrite the recording or an artifact under the evidence root. A failed
  rerun removes the previous output so an old successful report cannot survive.

The [format reference](../prototypes/honest-dashboard-review/references/structured-report.md)
defines the ledger and the [exporter](../prototypes/honest-dashboard-review/scripts/verified_report.py)
implements these checks using only Python's standard library. It is part of the
source-only prototype, not the stable 1.4.0 installed plugin.

## Limits

Validation is structural and evidential, not semantic certification. A reviewer can
still supply a wrong expected state or an overbroad claim; the exporter cannot infer
arbitrary contract semantics from prose. It checks acceptance against the reviewed
expected state, not against an independent implementation of every contract. The
recording itself is trusted local input, not a signed proof of origin. A successful
Read event does not prove the reviewer understood every line or inspected the entire
file. Supplied captures do not establish new browser execution or pixel comparison.

Both versions support source-backed structured captured states. Screenshot-only or
missing-source cases remain unassessed instead of inventing JSON observations. Raw
recordings can contain owner data and private model content: keep them private.
Generated reports can still contain owner inputs and paths; share only when authorized.

## Regression example

The committed ledger is a lead-authored regression fixture based on the known
fictional membership cases. Its recording is explicitly constructed, not attributed
to a live model. It produces three confirmed themes affecting four distinct cases
across twelve listed implementation/case pairs, with a rejected claim kept separate.

```sh
python -m unittest discover -s tests -p test_verified_report.py -v
python tests/build_verified_report_fixture.py --out /tmp/refit-structured-example
python tests/browser_verified_report.py --out /tmp/refit-structured-browser-example
python tests/browser_verified_report.py --out /tmp/refit-structured-browser-v1 --schema-version 1
```

The constructed example defaults to version 2; `--schema-version 1` exercises the
original format. These are labeled synthetic recordings, not edited model results.
The browser command needs the repository's Playwright setup. It checks desktop
1280×900 and phone 390×844, case counts, recorded reviewer identity, retained controls,
no horizontal overflow, no JavaScript errors and no external requests. The lead
inspected the phone capture. Hosted CI repeats the browser check from archived files.
The existing two native trial recordings were separately rejected as prose-only
results; their original files remain unchanged.

## Live structured integration trial — 2026-12-12

One fresh isolated Claude Code session used a disposable `1.5.0-beta.5` candidate
and the same fictional membership inputs. This tests a different output mechanism
on a known scenario; it is not unseen validation or a reliability estimate. The
[prompt](review-trials/structured-2026-12-12/prompt.txt) explicitly requests the
structured workflow and supplies an artifact manifest. The normal installed plugin,
original dashboard and services remain untouched.

Claude selected the review skill and launched the read-only verifier. The runtime
moved the reviewer into the background despite a foreground request. This exposed a
missing completion path in the initial exporter. The adapter now binds the returned
agent ID, tool-call ID, final forwarded child JSON and completed task notification.
Regression tests reject pending, failed or mismatched notifications and substitution
of the parent's text for the child result. No model rerun was needed for this adapter
change: it reads the same completed recording.

The reviewer returned [strict JSON](review-trials/structured-2026-12-12/returned-ledger.json)
with twelve expected states, all matching the known contract oracle. All affected
cases and controls had full acceptance checks. However, it included the passing
`flint.active_alarm` control among affected defect cases, and placed the positive
Moss conformance claim in the format's defect-only findings list. Those claims are
incompatible with the declared case classifications. The exporter correctly exits
**2**, reports **“confirmed defect references a matching case”**, and creates **no
report**. It does not repair or reinterpret the model ledger to make it pass.

This is a successful rejection by the new validation gate, not a successful valid
native report. The [assessment](review-trials/structured-2026-12-12/assessment.json)
preserves both the improved acceptance coverage and the remaining classification
failure. A small format clarification now explicitly separates passing controls and
positive case matches from affected defects. A subsequent
[fresh acknowledgement trial](acknowledgement-review-trial.md) uses the clarification
and gets case classifications right, but omits one per-finding control acceptance
check. The unchanged gate rejects that result too; the clarification does not
establish a reliable end-to-end workflow.

The [public runtime excerpt](review-trials/structured-2026-12-12/runtime-excerpt.jsonl)
contains the actual call, child JSON, matched read/completion events and the original
recording hash. Thinking, parent narrative, read contents and launch prose are
omitted. It is an inspectable sanitized replay, not the full private stream or a
signed attestation. The original stream remains in the private evidence archive;
account configuration is excluded. Replay the observed rejection:

```sh
python prototypes/honest-dashboard-review/scripts/verified_report.py \
  --stream docs/review-trials/structured-2026-12-12/runtime-excerpt.jsonl \
  --call-id toolu_0166yJsDgL7kpDtQGSjHVjJG \
  --root docs/review-trials/structured-2026-12-12/inputs \
  --output /tmp/refit-structured-live-report.html
# Expected: exit 2; no report is published.
```

Claude Code 2.1.239 resolved to `claude-sonnet-5`, with a small Haiku helper listed in
usage. Wall time was 290.80 seconds; the final cumulative CLI cost estimate was
$0.5906878. Multiple result events are not summed. This subscription-session estimate
is not an invoice and excludes preparation, capture, export and lead review. The
call used a $3 CLI estimate cap and 420-second timeout. It completed with no permission
denials and unchanged input hashes. [Metrics](review-trials/structured-2026-12-12/metrics.json).

That version 1 result remains rejected. The version 2 follow-up below produces a
valid scoped native report. Stable remains **1.4.0**, no beta is published, and
external tester outreach is deferred. Public fixtures contain only made-up data.

## Native version 2 regression — 2026-12-12

One new isolated Claude session used a disposable `1.5.0-beta.7` installation and
the known fictional acknowledgement fixture. It received the sources, contract and
existing captures, without the oracle or previous conclusions. This tests a code
and format change on a known problem; it is not an unseen-case reliability study
or a prompt-only retry. The parent selected the skill naturally and delegated to
the fresh read-only verifier, which received the parent's draft.

The [exact returned version 2 ledger](review-trials/format-v2-2026-12-12/returned-ledger.json)
passes validation without editing. Its nine listed expected states all match the
predeclared oracle. Two source-supported findings affect exactly the three faulty
Amber cases. The exporter generates seven acceptance checks for the first finding
and four for the second, retaining all their referenced controls and complete
expected states. This includes the critical and acknowledged-critical controls.
Shared cases do not inflate the three-case defect total.

The model did not list `birch.ringing`, `birch.unread` or `birch.clear`. They are
passing cases in the twelve-case fixture, but this report makes a **nine-case**
coverage claim. A valid scoped report is not proof that every supplied case was
reviewed. The exporter cannot detect an omitted defect or infer an arbitrary
contract's correct expected state; source/oracle review remains necessary.

- [Generated report](review-trials/format-v2-2026-12-12/report.html)
- [Assessment](review-trials/format-v2-2026-12-12/assessment.json) and [runtime metrics](review-trials/format-v2-2026-12-12/metrics.json)
- [Sanitized runtime replay](review-trials/format-v2-2026-12-12/runtime-excerpt.jsonl) and [tested format](review-trials/format-v2-2026-12-12/tested-structured-format.md)

The report replays the actual public tool events and JSON result, with private
thinking, parent narrative and read contents excluded. Its recording hash identifies
the sanitized excerpt; the original private-stream hash is retained in the excerpt's
metadata. Neither is a signed attestation. The full original recording and its
exported report remain in the private evidence archive, without credentials or
account configuration.

```sh
python prototypes/honest-dashboard-review/scripts/verified_report.py \
  --stream docs/review-trials/format-v2-2026-12-12/runtime-excerpt.jsonl \
  --call-id toolu_012LWMahZ7J2eXSSsPDbr3Cu \
  --root docs/review-trials/format-v2-2026-12-12/inputs \
  --output /tmp/refit-native-v2-report.html
python tests/browser_verified_report.py --native --out /tmp/refit-native-v2-browser
```

Desktop 1280×900 and phone 390×844 rendering checks cover counts, reviewer identity,
critical controls, generated acceptance labels, no horizontal overflow, no JavaScript
errors and no external requests. CI replays this report from archived package files;
it does not call a model. Earlier version 1 rejection tests continue to pass.

The native run completed in 326.38 seconds with unchanged input hashes and no
permission denials. Claude Code 2.1.239 resolved to Sonnet 5, with a small Haiku
helper in usage. The final cumulative CLI estimate was $0.5830356 under a $3 cap
and 420-second timeout. This is a subscription-session estimate, not an invoice;
preparation, export and lead review are excluded.

The format integration gate is met. The skill remains experimental and source-only;
stable stays 1.4.0 and tester outreach stays deferred.
