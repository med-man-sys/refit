# Native reviewer handoff trial — 2026-12-12

Claude launched a fresh read-only verifier through its own agent tool, with no manual
transfer of the draft between model sessions. The first verifier correctly checked
three defect themes, but the parent introduced an incorrect case count in its final
report. A successful child review alone is insufficient evidence for the final answer.

## Evidence and scope

The new [fictional membership contract](../tests/fixtures/dashboard_membership/contract.md)
separates disabled inventory from participating monitors. It defines critical
precedence, unknown versus checked counts, and empty-set behavior. The lead wrote
[the oracle](review-trials/native-2026-12-12/oracle.json) before running Claude and
withheld it from both parent and child.

Chromium captured Flint and Moss across six independent cases each at 960×960.
Input hashes match; no external browser requests or JavaScript errors occurred.
The lead inspected the fictional Flint capture. Moss matches all six expected full
states. Flint fails four cases across three defect themes: `parked_alarm`, `unread`,
`parked_only`, and `empty`; it preserves `active_alarm` and `clear`. A separate Node
check verifies the six row-order reversals for each implementation. Those reversal
executions were not supplied to Claude, which correctly leaves them untested within
its own input set.

Both attempts use a natural request that does not name the skill, a new isolated
Claude configuration and a local marketplace installation. The only tools made
available are Read, Grep, Glob, Skill and native agent delegation; MCP servers are
disabled. The plugin reviewer permits only Read, Grep and Glob and does not override
the parent model. No original dashboard, normal plugin setup or running service is
part of the trial. Captures are supplied artifacts: neither model role reruns a
browser or computes pixel differences.

The reviewer uses a separate context from its draft author, following Claude Code's
[documented subagent model](https://code.claude.com/docs/en/sub-agents). This is model
verification inside one session, not external human review or independence between
providers. The runtime initially advertises the delegation tool as `Task`; emitted
calls use `Agent`. Actual calls, returned identifiers and child tool events establish
the handoff, rather than the report's assertion alone.

## First attempt

Disposable candidate `1.5.0-beta.3` selected `refit:honest-dashboard-review` and
launched `refit:evidence-verifier`. The returned reviewer identifier is
`a1c4ac84ec1ada409`; child reads are associated with parent tool call
`toolu_01KqZaDREvKCM6XhZJDKUsLV`. The verifier independently read the inputs and both
screenshots, supported all three claims, and supplied the correct six-case table.
It recovered from the parent's missing `inputs/` path prefix without leaving scope.

The [parent's original final report](review-trials/native-2026-12-12/first-review.md)
then said Flint failed **three of six** cases, although the verifier's table and the
parent's own findings show **four of six**. It also omitted concrete acceptance
checks and the returned reviewer identifier. The headline about trusting Moss is
broader than the six supplied cases justify. The original report is preserved; the
lead does not silently replace it with an edited model output.

The [verifier report](review-trials/native-2026-12-12/first-verifier.md),
[delegation request and returned metadata](review-trials/native-2026-12-12/first-handoff.json),
[tested instructions](review-trials/native-2026-12-12/first-tested-verification-reference.md)
and [sanitized runtime evidence](review-trials/native-2026-12-12/first-metrics.json)
allow the native handoff and its limitations to be inspected separately.

## Focused correction and repeat

The claim-verification reference now asks the parent to preserve the corrected
ledger, derive counts from distinct failing case IDs, retain acceptance checks and
scope trust conclusions to checked inputs. The read-only companion explicitly
returns report-ready evidence and acceptance tests, including preservation of valid
critical conditions. These changes address the observed final-summary failure.

A fresh candidate `1.5.0-beta.4` repeats the same natural request and fictional inputs.
It receives neither the first report nor the oracle. This is a targeted regression
trial after an observed failure, not another unseen scenario or a reliability rate.

The retry again selected the skill and launched a fresh verifier. Its returned
identifier is `a390bac3b3f9575d7`, linked to tool call
`toolu_01NVyZE9afBuj5pAT7Hezrf9`. The verifier read the contract, sources and captured
JSON; its seven Read calls do **not** include the screenshots. Its report accurately
lists the files it reviewed and distinguishes a static row-order inference from an
executed test. It confirms four failing Flint cases and no failing Moss cases in
the supplied set, and identifies the interaction between the two empty-set defects.

The [retry final report](review-trials/native-2026-12-12/retry-review.md) correctly
counts four failing cases and scopes Moss's result to six cases. However, it says
the verifier worked **“without seeing my conclusions in advance”**. The preserved
[handoff](review-trials/native-2026-12-12/retry-handoff.json) explicitly includes the
parent's three conclusions and overall result. Separate context is genuine; blind
review of an unknown conclusion is not. Verification intentionally receives the
draft, so the report must not describe that workflow as blind.

The final report also drops the concrete acceptance checks again and adds “ever
monitored” to the empty-case title, although the snapshot contains no monitoring
history. These are failures of the final report, despite correct defect detection
and a useful child review. The retry does not establish that the instruction change
made final reporting reliable. The [verifier report](review-trials/native-2026-12-12/retry-verifier.md)
and [runtime evidence](review-trials/native-2026-12-12/retry-metrics.json) are preserved
separately from the [lead-adjudicated findings](review-trials/native-2026-12-12/accepted-findings.md).

## Outcome and decision

| Check | First attempt | Focused repeat |
| --- | --- | --- |
| Natural skill selection | Pass | Pass |
| Native fresh reviewer actually ran | Pass | Pass |
| All three defect themes found | Pass | Pass |
| Final count: four distinct failing cases | Fail: says three | Pass |
| Supplied captures distinguished from new execution | Pass | Pass |
| Accurate description of reviewer exposure | Separate role stated; ID omitted | Fail: falsely says conclusions unseen; ID omitted |
| Concrete acceptance checks retained in final | Fail | Fail |
| Read-only inputs preserved | Pass | Pass |

Both calls used Claude Code 2.1.239 and resolved to `claude-sonnet-5`, with a small
Haiku helper listed in runtime usage. The first took 228.58 seconds with a CLI cost
estimate of $0.4818277; the repeat took 215.22 seconds / $0.4076516. Combined:
443.80 seconds / $0.8894793. These are subscription-session CLI estimates, not
invoices; preparation, browser capture and lead review are excluded. Each call had
a $3 CLI estimate cap and a 420-second timeout. Both completed successfully with no
permission denials, unchanged input hashes, and observed file access inside the
permitted fixture/plugin paths. A successful process exit is not a successful
report-quality verdict.

The native handoff requirement is demonstrated. Accurate final provenance and
preservation of acceptance checks remain unmet, so **no beta is published and the
installed plugin remains 1.4.0**. The prototype and companion remain source-only.
Stop this bounded two-attempt experiment here; repeating prompt edits on the same
fixture is not independent evidence of reliability. If work resumes, prioritize a
structured final report assembled from verified case IDs, acceptance fields and
actual tool-result provenance, with deterministic consistency checks. Do not treat
another model-written summary as proof that the problem is fixed.

External tester outreach remains deferred at the owner's request. No invitations
were sent. Public screenshots and fixtures use only made-up data. Auth/config
folders and raw model streams are excluded from public evidence; private archives
retain the streams for audit without copying account configuration.

Reproduce the fixture checks without calling a model:

```sh
node tests/membership_state.cjs
python tests/capture_membership_trial.py --out /tmp/refit-membership-trial
```

The capture command requires the repository's documented Playwright setup. Hosted CI
runs both the contract checks and browser capture against archived package files.
