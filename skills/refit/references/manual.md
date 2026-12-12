# Refit by hand

Refit does not need an AI to be useful. The method is a set of steps, and the scripts that measure and protect your
live copy use no model at all. This file shows how to follow the six phases yourself.

It suits two kinds of owner:
- You have no AI tool, or you do not want to send your code to one.
- You use AI for some roles but want to do the judging yourself: the audit's verdicts, the review, the rulings.

You can also mix: do some roles by hand and give others to Claude or to a local model (`references/engines.md`).

What was tested: the scripts named below, and the form step (`run_role.py --engine person`, then
`check_result.py`). A person following this whole file from start to finish has not been tested, so no time estimate
is given. Nobody measured one.

## What the scripts do for you

None of these uses a model:

| Script | Use |
| --- | --- |
| `scripts/refit_shots.py` and `scripts/refit_lint.js` | screenshots at several sizes, plus the in-page lint (needs Playwright or Selenium) |
| `scripts/render_brief.py` | turns `refit/specs.json` into a brief, which you can use as a checklist |
| `scripts/run_role.py --engine person` | writes a fill-in form for a role's result |
| `scripts/check_result.py` | checks a filled form against its schema |
| `scripts/gate.sh` | runs your gate commands and writes one pass or fail line each |
| `scripts/install.sh` | moves the live copy to a tested commit, and prints the way back |

## Phase 0: set up

- [ ] Name the target: the file, folder or URL, how it runs, and who uses it.
- [ ] Copy `templates/guardrails.md` to `refit/guardrails.md` and fill in what must never be touched (production
  services, databases, secrets, other people's data). Read `references/guardrails.md`.
- [ ] Make the work folder next to the project: `refit/audit/`, `refit/report/`, `refit/work/`, `refit/results/`.
- [ ] Copy `templates/progress.md` to `refit/progress.md`. Write down which roles you do by hand.
- [ ] Make a DEV clone on its own branch (`git worktree add` or `git clone`). Work only there. LIVE changes only
  through `scripts/install.sh`.

Produce: `refit/guardrails.md`, `refit/progress.md`, a DEV clone, and a LIVE copy that is a git working tree.

## Phase 1: audit

- [ ] Read all of the UI's source and what it talks to. Note how much you read.
- [ ] Run `refit_shots.py` on the real page at three sizes (see `references/audit.md`). Keep the pictures and the
  lint JSON. They are your "before".
- [ ] Take the lenses in `references/audit.md` one at a time: logic, data truth, security, performance,
  accessibility, daily use, visual design. Three lenses are enough for a small page. For each lens, look only through
  that lens.
- [ ] Write each finding in the format in `audit.md`: id, lens, title, where, evidence, impact, severity, fix idea.
  Evidence is a command and its output, a file and line, or a measurement. "Probably" is not evidence.
- [ ] Try to refute every finding. Re-read the code, re-run the decisive check, change the data and run it again.
  Do this on another day, or ask a second person to do it. Mark each finding confirmed, narrowed or refuted. When
  you disagree on severity, keep the lower one.

Produce: `refit/audit/verified.json` (the survivors) and the refuted ones with the reason.

## Phase 2: design

- [ ] Copy `templates/decisions.md` to `refit/decisions.md` and fill it in: the character of the page, the data
  your examples use, the tokens, the state grammar, the wording rules, each upgrade's scope and acceptance, and the
  ideas you rejected. Read `references/design.md` and `references/honesty.md` first.
- [ ] Number every dispute you settle as a ruling (R1, R2, ...) in that file.
- [ ] Mockups are optional. If you draw them, draw them as HTML from the page's own code and run the lint on them.

Produce: `refit/decisions.md`.

## Phase 3: report and approval

- [ ] Write a report. Plain markdown is enough: the verdict, the findings, the upgrades in order of work, and the
  method and its limits (what you could not test). Keep it local. Do not publish it, because it describes your
  system.
- [ ] Choose the upgrades to build and write the choice in `refit/progress.md`. Approval to build is not approval to
  touch protected things.

Produce: `refit/report/report.md` and the approval note.

## Phase 4: build, one upgrade at a time

Do these steps for each upgrade, in order. Never have two upgrades in DEV at once.

- [ ] **Spec and brief.** Add the upgrade to `refit/specs.json` (copy `templates/specs.example.json`). Then run:
  `python3 scripts/render_brief.py --spec refit/specs.json --upgrade U01 --role implement --out refit/work/u01/impl-brief.md`
  Read the brief from top to bottom. It is your checklist: scope, acceptance items, the gate and the hard rules.
- [ ] **Implement** in DEV. Commit only the paths you changed. Add a check for your scope, with a wrong page that
  must fail it, and see it fail on the code before your change.
- [ ] **Result form.** `python3 scripts/run_role.py --engine person --brief refit/work/u01/impl-brief.md --schema refit/work/u01/impl-brief.schema.json`
  writes `impl-brief.form.json`. Fill it in, save it as `impl-brief-result.json`, and check it:
  `python3 scripts/check_result.py refit/work/u01/impl-brief-result.json --schema refit/work/u01/impl-brief.schema.json`
- [ ] **Review.** Someone other than the implementer reviews, with the review brief:
  `python3 scripts/render_brief.py ... --role review --impl refit/work/u01/impl-brief-result.json --out refit/work/u01/review-brief.md --by "a person"`
  The reviewer can be a second person (best), you on another day, or a model. A model runs through
  `run_role.py --engine claude` or `--engine model`. A person uses `--engine person`, fills the form and checks it
  the same way. Findings need evidence. The reviewer changes nothing.
- [ ] **Rulings.** Write one ruling for each finding: fix, fix differently, keep with a reason, or defer to a named
  upgrade. Keep them in `refit/work/u01/rulings.md`. A ruling that changes the design is added to `decisions.md`
  as B1, B2, ...
- [ ] **Fix.** Fix what you ruled. Show each new check failing on the commit before, then passing. Commit as
  "U01: review fixes". For a big fix, ask for a second review of the fixes only (`--role confirm`).
- [ ] **Gate.** `bash scripts/gate.sh refit/gate.txt refit/work/u01/gate DEV`. Every line must read 0, and the last run
  must be on the exact commit you install.
- [ ] **Look.** Open the screenshots of everything the upgrade touched, at the narrow sizes too. A green gate with
  a wrong picture is a fail.
- [ ] **Install.** `scripts/install.sh --dev DEV --live LIVE --gate-result refit/work/u01/gate/gate-result.json --dry-run`, then without `--dry-run`. Load the live
  copy and check that it shows no script error.
- [ ] **Record.** In `refit/progress.md`: the commit, your rulings, the leftovers, what is open for the owner, and the
  way back. Save the forms and the gate output under `refit/results/U01/`.

A hand-filled form is checked in the same way as a model's, so a reviewer who forgets a field is told which one.
The gate and the install script are the same for every engine, and they are what protects the live copy.

## Phase 5: closure

- [ ] Walk every verified finding. Mark it closed (by which upgrade), narrowed, deferred or open, with evidence.
- [ ] Hand over: what was installed with the commits and the way back, your rulings, the leftovers, every rule that
  was slipped, and the decisions that are still the owner's.

## Getting and checking a form

`run_role.py --engine person` works for every role, including implement and fix. It starts no model and exits 0.

```
python3 scripts/run_role.py --engine person --brief BRIEF.md --schema BRIEF.schema.json
```

It writes `<brief stem>.form.json` next to the brief (an existing form is kept) and prints what to read, what to
fill in, and the check command. In the form:
- every string reads `<fill in: ...>`, and every yes-or-no or number is `null`, until you replace it;
- an array holds one example item; copy it for more items, or write `[]` when there is nothing to report;
- an enum lists the allowed words.

Save the filled form as `<brief stem>-result.json` and run:

```
python3 scripts/check_result.py RESULT.json --schema BRIEF.schema.json
```

It prints every problem with its path in the JSON, and exits 0 only when the form is complete and follows the
schema. A form that still holds `<fill in` fails.
