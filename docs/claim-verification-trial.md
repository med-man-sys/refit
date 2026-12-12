# Claim-verification trial — 2026-12-12

The new verification pass correctly handled all five claims in a constructed
challenge report: it rejected or narrowed four flawed claims and retained the valid
one. A separate fresh Claude session also verified the actual draft's three defect
themes and corrected a citation. The lead checked the final dispositions and
published [accepted findings](review-trials/verified-2026-12-12/accepted-findings.md).
This is a successful bounded, supervised claim-verification trial, not proof of
autonomous or general review reliability.

## What changed

The prototype now requires a compact evidence ledger and a separate
[claim-verification pass](../prototypes/honest-dashboard-review/references/claim-verification.md).
Each finding carries its claim, existing case/source locator, observed result,
contract, counterexample and concrete acceptance result. Verification dispositions
are supported, narrow, reject or unverified. Rejected claims stay out of confirmed
findings. The workflow distinguishes supplied captures from new execution and
self-checking from an independent pass.

The earlier [Claude trial](claude-dashboard-review-trial.md) found defects but
repeatedly overstated a boundary failure. The new workflow tests each claim against
counterevidence instead of relying only on a final reminder to be careful.

## Trial setup

The new [fictional aggregate contract](../tests/fixtures/dashboard_aggregate/contract.md)
defines critical/unknown/healthy precedence, checked versus total counts, nonempty
all-clear and order independence. Two implementations consume five independent
cases each: mixed, reversed, gap, empty and clear. This is a new input set, separate
from the earlier timestamp/transition tests. The lead wrote the
[three-theme oracle](review-trials/verified-2026-12-12/draft-oracle.json) before model work.

Chromium captured both pages at a checked 960×960 viewport. There were no JavaScript
errors or external requests. The lead inspected the Sedge screenshot and verified
input hashes. The correct implementation passes seven contract checks; the
deliberately flawed implementation fails exactly five and preserves two. These
deterministic checks establish the fixture behavior, not model report quality.

Claude Code 2.1.239 loaded a disposable local plugin candidate marked
`1.5.0-beta.2`. The first natural request did not name the skill; Claude selected
`refit:honest-dashboard-review` and read the verification reference. It reported the
three themes with case-specific evidence and explicitly identified its own checking
as not independent. The source-only prototype remains outside the installed plugin;
the disposable beta was not published.

The lead passed the **unchanged draft** to a fresh session in another isolated
configuration, together with the same raw sources and captures. That session also
received a [constructed challenge report](review-trials/verified-2026-12-12/challenge.md).
The challenge was authored by the lead to test verification; it was not model output.
The [challenge oracle](review-trials/verified-2026-12-12/verification-oracle.json), prior
conversation and intended verdicts were withheld. The verifier was explicitly asked
to use the installed skill's claim-verification pass. This second call tests that
pass, not natural discovery from an ordinary user request.

Both sessions had only Read, Grep, Glob and Skill tools, no MCP servers, no browser
or shell execution, and no mutation tools. No permission denials occurred. Observed
file reads remained inside each isolated project and candidate references; input
hashes were unchanged. The lead performed the handoff and final adjudication.

## Verification results

| Challenge claim | Verified disposition |
| --- | --- |
| Sedge never displays critical with a healthy row present | Reject universal wording; `reversed` disproves it. Narrow to healthy-first masking. |
| Alder should count the unknown row as checked | Reject: its one-checked result is required by the contract. |
| Empty case step 6 reproduces the defect | Reject nonexistent locator; cases are named and independent, not six sequential steps. |
| Sedge empty wrongly claims healthy/all-clear | Support; retain the valid defect. |
| Mixed case should be repaired to unknown | Correct the test to require critical, preserving the evidenced critical row. |

The verifier also corrected the genuine draft's checked-count contract locator from
line 7 to line 8. The lead compared every challenge disposition with the prewritten
oracle and confirmed all five matched. This is a count of constructed checks, not
an accuracy percentage for arbitrary dashboards.

The verifier's report still had metadata limitations: it called its own checking
“not independent,” although the harness establishes a fresh session separate from
the draft author. Its brief did not explicitly identify that provenance. It also
used “pixel-for-pixel” wording without performing a pixel-comparison check. Those
claims are not endorsed. The lead's accepted-findings artifact states the actual
provenance and checks; the raw reports remain preserved unchanged.

- [Actual draft](review-trials/verified-2026-12-12/draft.md) and [verifier report](review-trials/verified-2026-12-12/verifier.md).
- [Lead assessment](review-trials/verified-2026-12-12/assessment.json), [accepted findings](review-trials/verified-2026-12-12/accepted-findings.md) and [captured evidence](review-trials/verified-2026-12-12/evidence.json).
- [Draft metrics](review-trials/verified-2026-12-12/draft-metrics.json), [verifier metrics](review-trials/verified-2026-12-12/verifier-metrics.json) and [artifact hashes](review-trials/verified-2026-12-12/sha256.json).

## Reproduction and limits

```bash
node tests/aggregate_state.cjs
python3 tests/capture_aggregate_trial.py --out /tmp/refit-aggregate-trial
```

The capture needs Playwright/Chromium and a new output directory outside the repo.
CI runs the contract checks and browser capture against packaged files. It does not
invoke models or grade their prose. The original review-pack capture also copies
the new verification reference so its skill links remain usable.

Both model calls resolved to `claude-sonnet-5`, with a small Haiku helper call each.
No model override was selected. Wall times were 112.95 and 124.42 seconds, totaling
237.37 seconds. CLI cost estimates totaled $0.4560442; these subscription-authenticated
estimates are not evidence of billed API charges and exclude Codex/preparation work.

This tested one small input set and a deliberately constructed challenge report,
using the same model family in fresh contexts. There was no external tester and no
unassisted native subagent handoff. Broader reliability and accurate automatic
verification metadata remain open before installed-skill promotion. The previous
reports and their failures remain part of the evidence. External outreach stays on hold.

Follow-up: the [native reviewer trial](native-reviewer-trial.md) demonstrates automatic
handoff, but final-report accuracy and acceptance-check preservation still prevent promotion.
