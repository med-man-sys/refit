# Claude Code dashboard-review trial — 2026-12-12

Claude Code automatically selected the candidate skill from a disposable plugin
installation and found all four predeclared defect themes in a new fictional case.
However, **both the initial report and a fresh retry overstated the stale-boundary
finding**. The candidate was not promoted into the installed plugin. Refit 1.4.0
remains unchanged; Honest Dashboard Review remains a source-only prototype.

Follow-up: a [separate claim-verification trial](claim-verification-trial.md) correctly
handled constructed overstatements and acceptance errors under lead coordination.
The results below remain the unchanged evidence for the earlier two attempts.

## Installation and natural selection

Two separate `CLAUDE_CONFIG_DIR` directories were used, each with a local marketplace
add and plugin install. Each candidate contained Refit's existing skills plus the
proposed `honest-dashboard-review` skill. Version `1.5.0-beta.1` was used only inside
these disposable installations; no beta was published. The normal user plugin
configuration was not used for installation.

The packaging adaptation changed the skill's prototype paragraph, adjusted its
relative honesty-reference link and removed the practice-demo section. Its review
instructions were otherwise unchanged for the first call. Exact tested versions:
[initial candidate](review-trials/claude-2026-12-12/skill-1.md) and
[revised candidate](review-trials/claude-2026-12-12/skill-2.md). These archived files
are evidence snapshots, not discoverable installed skills; their relative links
refer to the candidate plugin layout.

The [natural request](review-trials/claude-2026-12-12/prompt.txt) asked whether the
readings and health claims were trustworthy as data changed, with findings only. It
did not name a skill, suspected defect, expected count or intended answer. In both
calls, the runtime listed all three Refit skills and invoked
`Skill("refit:honest-dashboard-review")`. The calls used the installed marketplace
entry, without `--plugin-dir` or an explicit skill command.

The only model tools available were Read, Grep, Glob and Skill. MCP servers were
disabled. Both calls completed without permission denials, and before/after hashes
showed the project inputs unchanged. Observed file reads stayed within the isolated
project and candidate instructions/reference. The model inspected supplied browser
captures; it did not execute the renderer or launch a browser itself.

## New case and ground truth

The lead wrote the [oracle](review-trials/claude-2026-12-12/oracle.json) before either
call. The new [fictional input contract](../tests/fixtures/dashboard_transitions/contract.md)
defines an inclusive 90-second freshness boundary, finite numeric values, valid
nonfuture timestamps, cached measurements and persistence of a known critical
condition until a valid healthy measurement clears it.

Two implementations process the same seven-step sequence and a separate two-step
empty/invalid sequence. Chromium captured four pages, totaling 18 visible steps,
with no runtime errors or external requests. The actual viewport was checked at
960×960; full-page screenshots can be taller. The lead inspected the correct
sequence image. The reviewer received sources, contract, captured text/views and
screenshots, but no oracle, earlier report or lead assessment.

| Predeclared theme | Initial report | Revised-skill retry |
| --- | --- | --- |
| Failure discards cached value and known critical | Finding 1 | Finding 1 |
| Numeric strings/null become valid zero measurements | Findings 2 and 6 | Findings 2 and 6 |
| Future/unparseable timestamps earn fresh all-clear | Findings 3 and 4 | Findings 3 and 4 |
| Exactly 90 seconds is incorrectly classified fresh | Finding 5 | Finding 5 |

Both reports accepted the correct supplied states. Detection of all themes was
necessary but insufficient for promotion: reports must also describe their evidence
accurately and propose checks that preserve the contract.

## Report-quality failures and revision

The initial report generalized the exact-boundary failure into stale data never
being distinguished, referred to nonexistent step 6 in the two-step fixture, and
proposed a future-date acceptance check that could replace a retained critical with
unknown. Its invalid-timestamp finding omitted an explicit acceptance test.

The prototype received one final-check paragraph: bound titles and impact claims to
demonstrated inputs, verify cited steps/counts, and preserve known critical status
in proposed acceptance tests. A fresh session then received the identical natural
request and evidence through a new installation, without the first report or its
assessment. This retry was a **repeat on the same case**, not a second held-out case.

The retry removed the nonexistent-step claim and added the missing acceptance test.
However, its finding 5 title still asserted that the stale threshold was never
applied when critical was absent. The source explicitly marks a noncritical value
older than 90 seconds stale. The lead added a 91-second counterexample after the
reviews: **both implementations return stale and reject all-clear**. This directly
disproves the report's broad title while preserving its valid exact-90-second finding.

The retry's timestamp acceptance tests also omitted explicit retained-critical
assertions, despite preserving that requirement in the expected-behavior prose.
Its final scope sentence said no files outside `capture/` were read, although the
skill and bundled honesty reference were read. Project inspection stayed scoped;
that sentence needs qualification. The original report text is preserved with these
limitations, rather than silently edited into a passing result.

- [Initial report](review-trials/claude-2026-12-12/review-1.md) and [lead assessment](review-trials/claude-2026-12-12/assessment-1.json).
- [Retry report](review-trials/claude-2026-12-12/review-2.md) and [lead assessment](review-trials/claude-2026-12-12/assessment-2.json).
- [Initial metrics](review-trials/claude-2026-12-12/metrics-1.json), [retry metrics](review-trials/claude-2026-12-12/metrics-2.json), [capture](review-trials/claude-2026-12-12/evidence.json) and [artifact hashes](review-trials/claude-2026-12-12/sha256.json).
- Screenshots: [misleading sequence](review-trials/claude-2026-12-12/marsh-sequence.png), [correct sequence](review-trials/claude-2026-12-12/grove-sequence.png), [misleading empty case](review-trials/claude-2026-12-12/marsh-empty.png), [correct empty case](review-trials/claude-2026-12-12/grove-empty.png).

## Time, checks and decision

Claude Code 2.1.239 resolved both calls to `claude-sonnet-5`, with a small Haiku helper
call recorded for each. No model override was selected.

| Call | CLI wall time | CLI cost estimate |
| --- | --- | --- |
| Initial candidate | 132.94 seconds | $0.3060468 |
| Revised candidate, fresh session | 139.10 seconds | $0.3158790 |
| Total | 272.04 seconds | $0.6219258 |

These are subscription-authenticated CLI estimates, not evidence of billed API
charges. They exclude Codex preparation, assessment, browser captures and tests.
Each call had a $3 CLI estimate limit and a 420-second process timeout.

Reproduce the deterministic checks and capture from the repository root:

```bash
node tests/transition_state.cjs
python3 tests/capture_transition_trial.py --out /tmp/refit-transition-trial
```

The capture requires Playwright and Chromium and a new output directory outside the
repository. The correct implementation passes ten contract checks. The misleading
implementation fails exactly six checks and passes four, including the post-review
91-second counterexample. These checks and captures run against package files in CI;
CI does not invoke models or grade report quality.

The final-check instruction remains in the prototype as a documented attempt to
address observed failures, **not a demonstrated fix**. Promotion remains deferred
until a new evaluation demonstrates reliable claim verification and complete
acceptance tests. One model, one initial held-out case and one repeat cannot
establish general accuracy, a causal improvement from the instruction change, or
production readiness. This was not an external tester study. Outreach remains on hold.
