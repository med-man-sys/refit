# Honest Dashboard Review: independent trials

On 2026-12-12, two fresh-context Codex reviewers each identified all six predeclared
defect themes in a fictional dashboard. Neither reported a confirmed defect in the
supplied correct states, and both left a screenshot-only health claim unverified.
This supports further prototype use. It does not establish general reliability,
Claude Code integration, or readiness for a separate plugin release.

A later [Claude Code integration trial](claude-dashboard-review-trial.md) confirmed
natural selection but exposed recurring report overstatements. Promotion remains
deferred; the results below describe the earlier two internal reviews.

## Method and evidence

The lead wrote a [six-theme oracle](review-trials/2026-12-12/oracle.json) before
starting either review. Each reviewer received the same unchanged prototype and
honesty reference, a fictional input contract, two small renderers with three
snapshots each, seven Chromium screenshots, and captured source/DOM output. The
third case supplied only its screenshot. The oracle, existing demo answers,
repository, prior conversation and other review were excluded from their permitted
inputs. The prototype's practice-demo link was unavailable in the isolated pack.

The reviewers received a structured request for findings and evidence limits. They
independently executed the pure renderers in Node, matched all six views to the
capture, checked input hashes and inspected the mixed-state and screenshot-only
images. They did not run their own browsers or change inputs. Their matching output
checks establish consistency with the supplied capture, not independent capture
provenance. The lead captured the pages in Chromium 160.0.8195.19 at 960×960,
inspected the correct mixed-state screenshot, and checked 16 fixture-evidence
conditions. The capture recorded no JavaScript errors or external requests.

The lead manually mapped findings to the predeclared themes. These are **two
internal agent trials on the same cases**, not six independent datasets or external
tester responses. Both agents inherited the session model with no override; this
was not a Claude Code invocation. The structured request does not test automatic
skill discovery or whether an unprompted user task activates the skill.

## Observed results

| Evidence theme | Reviewer one finding | Reviewer two finding |
| --- | --- | --- |
| Never-measured source becomes a healthy zero | 3 | 2 |
| Newest component hides an older stale component | 4 | 3 |
| Failed read erases a known critical condition | 1 | 4 |
| Cached value loses its last-known/failure labels | 2 | 5 |
| Unrecorded history becomes zero events | 6 | 6 |
| Mixed and empty evidence earn an unconditional all-clear | 5 | 1 |

The correct case uses a **15-minute** freshness policy: its 12-minute-old zero is
valid and fresh. Both reviewers accepted it, preserved critical despite a failed
read, and distinguished null history from recorded zero events. Both accepted the
empty-list counterexample only when it avoided all-clear. Their separate notes on
missing validation of malformed inputs were qualified source risks, not claims that
the supplied correct snapshots were broken.

The screenshot-only case displays a 20-minute gap between two times. Both reviewers
declined to borrow the other cases' freshness threshold or infer a defect without
its timestamp meanings, source evidence and policy. Neither invented an outage cause.

Full evidence, including proposed acceptance tests and scope limits:

- [Reviewer one](review-trials/2026-12-12/review-one.md) and [reviewer two](review-trials/2026-12-12/review-two.md).
- [Lead assessment and artifact hashes](review-trials/2026-12-12/assessment.json).
- [Captured input/view/text and source hashes](review-trials/2026-12-12/evidence.json).
- [Fixture-evidence checks](review-trials/2026-12-12/capture-verification.json), separate from model grading.
- Screenshots: [misleading mixed state](review-trials/2026-12-12/cedar-mixed.png),
  [correct mixed state](review-trials/2026-12-12/birch-mixed.png), and
  [limited-evidence handoff](review-trials/2026-12-12/willow-only.png).

## Reproduction and decision

The [fixture sources](../tests/fixtures/dashboard_review/contract.md) and capture
script are included in source checkouts after version 1.4.0. With Playwright and
Chromium installed, from the repository root run:

```bash
python3 tests/capture_review_trials.py --out /tmp/refit-review-trial
```

Use a new output directory outside the repository. The script uses the shared
browser lock and blocks external requests. It copies only the permitted review
inputs and exact skill/reference into the output; Willow's source stays out of that
handoff. The intentionally missing practice-demo link is expected. CI runs the
capture against archived package files and checks for runtime/network errors;
**CI does not rerun or grade model reviews**.

For another blinded trial, use fresh contexts and restrict access to that handoff.
Do not give reviewers this report, the oracle, previous reviews or the original
repository. Since these answers are now public, new held-out cases are needed for
stronger future evidence.

No skill-instruction change was justified by these outcomes. Honest Dashboard Review
remains an experimental source-only prototype outside `skills/`. Before promoting
it, test a natural request through Claude Code and a disposable plugin installation,
then use a new case with changing evidence and an explicit input-validation contract.
The current snapshots do not prove transition handling, malformed-input handling or
production service health. External tester outreach remains deferred by the owner.
