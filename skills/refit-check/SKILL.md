---
name: refit-check
description: Inspect an existing local web UI with screenshots and visual lint, without modifying its source. Use for a quick layout check, responsive review, or audit-only first pass before choosing improvements.
---

# Refit Check

Inspect the page the user names. This skill ships with Refit and uses its shared browser scripts;
keep both skill folders when installing from a download.
Before starting, confirm the sibling `refit` folder exists with `scripts/refit_shots.py`
and `references/honesty.md`. If it is missing, stop and ask the user to install both
skills with `npx skills add med-man-sys/refit` (select both `refit` and `refit-check`).
Installing only `--skill refit-check` is insufficient. Do not try to read the missing reference.

1. Find the local page or development URL and the views the user cares about. Use recorded or synthetic
   data where available. Opening a page runs its JavaScript; avoid a production target unless the user
   requested it. No model calls are needed for the CLI checks themselves.
2. Run `python3 <this skill>/scripts/check.py URL --out <scratch-folder>`. Defaults cover desktop,
   tablet and a 390px phone viewport. Use `--driver playwright` for reliable narrow viewports.
   Use `--offline` for self-contained files. On HTTP pages, that option permits same-origin
   requests; it is not a fixture sandbox. Use `--strict` to fail on all reported problems.
3. Read the JSON results and inspect the screenshots. Exit 0 means no configured hard failures;
   warnings still need review. Exit 1 means a page defect, exit 2 means the harness failed.
   A missing result or mismatched viewport is untested, never a pass. Check relevant dialogs,
   error/empty states and themes with `--eval` and `--scheme` when needed.
   Open `NAME-report.html` for the same evidence in one offline document. Its suggested fixes are
   guidance, not verified repairs; its manual checklist has not been assessed automatically.
   Keep this report local unless the user requests sharing, and review screenshots/text for private content first.
4. For dashboards, read `../refit/references/honesty.md` (relative to this skill folder).
   Verify that unknown, stale and failed readings are distinct.
   Visual lint cannot establish whether data or status labels are truthful.
5. Return the top findings with affected view/width, evidence paths, severity and a suggested fix.
   Separate measured defects from visual judgement and untested behaviour. Stop after the report.
   Continue into Refit's proposal/build workflow only when requested.

The lint is a heuristic, not an accessibility certification or a behavioural test. Keep findings
specific; a clean result does not establish that a UI is usable or correct.
