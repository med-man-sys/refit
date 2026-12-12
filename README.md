# Refit: audit a UI, then upgrade it without breaking it

Refit is a Claude Code plugin for improving a web page, dashboard or small web app that already works and must keep
working. Claude audits it with independent reviewers, proposes upgrades with mockups drawn from your own code, and
then builds the upgrades you approve **one at a time**. Each one goes through an implementer, an independent
reviewer, a fixer, and a test gate that Claude runs and checks itself before anything reaches your live copy. Every
role can also be done by hand. Other-model and local-model execution is experimental (see the limits below).

It was developed on a real project: a dashboard of about 2,000 lines that went through a 57-finding audit and was then
upgraded one step at a time this way. The pictures below show that dashboard after 16 of its 17 planned upgrades. The
layout and behaviour are the real ones; the names, places, numbers and links on them have been changed to made-up
values.

![The dashboard's main deck: a triage plate listing one production container down and one failed nightly job, with a link to the panel for each; system gauges, history traces, weather, local services with their probe results, nightly jobs and a production watch.](docs/dashboard-console.png)

![The operations deck: shell macros that copy on click, top processes by CPU and GPU memory, network link, a journal digest grouped by unit, and the machine's working rules.](docs/dashboard-ops.png)

## Start with a quick check

Refit includes **Refit Check**, a focused CLI and skill. It takes screenshots, runs visual lint,
and leaves your source alone. No model calls are made by the CLI.

The command below checks the **synthetic greenhouse test fixture**, not the real dashboard pictured above.
See the [test-demo comparison](demo/README.md) for its deliberately broken and corrected states.
After downloading or cloning this repository, run it from the root with Python 3.10 or newer:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install playwright==1.66.0
.venv/bin/python -m playwright install chromium
.venv/bin/python refit-check "file://$PWD/demo/after/index.html" --driver playwright --offline --strict --out /tmp/refit-check
```

Defaults cover 1366×768, 960×960 and 390×844. Results include PNGs, per-size JSON and a summary.
Version 1.4 also writes **`page-report.html`** (or `NAME-report.html` with `--name`): one offline file
with embedded screenshots, findings by viewport, suggested next steps and a separate manual-review checklist.
Open it directly in your browser. Reports remain local and can contain private page content; inspect before sharing.
Example reports using only the synthetic fixture are attached to the
[1.4 release](https://github.com/med-man-sys/refit/releases/tag/v1.4.0).
A [supervised trial](docs/supervised-trial.md) records a real keyboard repair, model usage, independent review and verified rollback.
Exit **0** means no configured hard failures, **1** means page defects, **2** means the harness
could not finish. Without `--strict`, inspect warnings too. Unsupported viewport sizes fail;
Firefox may clamp narrow windows, so use Playwright for phone widths. Inspect the pictures even
when lint passes: this is a heuristic, not an accessibility certification or a behaviour test.

First time here? Follow the [ten-minute trial](docs/first-run.md), including expected output,
where to find the screenshots, and a short feedback checklist.
Helping with the first external trial? See the [tester handoff](docs/tester-round.md).
For a quick demonstration, [watch the recorded walkthrough](https://github.com/med-man-sys/refit/releases/download/v1.3.0/refit-walkthrough.mp4)
or [download the interactive HTML](https://github.com/med-man-sys/refit/releases/download/v1.3.0/refit-walkthrough.html).
It shows executed checks of the synthetic fixture and its prepared corrections; it is not an automatic-repair demo.

In Claude Code, after installing the plugin below, ask:

> Use Refit Check on this local page. Report findings only.

Then choose the next step:

| Request | Result |
| --- | --- |
| Inspect | Screenshots, lint and focused findings; no source changes |
| Propose | Ranked improvements and acceptance criteria; stop at the proposal |
| Build | Approved upgrades, independent review and a test gate before each install |

See [scope and cost boundaries](skills/refit/references/quick-start.md).
The full workflow below is for changes that justify the review effort.

## What you get

- **The `refit-check` skill.** A focused inspection using the shared screenshot/lint harness.
- **The `refit` skill.** It teaches Claude the six phases (set up, audit, design, report, build loop, closure) and
  the rules that keep a long multi-agent build honest.
- **References:**

  | File | What it covers |
  | --- | --- |
  | `audit.md` | lenses, adversarial verification, severity |
  | `design.md` | design panel, the binding decisions document, mockups from real code |
  | `build-loop.md` | the per-upgrade loop, lead rulings, recovery after limits or slips |
  | `gate.md` | how to build and keep an honest test gate |
  | `honesty.md` | 13 rules for UIs that show live or uncertain data |
  | `guardrails.md` | safety rules for agents working on a real machine |
  | `cost.md` | lite, standard and full modes, with measured time and token figures |
  | `engines.md` | running roles on another model, a local model, or by hand; a Claude second opinion; recipes and set-up |
  | `manual.md` | Refit by hand: the six phases as a checklist, and the forms a person fills in |

- **Templates.** The binding decisions document, agent briefs (implement, review, fix, confirm), guardrails, a
  progress log, and an example `specs.json`.
- **Schemas.** The JSON each agent must return, so Claude can merge and judge results mechanically.
- **Scripts:**

  | Script | What it does |
  | --- | --- |
  | `refit_shots.py` + `refit_lint.js` | Headless screenshots at several sizes, plus an in-page lint: text size, real contrast against the colour behind the text, clipped, overlapping and off-window text, sideways scrolling, small targets, unnamed controls, missing alt text and JS errors. Runs on Playwright (Chromium) or Selenium (Firefox), can be made hermetic, and takes a lock so only one browser runs at a time. |
  | `render_brief.py` | Renders each agent's brief from your specs. An unknown placeholder is an error, so a typo never reaches an agent. |
  | `gate.sh` | Runs checks with pipeline failure detection and records the exact clean commit that passed. |
  | `install.sh` | Requires a matching gate receipt, fast-forwards LIVE to that tested commit, and prints recovery before any post-install hook. |
  | `run_role.py` | Runs one read-only role (auditor, sceptic, critic, reviewer, confirmer) headless, on Claude or on another model, or writes a fill-in form for a person. It checks the result before it keeps it. Read-only here means Claude Code's own permission rules, not a sandbox (see `engines.md`). |
  | `check_result.py` | Checks a result JSON against its schema and prints every problem with its path. It refuses a form that still holds a placeholder. |

- **A demo.** `demo/before.html`, a made-up dashboard with typical defects, and `demo/after/`, the same page after a
  lite Refit run, with its tests. The lint finds 11 kinds of defect on the first at the two sizes of the command
  below (12 with the Playwright driver, which also reports a missing image file), and none on the second.

## Example

A lite Refit run on the demo page: three auditors and a sceptic left 11 verified findings, and three upgrades were
built and installed one at a time. `demo/after/` holds its final page with its tests: 39 named assertions, and 121
deliberately wrong inputs that must fail them. The run's other files (report, briefs, decisions) are not in this
repository.

## Other models, local models, or by hand

Claude does every role by default. A role can instead run on another model through Claude Code (a local server or a
gateway that offers the Anthropic Messages API), or be done by a person from the same brief. The recipes are: all
Claude, local only, local work with an optional Claude second opinion, by hand, and mixed.

Running Claude Code on a model other than Claude is not supported by Anthropic. You do it at your own risk, and some
features do not work there (see `references/engines.md`).

Tested, in one small test: a review role on Claude found 9 findings in a 38-line test page. The same role on a local model
(Qwen3.6-35B-A3B on llama.cpp) gave no valid result in three attempts: the first ran out of context, and in the other
two the server's chat template raised an error part-way through. A whole Refit on a local model was not tried. The by-hand forms and their checker were tested. The gate uses no
model, so it protects your live copy the same way for every engine. See `references/engines.md` and
`references/manual.md`.

## Install

In Claude Code, add this repository as a plugin marketplace and install the plugin from it:

```text
/plugin marketplace add med-man-sys/refit
/plugin install refit@refit
```

From a download instead (for example GitHub's "Download ZIP"): unzip it, then add the unzipped folder by its path:

```text
/plugin marketplace add /path/to/refit
/plugin install refit@refit
```

Use a fresh extraction for this local install, before creating `.venv`, so the plugin cache does not copy your
Python environment along with the plugin.

The core scripts need Python 3.9 or newer, bash and git. The pinned Playwright 1.66 browser setup needs
Python 3.10 or newer. Local validation used Python 3.12 and 3.14. It was tested on Linux. macOS should work. Windows
is untested, and the screenshot tool's browser lock uses a Unix-only module, so use WSL there. `run_role.py` needs the
`claude` command (Claude Code) on your path, except for the by-hand form (`--engine person`).

For screenshots, use the isolated Playwright setup in **Start with a quick check** above.
The optional Selenium backend needs Selenium in the same virtual environment, plus Firefox and
geckodriver on PATH; use Playwright for the default phone viewport.

After that setup, try the deliberately broken fixture (expected exit code **1**):

```bash
.venv/bin/python refit-check "file://$PWD/demo/before.html" --driver playwright --offline --strict --out /tmp/refit-demo --name before
```

## Use

Ask Claude in your project:

> Refit this dashboard: audit it, propose upgrades with mockups, and after I approve, build them one at a time.

Claude asks what must never be touched (production services, databases, secrets) and proposes a mode with its
expected cost. Then it works through the phases, stopping for your approval after the report and telling you after
each install what changed and how to go back.

## Good to know

- **It is thorough, and that costs tokens and time.** The full run on that dashboard (17 planned upgrades) has taken
  several days of wall-clock time so far. `cost.md` has the measured figures. The lite mode should cost roughly a third of that (an estimate, not a measurement on the same project). If
  you hit a usage limit, the work in progress is kept and can be resumed.
- **It never publishes anything and never pushes.** The report stays a local file. Commits stay local.
- **It works best on UIs you own and can run locally:** single-page dashboards, admin tools, status pages, internal
  apps. It is not a replacement for a design agency on a large product.

## Free, with optional donations

Refit is free and open source under the MIT license (`LICENSE`). Use it, change it and share it.

If Refit saved you time, you can say thanks on [Ko-fi](https://ko-fi.com/gogsiamedicineman). It is optional, and
Refit stays free either way.
Help is best effort: report problems and ideas as an issue on the GitHub repository.

Refit is an independent project. It is not made, endorsed or supported by Anthropic. "Claude" and "Claude Code" are
names of Anthropic's products and are used here only to say what Refit works with.

## Upgrading from 1.2

`install.sh` now requires `--gate-result /path/to/gate-result.json`, including for `--dry-run`.
Commit source and tests, then run `bash skills/refit/scripts/gate.sh GATE_FILE OUTDIR DEV`.
Keep OUTDIR outside DEV or in a Git-ignored directory. Pre-commit checks use `--check-only` and
cannot authorize an install. See [the gate guide](skills/refit/references/gate.md).

## Development checks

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

The [form, dialog and status pairs](demo/patterns/README.md) show which defects visual lint catches
and which need separate behavior or data-truth checks. They use only fictional data. These additions
are in the current checkout and were added after the 1.4.0 release ZIP.

An experimental [Honest Dashboard Review prototype](prototypes/honest-dashboard-review/SKILL.md)
traces dashboard claims back to their inputs. It remains outside the installed skills directory.
Two [independent internal reviews](docs/dashboard-review-trials.md) found all six planted defect
themes while respecting correct and unverified cases. A later [Claude Code trial](docs/claude-dashboard-review-trial.md)
confirmed natural selection from a disposable plugin install, but both reports overstated a finding.
A newer [claim-verification trial](docs/claim-verification-trial.md) correctly handled five
constructed challenge claims using a separate reviewer and lead adjudication. The prototype now
includes that verification pass. A subsequent [native handoff trial](docs/native-reviewer-trial.md)
confirms Claude can launch a fresh read-only verifier itself, but final summaries still omit acceptance
checks and can misstate what the verifier saw. Promotion remains deferred; no beta was published.
These bounded trials are not general reliability measurements.

The [structured report exporter](docs/structured-review-reports.md) now derives counts and reviewer
metadata from bound evidence and recorded tool events. It requires complete acceptance checks and
rejects contradictory case classifications. The constructed regression example renders correctly;
the first live structured ledger was correctly rejected. A fresh
[acknowledgement trial](docs/acknowledgement-review-trial.md) finds every planted defect and
gets all twelve expected states right, but still omits one control acceptance check;
the unchanged gate blocks that version 1 export. Format 2 now derives acceptance checks
from case references. Its [native regression](docs/structured-review-reports.md#native-version-2-regression--2026-12-12)
produces a valid report for nine listed cases, including all three faulty snapshots.
The historical rejections remain unchanged. This remains a source-only experiment.
