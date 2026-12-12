# Refit: audit a UI, then upgrade it without breaking it

Refit is a Claude Code plugin for improving a web page, dashboard or small web app that already works and must keep
working. Claude audits it with independent reviewers, proposes upgrades with mockups drawn from your own code, and
then builds the upgrades you approve **one at a time**. Each one goes through an implementer, an independent
reviewer, a fixer, and a test gate that Claude runs and checks itself before anything reaches your live copy. Every
role can also run on another model, including a local one, or be done by hand.

It was developed on a real project: a dashboard of about 2,000 lines that went through a 57-finding audit and was then
upgraded one step at a time this way. The pictures below show that dashboard after 16 of its 17 planned upgrades. The
layout and behaviour are the real ones; the names, places, numbers and links on them have been changed to made-up
values.

![The dashboard's main deck: a triage plate listing one production container down and one failed nightly job, with a link to the panel for each; system gauges, history traces, weather, local services with their probe results, nightly jobs and a production watch.](docs/dashboard-console.png)

![The operations deck: shell macros that copy on click, top processes by CPU and GPU memory, network link, a journal digest grouped by unit, and the machine's working rules.](docs/dashboard-ops.png)

## What you get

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
  | `gate.sh` | Runs your gate commands and writes one pass/fail line each. |
  | `install.sh` | Fast-forwards the live copy to a tested commit, refuses anything else, and prints the one-line way back. |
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

Refit needs Python 3.9 or newer (tested with 3.14), bash and git. It was tested on Linux. macOS should work. Windows
is untested, and the screenshot tool's browser lock uses a Unix-only module, so use WSL there. `run_role.py` needs the
`claude` command (Claude Code) on your path, except for the by-hand form (`--engine person`).

For the screenshot lint, install one of these:

```bash
pip install playwright && python3 -m playwright install chromium
# or: pip install selenium, plus Firefox and geckodriver on PATH
```

Try the lint on the demo:

```bash
python3 skills/refit/scripts/refit_shots.py "file://$PWD/demo/before.html" --sizes 1366x768,960x960 --offline --out /tmp/refit-demo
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
