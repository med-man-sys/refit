# Forms, dialogs and status evidence

These six small pages use fictional data and no external services. Each pair contains an intentionally
broken `before.html` and corrected `after.html`. They extend the greenhouse demonstration; none is a
replacement for the real dashboard design in the main README.

| Pair | Initial visual lint | Separate behavior or truth assertions |
| --- | --- | --- |
| [Form before](form/before.html) / [after](form/after.html) | Before: unnamed field at every width and horizontal overflow at phone width. After: no reported problems. | Programmatic label, invalid-input rejection, visible associated error, focus, preserved input and recovery with a valid fictional address. |
| [Dialog before](dialog/before.html) / [after](dialog/after.html) | Both closed initial states pass. | Initial focus, forward/reverse Tab containment, background inertness, Escape and focus return. |
| [Status before](status/before.html) / [after](status/after.html) | Both pass despite the baseline's false healthy claims. | Valid zero, stale labeling/age, failed versus never-measured readings, retained critical status, unrecorded history and honest totals. |

The dialog checks follow the [W3C modal-dialog interaction pattern](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/).
The corrected example uses native `<dialog>` with focus wrapping and return behavior. The status example
uses a **fixture-specific** ten-minute freshness threshold and a fixed snapshot on 2030-01-15. Its shared
[input data](status/sample-data.js) is the authority for both pages, not the computer's current clock.

## Run the suite

Use the current repository checkout; these examples were added after the 1.4.0 release ZIP.
From the repository root, with the environment in the [first-run guide](../../docs/first-run.md):

```bash
node tests/pattern_state.cjs
.venv/bin/python tests/browser_patterns.py --out /tmp/refit-patterns-trial
```

The output folder must be new. The browser suite runs the public CLI on all six pages, then exercises
their behavior at 1366×768, 960×960 and 390×844. It succeeds only when the broken pages fail the exact
expected behavior assertions and the corrected pages pass. A CLI harness error never counts as a
successful negative test. No page error or external request is allowed in either version.

Outputs include standalone HTML reports, initial screenshots/lint JSON, interaction screenshots and
`evidence.json` containing observed checks and fixture file hashes. CI runs the browser suite against
files extracted from `git archive`; it also runs the state-contract checks in the script jobs.

## What this proves, and what it does not

Visual lint inspects the initial rendered state. It does not open the dialog, submit the form or know
what a sensor value means. Passing the dialog/status baselines deliberately demonstrates that boundary.
The separate browser assertions inspect those interactions and compare displayed status with the
fictional input contract. Interaction screenshots are available for human inspection; they are not
claimed to be full visual-lint coverage of every dynamic state.

These examples do not establish screen-reader compatibility, every browser/OS combination, real-service
reliability or a general accessibility certification. The form only validates a local preview; it never
creates an account or saves submitted data. The status mapping is an example, not a universal monitoring
policy. Empty, invalid and future-dated inputs have additional deterministic state checks.

Local verification on 2026-12-12: 19 state-contract checks passed; all 66 corrected browser assertions
passed across the nine page/viewport combinations. The corresponding broken versions failed exactly
57 targeted assertions, while nine preserved checks passed. All 18 initial screenshot/lint runs had
their expected outcomes. Corrected phone screenshots and the open desktop dialog were visually inspected.

The [Honest Dashboard Review prototype](../../prototypes/honest-dashboard-review/SKILL.md) uses this
evidence discipline. It remains outside the installed `skills/` directory and is not a separate release.
