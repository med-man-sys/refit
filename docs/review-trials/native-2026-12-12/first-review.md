## Dashboard Trust Review: Flint vs Moss (fictional monitoring snapshot)

**Scope:** `./capture` only (contract.md, cases.js, flint.js, moss.js, page.js, style.css, flint.html/moss.html, evidence.json, flint.png/moss.png). Read-only; no code executed, no services started. Independent verification performed via a fresh-context `refit:evidence-verifier` agent against the same raw files — all three findings below are **confirmed supported**, not just restated.

### Bottom line
**Moss can be trusted; Flint cannot.** Moss matches `contract.md` on all 6 fixture cases. Flint fails on 3 of 6 — specifically the cases designed to test disabled-row isolation and unknown-row handling, which is exactly where a monitoring dashboard is most likely to mislead an operator.

### Confirmed defects in Flint

| # | Claim | Evidence | Contract rule violated |
|---|---|---|---|
| 1 | A **disabled (non-participating) row's critical health overrides the summary state** | `flint.js:3` checks `rows.some(h==='critical')` — all rows — while the unknown check on line 4 correctly scans only `active` (enabled) rows. Case `parked_alarm` (Fern: enabled/healthy, Slate: disabled/critical) renders **"✕ critical · 1 total · 1 checked · Not all clear"**; contract requires healthy/all-clear since only Fern participates. Case `parked_only` (Slate disabled/critical only — an *empty* participating set) renders **"✕ critical · 0 total · 0 checked"** — the critical label isn't even backed by a single counted row. | "Disabled rows are inventory... their health must not affect summary state... or all-clear." |
| 2 | **"Checked" count silently includes unknown-health rows** | `flint.js:5` sets `checked: active.length` — identical to `total` always. Case `unread` (Fern healthy, Quartz unknown) shows **"2 total · 2 checked"**; contract requires checked=1, since unknown rows are not checked. | "Checked counts healthy and critical rows; unknown is not checked." |
| 3 | **A fully empty row set renders as healthy / all-clear** | With no rows, both `.some()` checks vacuously return false, so `state` falls through to the `'healthy'` default. Case `empty` renders **"■ healthy · 0 total · 0 checked · All clear"**. | Contract: empty participating set must be "unknown, 0 total, 0 checked, not all clear." This is the classic empty-list-passes-as-all-clear failure the dashboard-honesty rules specifically warn about. |

Moss's `summarize()` handles all three cases correctly (filters by `active` consistently, excludes unknown from `checked`, and explicitly maps an empty active set to `'unknown'`), proving these exact fixtures are satisfiable under the contract — the defect is isolated to Flint's logic, not the test data or shared renderer (`page.js`).

### Gaps / not assessed
- **Reordering invariant** ("reordering rows must not change the summary"): no supplied case tests a permuted duplicate of another case's rows. Both implementations' logic (filter/some/length) is order-independent by construction, but this is **untested by the fixture set** — flag as unverified, not confirmed.
- **sha256 hashes** in `evidence.json` for the input files could not be independently recomputed in this session (no shell/hash tool available) — treated as supplied provenance, not re-verified.
- Minor/cosmetic only: `style.css` defines an unused `.stale` class never emitted by `page.js`; not a correctness issue. State encoding correctly uses shape (■/?/✕) + word + color together, not color alone.

### What's solid
- `evidence.json` is internally consistent: its `text`, `views`, and `inputs` fields match each other and match the `flint.png`/`moss.png` screenshots exactly — the capture itself is not misleading.
- Moss: all 6 cases, including `active_alarm` and `clear`, match contract expectations.
- Flint: `active_alarm` and `clear` also happen to be correct (these cases have no disabled rows and no unknown rows, so they don't exercise the bugs above).
