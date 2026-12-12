# Development and experimental work

The installed plugin contains `refit` and `refit-check`. Prototype results below
are internal evaluations, not external tester acceptance. See [CONTRIBUTING](../CONTRIBUTING.md).

## Checks


```bash
python3 -m unittest discover -s tests -v
python3 skills/refit/scripts/check_result.py --self-test
node demo/after/tests/test_logic.js
node tests/pattern_state.cjs
node tests/transition_state.cjs
node tests/aggregate_state.cjs
# With Playwright and Chromium installed:
python3 tests/browser_smoke.py
python3 tests/browser_patterns.py --out /tmp/refit-patterns-trial
python3 tests/capture_review_trials.py --out /tmp/refit-review-trial
python3 tests/capture_transition_trial.py --out /tmp/refit-transition-trial
python3 tests/capture_aggregate_trial.py --out /tmp/refit-aggregate-trial
node tests/membership_state.cjs
python3 tests/capture_membership_trial.py --out /tmp/refit-membership-trial
python3 tests/browser_verified_report.py --out /tmp/refit-verified-report
```

CI exercises script regressions on Python 3.9 and 3.14, plus real Chromium fixtures at desktop,
tablet and phone widths. Browser checks follow the [Playwright CI setup](https://playwright.dev/python/docs/ci).

The [form, dialog and status pairs](../demo/patterns/README.md) show which defects visual lint catches
and which need separate behavior or data-truth checks. They use only fictional data. These fixtures are included in the 1.4.1 source archive; the prototype is not an installed skill.

An experimental [Honest Dashboard Review prototype](../prototypes/honest-dashboard-review/SKILL.md)
traces dashboard claims back to their inputs. It remains outside the installed skills directory.
Two [independent internal reviews](dashboard-review-trials.md) found all six planted defect
themes while respecting correct and unverified cases. A later [Claude Code trial](claude-dashboard-review-trial.md)
confirmed natural selection from a disposable plugin install, but both reports overstated a finding.
A newer [claim-verification trial](claim-verification-trial.md) correctly handled five
constructed challenge claims using a separate reviewer and lead adjudication. The prototype now
includes that verification pass. A subsequent [native handoff trial](native-reviewer-trial.md)
confirms Claude can launch a fresh read-only verifier itself, but final summaries still omit acceptance
checks and can misstate what the verifier saw. Promotion remains deferred; no beta was published.
These bounded trials are not general reliability measurements.

The [structured report exporter](structured-review-reports.md) now derives counts and reviewer
metadata from bound evidence and recorded tool events. It requires complete acceptance checks and
rejects contradictory case classifications. The constructed regression example renders correctly;
the first live structured ledger was correctly rejected. A fresh
[acknowledgement trial](acknowledgement-review-trial.md) finds every planted defect and
gets all twelve expected states right, but still omits one control acceptance check;
the unchanged gate blocks that version 1 export. Format 2 now derives acceptance checks
from case references. Its [native regression](structured-review-reports.md#native-version-2-regression--2026-12-12)
produces a valid report for nine listed cases, including all three faulty snapshots.
The historical rejections remain unchanged. This remains a source-only experiment.


Also run the acknowledgement and recorded-report checks:

```bash
node tests/acknowledgement_state.cjs
python3 tests/capture_acknowledgement_trial.py --out /tmp/refit-acknowledgement-trial
python3 tests/browser_verified_report.py --native --out /tmp/refit-native-report
python3 tests/browser_verified_report.py --schema-version 1 --out /tmp/refit-legacy-report
```
