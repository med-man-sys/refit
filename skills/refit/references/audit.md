# Phase 1: the audit

The goal is a short list of findings that are **true**, **evidenced** and **rated honestly**. Fifty verified
findings are worth more than two hundred plausible ones.

## 1. Read everything, then measure the real thing

- Read the whole UI source and any backend it talks to: the page, its scripts, the service that feeds it, and its
  config. Note the sizes ("the main file is 900 lines") so the report can say what was read.
- Capture the real data the UI shows: one saved response, payload or database row set. It becomes the first
  fixture. Strip secrets from it.
- Run `scripts/refit_shots.py` on the real page at three sizes: the owner's main screen, a laptop size, and a narrow
  one (for example 1920x960, 1366x768 and 960x960, or a phone size for a public site). Keep the PNGs and the lint
  JSON. They are the "before" pictures and the baseline for every later comparison.
- Measure what the lenses below need: idle CPU, layout shifts, script errors, request counts. Measure; do not
  estimate.
- Check what the owner's browser and runtime support (CSS features, APIs) before you propose an upgrade that needs
  them.

## 2. Independent auditors, one lens each

Start one agent per lens. Each gets the same material and none sees the others' work. Choose 5 to 9 lenses that fit
the project:

| Lens | Asks |
|---|---|
| logic | Does the code do what it claims? Off-by-one, races, state kept in two places, error paths. |
| data truth | Can the UI show something false: stale data as fresh, unknown as fine, an invented number? |
| security | Injection (innerHTML), tokens, CORS, what an attacker on the network or machine can do. |
| performance | Idle CPU, timers, animation loops, reflows, memory growth, request storms. |
| accessibility | Sizes, contrast, focus, keyboard, targets, names, motion. |
| daily use | The owner's real tasks: how many steps, what is hard to find, what breaks the flow. |
| visual design | Hierarchy, consistency, the type scale, the state language, crowding at small sizes. |
| backend/service | The service the UI depends on: timeouts, error shapes, privilege, failure modes. |
| maintainability | How hard it is to change one thing without breaking another. |

Each finding is JSON:

```json
{"id": "L-07", "lens": "data truth", "title": "A failed read shows the last value as if fresh",
 "where": "app.js:212 renderQueue()", "evidence": "fed a reply with queue.error set: the card stays green, age 0s",
 "impact": "the owner trusts a number that is 40 minutes old", "severity": "high|medium|low",
 "fix_idea": "one sentence"}
```

Evidence means a command and its output, a file and line, or a measurement. "Probably" is not evidence.

When `run_role.py` runs an auditor, pass it `schemas/audit-result.json`: `{"findings": [...]}` in this format.

## 3. Merge, then attack

1. Merge the findings across lenses. Group duplicates, and keep the best evidence of each group. Number the merged
   findings F01, F02, ...
2. Run sceptic agents. Each one takes a batch of findings and tries to **refute** them: re-read the code, re-run the
   decisive check, feed altered copies of the real data through the real code. For each finding the sceptic returns
   confirmed, narrowed (with the narrower true claim) or refuted, plus its own evidence. To run it with
   `run_role.py`, use `schemas/sceptic-result.json`.
3. When the auditor and the sceptic disagree on severity, keep the lower rating unless you can show the higher one.
   Severity is for this owner's situation; a personal dashboard is not a bank.
4. Write the survivors to `refit/audit/verified.json`, and keep the refuted ones with the reason.

## 4. What to note for later phases

- **Strengths.** Say what works and must not be lost ("the character of the page", the fast keyboard flow). The
  design phase protects these.
- **Things outside the audit.** Problems in systems the UI only shows (a crashed service, a failing job). Report
  them as observed and left alone. Never fix or restart them from this skill.
- **Limits.** What you could not test (the owner's real browser profile, real faults injected into production) and
  how you replaced it (replayed payloads). These go into the report verbatim.

## Lite mode

Use 3 lenses (data truth, accessibility with visual design, performance with logic), one sceptic pass and no
separate design panel. That costs roughly a third as much (an estimate), and it is good enough for a small page.
