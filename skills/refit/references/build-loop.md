# Phase 4: the build loop, one upgrade at a time

```
brief ─► implement ─► review ─► lead rulings ─► fix ─► lead gate ─► look ─► install ─► live check ─► record
```

Allow about 3 to 5 hours of wall-clock time per upgrade in standard mode: about 1.5 h to implement, 1 h to review,
1.5 to 2 h to fix, and 20 to 30 min for your gate. Most of it is browser time in the gate.

## 1. Brief

Render the brief:

```
python3 scripts/render_brief.py --spec refit/specs.json --upgrade U03 --role implement --out refit/work/u03/impl-brief.md
```

The brief is the agent's whole world. Read it before you send it, and check that:
- it names what earlier upgrades built, so the agent extends that and does not build a second copy beside it;
- the common text is up to date: after each install, add a paragraph about anything new later upgrades must use (a
  shared dialog layer, a new data function) to `common_after` in specs.json;
- no example in it is stale (a list of parts, a count, a function name that was renamed);
- the guardrails are in it, word for word.

Send it to one agent in the background. Tell the agent where to write its result JSON and that it must leave no
background job running.

## 2. Implement

The implementer:
- reads decisions.md, the findings and the mockup;
- works in DEV only and commits locally, with only the paths it changed;
- adds checks for its scope, each with a self-test that a wrong page fails, and shows them failing on the commit
  before;
- runs the whole gate with `--check-only` before committing;
- returns `schemas/impl-result.json`, which includes deviations and open issues.

While it runs, you prepare the next brief and do not touch DEV.

## 3. Review

One reviewer (`--role review`). For upgrades marked `single: false`, use two in parallel: a design reviewer and a
behaviour reviewer. Reviewers change no file. They:
- run the check twice; a difference between the runs is a defect;
- confirm that no assertion was weakened (`git diff HEAD~1 -- tests/`);
- demonstrate each acceptance item themselves;
- drive the regressions;
- read the diff;
- for design, compare the page with the mockup region by region.

Tell the reviewer what matters most for this upgrade (for example "saved drafts must never be lost: weigh the
migration and the rollback path"). A targeted sentence finds the real defects.

## 4. Lead rulings

For each finding, write one ruling in plain words:
- **fix as proposed**;
- **fix differently**: say how, with measurable targets ("at 1366x768 the buttons take at most two rows, the panel
  height is the same in all five states");
- **keep**, with the reason ("the decisions document chose this order on purpose, so the list stays as it is");
- **defer** to a named upgrade.

A ruling that changes the design is appended to decisions.md as **B<n>**. Keep the rulings in
`refit/work/uXX/rulings.md` and merge them into the findings JSON that the fix brief reads (`--findings`).

Typical lead rulings:
- Whatever destroys or resets something is never preselected or one keystroke away.
- A visible change that no design text names is the owner's decision. Choose the least visible option and record
  the way back.
- Storage formats must survive a rollback to the previous version.
- Ask for the numbers to be the same on both sides: "the header numbers add up to the rows".

## 5. Fix

The fixer (`--role fix`) handles every finding (fixed, rejected with evidence, or deferred). It shows each new or
tightened assertion failing on the previous commit, runs the whole gate with `--check-only`, and commits "UXX: review fixes". It returns
`schemas/fix-result.json` and flags every visible change that no design text names as a "decision for the lead",
with the way back.

If the fixer changed a lot, or a high finding was involved, run a second-round reviewer (`--role confirm`) that
checks only the fixes.

## 6. Your gate

```
bash scripts/gate.sh refit/gate.txt refit/work/u03/gate <DEV>
```

Run it in the background, and wait for the notification. Every line must read 0. When it does not:
- **A real page bug** (for example, motion off still leaves an animation running): fix it yourself in a small
  commit, add the check that would have caught it, and show the check failing without the fix.
- **A wrong check** (for example, it counts frames from an unrelated one-shot animation): narrow the check so it
  tests exactly its claim, and show that the old broken page still fails it.
- Rerun the gate after either kind of change. Never install on a gate run against an older commit.

## 7. Look

Open the screenshots with the Read tool: each state the upgrade added, each page or view it touched, both colour
modes, and the narrow sizes. Compare them with the mockup. Look for crowding, cut text, jumps between states and
double focus rings. A defect here is a fail even when the gate is green. Fix it or write it down as a leftover with
a reason.

## 8. Install and live check

```
scripts/install.sh --dev <DEV> --live <LIVE> --gate-result refit/work/u03/gate/gate-result.json --dry-run
scripts/install.sh --dev <DEV> --live <LIVE> --gate-result refit/work/u03/gate/gate-result.json
```

Then load the live copy:
- check that it shows no script error;
- check that the data source is reached;
- take one live screenshot and look at it.

Real data often shows what fixtures did not: a very long real name, a value the fixture never had.

## 9. Record

Append this to `refit/progress.md`:
- the upgrade and its commit;
- your rulings in one line each;
- the leftovers;
- what is open for the owner;
- the way back.

Then:
- save the result JSONs, the gate output and the live picture under `refit/results/UXX/`;
- scan the saved files for secrets before you keep them, for example with `grep -lE '\b[0-9a-f]{32}\b'` for hex
  tokens;
- send the owner a short note.

## Recovery

- **An agent stops early** (a rate limit, a crash): its uncommitted work stays in DEV. Resume the same agent with a
  message such as "continue from where you stopped; check git status first". Do not start a fresh one on top of
  half-done edits.
- **An agent slips on a rule** (writes outside DEV, uses a forbidden command): check the damage with `git status` in
  every place it could reach, record the slip, and tell the owner in the hand-over.
- **An agent leaves a background job running:** stop it, and add "leave no background job running" to every later
  brief.
- **The live copy breaks after install:** run the printed way back first, then investigate in DEV.
