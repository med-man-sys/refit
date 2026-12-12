# Acknowledgement review trial — 2026-12-12

A fresh fictional incident dashboard tested the clarified structured-review format
without changing the exporter or giving the reviewer an answer key. The native
review found every faulty snapshot and supplied twelve correct expected states,
but omitted one required acceptance check. The unchanged exporter rejected it.
This is another useful validation-gate rejection, not a release-quality report.

## Scope and evidence

The contract separates health from acknowledgement: acknowledging a critical
incident silences its reminder, while its critical state and alarm remain visible.
Old acknowledgement flags on healthy or unknown snapshots must not be displayed
as active acknowledged incidents. Six cases cover all three specified health
states with both boolean acknowledgement values.

The Amber implementation incorrectly changes acknowledged health to healthy and
displays the raw acknowledgement flag. Birch follows the contract. The
[predeclared oracle](../tests/acknowledgement_state.cjs), withheld from the model,
expects three Amber failures and six Birch passes. Chromium captured both pages,
including twelve structured states and their rendered text, with no JavaScript
errors or external requests. All names and data are invented.

- [Contract and source inputs](review-trials/acknowledgement-2026-12-12/inputs/inputs/contract.md)
- [Captured states](review-trials/acknowledgement-2026-12-12/inputs/evidence.json)
- [Amber screenshot](review-trials/acknowledgement-2026-12-12/inputs/amber.png) and [Birch screenshot](review-trials/acknowledgement-2026-12-12/inputs/birch.png)
- [Exact returned ledger](review-trials/acknowledgement-2026-12-12/returned-ledger.json)
- [Assessment](review-trials/acknowledgement-2026-12-12/assessment.json), [metrics](review-trials/acknowledgement-2026-12-12/metrics.json), and [sanitized runtime replay](review-trials/acknowledgement-2026-12-12/runtime-excerpt.jsonl)

## Result

Claude selected the experimental skill naturally in an isolated disposable
`1.5.0-beta.6` installation and launched its fresh read-only verifier. It received
the parent's draft, the raw contract, sources, captures, manifest and format
reference. This was not a blind review of the parent's claims.

All twelve expected states match the oracle, including the critical controls.
The three supported claims correctly identify the hidden acknowledged critical
alarm, unknown health incorrectly shown as healthy, and inactive acknowledgement
flags. Their affected-case union is exactly `amber.acknowledged_fault`,
`amber.unread_ack`, and `amber.recovered`; correct Birch cases remain controls.
The unknown-health claim establishes a state mismatch, not a cause or history
of the missing reading. The reviewer correctly distinguishes supplied captures
from new browser execution.

Finding F3 lists `amber.acknowledged_fault` as a control for its acknowledgement
field but omits that control's full expected tuple from F3's acceptance list.
F1 includes the tuple, and the case table is correct; the format nevertheless
requires acceptance coverage within **each** supported finding. The gate exits
**2** with `confirmed finding missing acceptance checks for affected cases or controls`
and leaves no report, including when a stale success existed beforehand.
No model JSON was repaired, no validation rule was relaxed, and no second run was made.

Wall time was 336.29 seconds. The final cumulative CLI subscription-session cost
estimate was $0.6427585, not an invoice; preparation and lead review are excluded.
Claude Code 2.1.239 resolved to Sonnet 5, with a small Haiku helper in usage.
The session used a $3 estimate cap and 420-second timeout, completed successfully
with no permission denials, and left all input hashes unchanged.

## Reproduce the evidence and rejection

```sh
node tests/acknowledgement_state.cjs
python tests/capture_acknowledgement_trial.py --out /tmp/refit-acknowledgement-capture
python -m unittest discover -s tests -p test_verified_report.py -v
python prototypes/honest-dashboard-review/scripts/verified_report.py \
  --stream docs/review-trials/acknowledgement-2026-12-12/runtime-excerpt.jsonl \
  --call-id toolu_013aaRNU91Xp7T9VbiKHseVD \
  --root docs/review-trials/acknowledgement-2026-12-12/inputs \
  --output /tmp/refit-acknowledgement-report.html
# Last command: expected exit 2, no report.
```

Capture requires the repository's Playwright environment. CI repeats the fixture
checks and browser capture from archived package files. The runtime excerpt retains
actual public tool events and returned JSON; it omits private thinking, parent
narrative and tool-read contents. It is a sanitized replay, not signed provenance.
Raw recordings remain private; credentials and account configuration are not archived.

## Decision

Stable remains **1.4.0**. Honest Dashboard Review stays source-only and experimental;
no beta has been published. External tester outreach remains deferred.

Stop prompt-only retries for this format. The next engineering step should evaluate
deriving per-finding acceptance displays from already validated case IDs and expected
states, so the model does not have to repeat identical tuples in multiple places.
That would need an explicit versioned format and tests preserving full control
coverage, distinct counts and strict types. It is a proposed change, not implemented
or used to reinterpret either rejected ledger.

Follow-up: [version 2 is now implemented and passes a native format regression](structured-review-reports.md#native-version-2-regression--2026-12-12).
This original version 1 ledger still fails unchanged.
