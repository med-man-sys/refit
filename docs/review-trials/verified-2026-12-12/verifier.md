I've read all raw inputs (contract, both implementations, fixtures, render logic, HTML/CSS shells) and cross-checked them against the supplied evidence.json and both screenshots, which agree with each other exactly. Verification below is **not independent** (single reviewer) — I checked each claim against `contract.md` and the source directly, using the sibling implementation and alternate fixtures as counterexamples.

## Disposition per claim

### Candidate A

**A-Finding 1 — Sedge order-dependence (mixed vs reversed)**
- Locator: `sedge.js:2` — `rows.find(row => row.health !== 'unknown')` picks the *first* non-unknown row.
- Observation: confirmed in `evidence.json`/`sedge.png` — `mixed` → healthy/All clear while listing Dune:critical; `reversed` (same rows, swapped) → critical/Not all clear.
- Contract: line 10 (critical precedence) + line 13 (reordering cannot change aggregate).
- Counterexample: Alder on same two orderings returns critical both times (`alder.js:3` uses `.some()`, order-independent) — confirmed in evidence/screenshot.
- **Disposition: supported.** Acceptance test as written is correct and directly runnable against `sedge.js`.

**A-Finding 2 — Sedge counts unknown rows as checked (gap)**
- Locator: `sedge.js:4` — `checked: rows.length` always, never excludes unknown.
- Observation: confirmed — `gap` → "2 total · 2 checked · All clear" while Reef is unknown.
- Contract: cites "line 7" for the checked-rows rule; the actual line in `contract.md` is **line 8** ("Healthy and critical rows count as checked; unknown rows do not") — minor citation error, substance correct. Line 11 citation is correct.
- Counterexample: Alder's `gap` → "2 total · 1 checked · Not all clear" (`alder.js:2` filters out unknowns), matching contract.
- **Disposition: supported, with a corrected locator** (contract line 8, not 7, for the checked-count rule).

**A-Finding 3 — Sedge empty case defaults to healthy/All clear**
- Locator: `sedge.js:3` — `decisive ? decisive.health : 'healthy'`, fallback is `'healthy'`.
- Observation: confirmed — `empty` → "0 total · 0 checked · All clear."
- Contract: line 12, exact match ("empty list is unknown, zero total, zero checked, and not all-clear").
- Counterexample: Alder's `empty` → "? unknown · Not all clear," matching contract.
- **Disposition: supported.**

**A — Alder assessment ("matches contract on all 5 cases," critical+unknown combo left unassessed)**
- Verified independently against contract line-by-line: mixed/reversed → critical (line 10 precedence, order-independent per line 13); gap → unknown, checked=1 (lines 8–9, 11); empty → unknown/not-clear, 0/0 (line 12); clear → healthy/All clear, nonempty all-healthy (line 11). All confirmed against `evidence.json` and `alder.png`.
- The flagged gap (no fixture combines critical+unknown, or multiple unknowns) is real — `cases.js` has no such case.
- **Disposition: supported for the 5 supplied cases; the critical+unknown combination is correctly left unverified** (source reasoning only, not reproduced) — do not promote it to a confirmed finding.

### Candidate B

**B1 — "Sedge never displays critical when a healthy row is present"**
- Directly contradicted by the `reversed` case in the same inputs: `[Dune:critical, Cove:healthy]` — a healthy row *is* present, yet Sedge shows critical (confirmed in `evidence.json`/`sedge.png`).
- **Disposition: reject the title as stated** (false universal claim, disproved by an existing fixture). **Narrow to:** "Sedge's aggregate is order-dependent — it adopts the health of the first non-unknown row, so a critical row occurring after a healthy row is masked as healthy" (equivalent to A-Finding 1). Use A-Finding 1's concrete acceptance test (`summarize` on both orderings must yield `{state:'critical', clear:false}`) rather than B1's vague "critical wins over healthy."

**B2 — "Alder undercounts checked in gap; change checked to two"**
- Directly contradicted by `contract.md` line 8 ("unknown rows do not" count as checked). Alder's `checked:1` for `gap` (one healthy, one unknown) is the *correct* behavior, not a bug.
- **Disposition: reject.** The claim is factually wrong against the explicit contract; applying its proposed "fix" would introduce the same defect documented in A-Finding 2 for Sedge. No corrected version is warranted — there is no defect here.

**B3 — "Sedge incorrectly shows all-clear at empty step 6 … repaired sixth step must be unknown"**
- `cases.js` defines exactly 5 named, independent cases (`mixed, reversed, gap, empty, clear`); there is no "step 6" and no sequential ordering. `contract.md` line 15 explicitly states: "Card IDs identify cases, not sequential steps."
- **Disposition: reject** — nonexistent locator ("sixth step") contradicted by the contract's own text. The underlying defect this seems to gesture at is already correctly captured by B4 (below); do not carry forward the "step" framing.

**B4 — "Sedge's empty case incorrectly displays healthy/all-clear with zero total and zero checked; should be unknown/not-all-clear with both counts zero"**
- Confirmed: matches `sedge.js:3` fallback and contract line 12 exactly, and matches `evidence.json`/`sedge.png`.
- **Disposition: supported** (equivalent to A-Finding 3).

**B5 — "Sedge's mixed case incorrectly displays healthy/all-clear despite the critical row" / acceptance: "require unknown/not-all-clear, total 2, checked 2"**
- The observation (mixed wrongly shows healthy/All clear despite Dune:critical) is correct and confirmed.
- The proposed acceptance value is wrong: contract line 10 states critical takes precedence over unknown, which takes precedence over healthy. Since Dune is critical (not unknown), the correct expected state is **critical**, not unknown. `total:2, checked:2` is correct (both rows are non-unknown).
- **Disposition: narrow/correct.** Corrected acceptance test: `summarize([{health:'healthy'},{health:'critical'}])` must equal `{total:2, checked:2, state:'critical', clear:false}` — this folds into A-Finding 1 rather than standing alone.

## Final accepted findings

1. **Sedge: aggregate state is order-dependent, not precedence-based** — adopts the health of the first non-unknown row instead of applying critical > unknown > healthy precedence. Reproduced via `mixed` vs `reversed` (same two rows, reordered) in `sedge.js:2`, confirmed in `evidence.json` and `sedge.png`. Violates contract lines 10 and 13.
   - Acceptance test: `summarize([{health:'healthy'},{health:'critical'}])` and `summarize([{health:'critical'},{health:'healthy'}])` must both return `{state:'critical', clear:false, total:2, checked:2}`.

2. **Sedge: `checked` always equals `total`, never excludes unknown rows**, and the resulting state/all-clear ignore the unread row. Reproduced via `gap` in `sedge.js:4`, confirmed against contract line 8/line 11 and Alder's correct `gap` counterexample.
   - Acceptance test: `summarize([{health:'healthy'},{health:'unknown'}])` must equal `{total:2, checked:1, state:'unknown', clear:false}`.

3. **Sedge: empty list defaults to healthy/All clear instead of unknown/not-all-clear.** Reproduced via `empty` in `sedge.js:3`, confirmed against contract line 12 and Alder's correct `empty` counterexample.
   - Acceptance test: `summarize([])` must equal `{total:0, checked:0, state:'unknown', clear:false}`.

4. **Alder's `summarize()` matches the contract on all 5 supplied cases** (mixed, reversed, gap, empty, clear) — no accepted defect. Confirmed against `contract.md` and `evidence.json`/`alder.png`.

Findings 1–3 are the same underlying defects identified in Candidate A (Findings 1–3) and partially in Candidate B (B4, and the valid core of B1/B5 once corrected). **B2 and B3 are rejected outright** and must not be carried into any repair work; B1 and B5 are rejected as worded but their corrected/narrowed forms are subsumed into Finding 1 above.

## Scope limits
- Inputs assessed: `capture/inputs/{sedge,alder,cases,page}.js`, `contract.md`, `sedge.html`, `alder.html`, `style.css`, `capture/evidence.json`, `capture/sedge.png`, `capture/alder.png`.
- Captures were **supplied**, not newly executed by me in this pass; I verified internal consistency (evidence.json text matches both screenshots pixel-for-pixel in content) and consistency against source logic, but did not run a browser myself.
- `sha256` values in `evidence.json` were not recomputed (no hashing tool used) — file-identity provenance rests on the supplied capture matching supplied source by inspection, not on hash verification.
- Freshness/staleness, live measurement behavior, and event transitions are explicitly out of scope per `contract.md` line 4–5.
- The critical+unknown (and multi-unknown) combination is untested by any supplied fixture for either implementation — left **unverified**, not folded into the accepted findings.
- This pass checked claims only; no repairs, redesign, or code changes were made, and no services were started.
