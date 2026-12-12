# Supervised one-upgrade trial — 2026-12-12

Refit completed an audit, one scoped keyboard repair, independent review, an exact-commit gate,
installation and rollback on disposable copies of the actual dashboard layout with fictional data.
The original dashboard and its services were untouched. Detailed owner-system reports remain local;
this page contains only the aggregate result.

This was a supervised mixed-engine trial. Codex led the work, independently audited accessibility and
data truth, challenged the selected finding and reviewed the patch. Authenticated Claude Code performed
the logic/performance audit and implemented the selected correction. It was not an autonomous
Claude-only run, an external user study or an accessibility certification.

## Change and evidence

The search box consumed Tab and Shift+Tab while suggestions were open. The repair leaves suggestion
selection on the arrow keys and restores native Tab focus movement. Its existing hint was changed
from “tab or down” to “down to search.” Three source lines changed; no layout redesign was needed.

| Check | Observed result |
| --- | --- |
| Baseline at 1920×1080, 1366×768 and 960×960 | Five selected assertions fail at each size; six preserved-behavior assertions pass |
| Repaired page at the same sizes | All 33 assertions pass |
| Focus and blur | Forward Tab reaches submit; reverse Tab reaches the preceding visible enabled control; suggestions close and query stays intact |
| Preserved behavior | Arrow navigation, local-first web selection, Enter execution and Escape dismissal pass |
| Runtime isolation | No page JavaScript errors or external requests in the acceptance run |
| Independent patch review | No findings; approval conditional on the lead gate, which then passed |
| Exact-commit gate | Keyboard and screenshot checks pass on a clean committed worktree |
| Disposable LIVE install | Installs the tested commit; all 33 assertions pass again; live screenshot inspected |
| Rollback | Restores the baseline commit and identical source SHA-256; original failing assertions return |

The screenshot gate deliberately retained pre-existing overlap, clipping and unproven-contrast findings
as warnings. It did not certify the whole dashboard as clean. The lead inspected all three screenshot
sizes. The tested repair remains in disposable DEV; disposable LIVE was left at its restored baseline.

## Model time and usage

Claude Code 2.1.239 reported the following for the two successful calls. The CLI resolved the main
model to `claude-opus-5`; audit metadata also records a small Haiku helper call.

| Role | Measured CLI wall time | CLI-reported cost estimate |
| --- | --- | --- |
| Logic/performance audit | 265.89 seconds | $1.7520 |
| Implementation in the resumed session | 66.59 seconds | $1.1946 |
| Total for these calls | 332.48 seconds | $2.9466 |

These are CLI-reported estimates on a subscription-authenticated session, not evidence of a billed API
charge. They exclude Codex work, preparation, review, browser tests and waiting for the account reset.
An earlier call was rejected before model work; it reported zero tokens and zero cost. Results from
one small repair do not establish a general project price or success rate.

## Scope limits and remaining work

The lead wrote the acceptance tests and committed the implementer's changes; Claude had no shell or
browser tools. The implementer correctly reported its acceptance as unverified until the lead ran the
gate. The minimal behavior change reused existing screenshots instead of commissioning a design panel
or visual mockup. This exercises the build/review/gate/install/recovery path, not every full-depth phase.

Deferred audit candidates include explicit field labels, announced deck selection, stale-status
indicators, and whether Escape should preserve a typed query. A timeout argument in the mocked transport
was classified as a demo limitation, not evidence of a broken production network. These candidates
need their own scope and evidence before implementation.

The next useful evidence is first-run feedback from 3–5 external testers. No external feedback has
been collected, and nobody was contacted as part of this trial.
