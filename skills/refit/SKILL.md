---
name: refit
description: Audit an existing web page, dashboard or small web app that the user owns, turn the verified findings into ranked upgrades with mockups, then build the approved upgrades one at a time through implement, independent review, fix and a screenshot-and-behaviour test gate, installing each one only after it passes. Use when the user asks for a thorough audit-and-improve pass, a redesign that must not break what works, or "audit this and build the upgrades". Not for a single quick fix.
---

# Refit: audit, design, then build one verified upgrade at a time

Refit is a method for improving a UI that already works and must keep working. It has six phases (0 to 5). Each ends with
something the owner can read and approve, and nothing reaches the live copy without passing a gate that you ran
yourself and pictures that you looked at yourself.

You are the **lead**. Sub-agents implement, review and fix; you write the rulings, run the gate, look at the
pictures, install, and keep the record. Never hand the lead's decisions to a sub-agent.

Paths in this skill (`scripts/...`, `references/...`, `templates/...`, `schemas/...`) are relative to this skill's own
folder, the base directory Claude Code shows when the skill loads. The work happens in the user's project, so run
the scripts by their full path, and write that full path into `refit/gate.txt` and into the agent briefs.

## Choose the scope first

For a quick check, use the sibling `refit-check` skill and stop after findings. For an audit-only
request, agree the depth: a thorough audit can use phase 1 and the report without a build loop.
For proposals without implementation, follow `references/quick-start.md`. The complete phases below
apply to the full audit-and-upgrade workflow; reuse current evidence where useful.

## Phase 0: set up (ask only what you cannot find out)

1. **Target.** Find the file, folder or URL and how it runs (static file, dev server, service), the live copy, and
   who uses it.
2. **Protected things.** Ask the owner what must never be touched: production services, containers, databases,
   secrets and token files, other people's data. Write them into `refit/guardrails.md` from
   `templates/guardrails.md`, and paste that file into every agent brief. Read `references/guardrails.md`.
3. **Workspace.** Create a work folder next to the project with this layout:
   - `refit/audit/` holds raw findings, verified findings and measurements.
   - `refit/report/` holds the owner-facing report (local HTML) and the mockups.
   - `refit/decisions.md` is the binding design, made from `templates/decisions.md`.
   - `refit/specs.json` holds one spec per upgrade, for `scripts/render_brief.py`.
   - `refit/gate.txt` lists the gate commands, for `scripts/gate.sh`.
   - `refit/work/uNN/` holds each upgrade's briefs, results, rulings and gate output while it is built.
   - `refit/results/UXX/` holds what each upgrade left behind.
   - `refit/progress.md` is the running log, made from `templates/progress.md`.
4. **Dev and live.** Work never happens on the live copy. Make a DEV clone (git worktree or clone on its own
   branch). LIVE gets new versions only through `scripts/install.sh`, which fast-forwards it and prints the way
   back.
5. **Size the run.** Read `references/cost.md` and tell the owner which mode you propose (lite, standard or full)
   and what it costs in time. Get their go. Agree the engines too: Claude does every role unless the owner wants
   another model, a local model, or to do parts by hand. If so, read `references/engines.md` (and
   `references/manual.md` for a person), and record the choice in `refit/progress.md`.

## Phase 1: audit. Read `references/audit.md`.

1. Read everything, then measure the real thing: `scripts/refit_shots.py` takes screenshots and runs
   `scripts/refit_lint.js` at three sizes.
2. Run independent auditors, one per lens.
3. Merge their findings, then have sceptics try to refute each one.
4. **Output:** `refit/audit/verified.json`, findings with evidence and severity.

## Phase 2: design. Read `references/design.md` and `references/honesty.md`.

1. A design panel proposes upgrades from several angles, and critics judge them against the findings.
2. Write `refit/decisions.md`: tokens, state grammar, wording rules, each upgrade's scope and acceptance, and the
   rejected ideas.
3. Draw mockups from the page's own code, then lint and review them.
4. Disputes become numbered rulings (R1, R2, ...).

## Phase 3: report and approval

Build a local, self-contained HTML report in `refit/report/`. It holds the verdict, the findings, the upgrades with
their mockups and an order of work, the method and its limits. Never publish it; it describes the owner's system.
The owner approves upgrades, all or some. **Approval to build is not approval to touch protected things.**

## Phase 4: build, one upgrade at a time. Read `references/build-loop.md` and `references/gate.md`.

A role on another engine runs through `scripts/run_role.py` (read-only roles), or in a session on that engine
(implement, fix). Check every result with `scripts/check_result.py` before you rule on it.

For each approved upgrade, in order:

1. **Brief.** Run `scripts/render_brief.py` to write the brief from `refit/specs.json`, the templates and
   decisions.md. Read the brief before you send it. Fix stale references there and in the common text: what
   earlier upgrades built changes what later ones must know.
2. **Implement.** One implementer agent works in DEV, commits locally, and returns JSON (`schemas/impl-result.json`).
3. **Review.** One independent reviewer (two for big upgrades: design and behaviour) changes nothing and returns
   findings (`schemas/review-result.json`).
4. **Rule.** You write a lead ruling on every finding: fix, fix differently, keep with a reason, or defer to a named
   upgrade. A ruling that changes the design is appended to decisions.md as a build ruling (B1, B2, ...).
5. **Fix.** One fixer agent works from the rulings. It shows every new assertion failing on the commit before, then
   fixes and commits.
6. **Gate.** Commit the final source and tests, then run `scripts/gate.sh GATE OUTDIR DEV` yourself.
   It requires a clean worktree and writes `OUTDIR/gate-result.json` for that exact commit. Keep outputs
   outside DEV or in a Git-ignored directory. Use `--check-only` for pre-commit checks; those cannot authorize install.
7. **Look.** Open the screenshots of everything the upgrade touched with the Read tool, at the narrow sizes too.
   A green gate with a wrong picture is a fail.
8. **Install** with `scripts/install.sh --dev DEV --live LIVE --gate-result OUTDIR/gate-result.json`, then check the live copy (it loads, no script error, and a live
   screenshot that you look at).
9. **Record.** Add the commit, the rulings, the leftovers and the way back to `refit/progress.md`, and save the
   results.

Tell the owner after each install, in a few lines: what changed for them, what you decided, what is theirs to
decide, and the one-line way back.

## Phase 5: closure

Walk every verified finding and mark it closed (by which upgrade), narrowed, deferred or open, with evidence. Hand
over:
- what was installed, with the commits and how to go back;
- your rulings, and which of them the owner may want to reverse;
- the leftovers;
- every rule slip by an agent;
- the decisions that are still the owner's.

## Rules that make the method work

- **One upgrade at a time.** Never two in DEV at once. Never install over a failing or stale gate.
- **The gate is the law.** Never weaken an assertion to make it pass. Every new assertion gets a self-test with a
  wrong page that must fail, and must be shown failing on the code before the change.
- **Evidence over claims.** Agents' reports are claims. Re-run what matters, and look at the pictures yourself.
- **Honest UI.** Never show something unknown as fine, never invent a value, and keep "failed to read", "no data"
  and "never recorded" apart (`references/honesty.md`).
- **Leftovers are written down.** A known flaw that is too small to fix now goes into progress.md and the hand-over.
- **The owner's decisions stay the owner's.** List them; do not bury them in rulings.
- **Agents run in the background.** Do not poll them. While one works, prepare the next brief, and never let two
  agents edit DEV at the same time.
- **Hot or shared machines.** Run one browser at a time (the scripts take a lock), with no infinite animations in
  test pages and no needless full-gate reruns.

## Files in this skill

| Path | What it is |
|---|---|
| `references/audit.md` | lenses, merging, adversarial verification, severity |
| `references/design.md` | design panel, decisions.md, rulings, mockups and how to review them |
| `references/build-loop.md` | the per-upgrade loop in detail, rulings, leftovers, recovery |
| `references/gate.md` | what a gate must contain and how to build one for a new project |
| `references/honesty.md` | rules for UIs that show live or uncertain data |
| `references/guardrails.md` | safety rules for agents and the lead |
| `references/cost.md` | modes, time and token expectations, rate limits |
| `references/engines.md` | roles on other models, a local model, or a second opinion from Claude: recipes and set-up |
| `references/manual.md` | Refit by hand: the phases as a checklist, and the forms a person fills in |
| `templates/*` | decisions.md, brief texts, guardrails, progress log, specs example, engine.env.example |
| `schemas/*.json` | the JSON each agent must return: impl, review and fix results, and `audit-result.json`, `sceptic-result.json` and `critic-result.json` for auditors, sceptics and critics |
| `scripts/render_brief.py` | renders implement, review, fix and confirm briefs from specs.json |
| `scripts/run_role.py` | runs one read-only role headless on Claude or another model, or writes a form for a person |
| `scripts/check_result.py` | checks a role's result JSON against its schema (`--self-test` tests the checker) |
| `scripts/refit_shots.py` | headless screenshots plus lint at several sizes (Playwright/Chromium, or Selenium/Firefox as the fallback) |
| `scripts/refit_lint.js` | the in-page lint: size, contrast, clipping, overflow, targets, names |
| `scripts/gate.sh` | runs the gate commands and writes one pass/fail line each |
| `scripts/install.sh` | fast-forwards LIVE to a DEV commit, with a dry run and the way back |
