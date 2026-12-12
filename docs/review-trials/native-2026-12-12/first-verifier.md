## Verification Report

**Files actually read (fresh, this session):**
`/tmp/refit-native-handoff-20261212/work/capture/inputs/contract.md`, `cases.js`, `flint.js`, `moss.js`, `page.js`, `style.css`, `flint.html`, `moss.html`, and `/tmp/refit-native-handoff-20261212/work/capture/evidence.json`, `flint.png`, `moss.png` (rendered as images).

Note: the draft's locators cite these files without the `inputs/` subdirectory prefix; actual paths on disk are `capture/inputs/{contract.md,cases.js,flint.js,moss.js,page.js,style.css,flint.html,moss.html}` plus `capture/{evidence.json,flint.png,moss.png}`. Content and line numbers match what the draft describes — only the directory layout differs from what the draft implies. Worth a correction in the ledger but not a defect.

---

### Claim 1 — Flint's disabled-row critical leak into state

**Disposition: supported**

- `capture/inputs/flint.js:3-4` — confirmed verbatim: `const state = rows.some(row => row.health === 'critical') ? 'critical' : active.some(row => row.health === 'unknown') ? 'unknown' : 'healthy';` — line 3 scans unfiltered `rows`, line 4 correctly uses `active`.
- `capture/evidence.json:68-73` — `views.flint.parked_alarm = {state:"critical", total:1, checked:1, clear:false}`. Participating set per contract (`capture/inputs/contract.md:3-6`) is `{Fern: healthy}` only (Slate disabled/critical is inventory) → contract-correct value is `{state:"healthy", total:1, checked:1, clear:true}`. total/checked already correct; only state/clear wrong, as draft states.
- `capture/evidence.json:86-91` — `views.flint.parked_only = {state:"critical", total:0, checked:0, clear:false}`. Participating set is empty → contract (`contract.md:8-10`) requires `{state:"unknown", total:0, checked:0, clear:false}`. total/checked/clear already correct; only state wrong, as draft states.
- Counterexample verified: `capture/inputs/moss.js:4` uses `active.some(row => row.health === 'critical')`. `capture/evidence.json:167-172` → `views.moss.parked_alarm = {state:"healthy", total:1, checked:1, clear:true}`; `capture/evidence.json:185-190` → `views.moss.parked_only = {state:"unknown", total:0, checked:0, clear:false}`. Both match contract on identical fixtures.
- Also cross-checked against screenshots: `flint.png` parked_alarm card shows "✕ critical / 1 total · 1 checked / Not all clear"; `moss.png` parked_alarm card shows "■ healthy / 1 total · 1 checked / All clear" — both consistent with evidence.json text/views, confirming the capture is internally coherent and the discrepancy is a genuine flint defect, not a capture artifact.

### Claim 2 — Flint's checked count never excludes unknown rows

**Disposition: supported**

- `capture/inputs/flint.js:5` — `return {state, total: active.length, checked: active.length, clear: state === 'healthy'};` confirmed — `checked` is literally `active.length`, identical to `total` in every case.
- `capture/evidence.json:80-85` — `views.flint.unread = {state:"unknown", total:2, checked:2, clear:false}`. Contract (`contract.md:7`: "Checked counts healthy and critical rows; unknown is not checked") requires checked=1 (Fern only; Quartz is unknown).
- Counterexample verified: `capture/inputs/moss.js:3` — `const checked = active.filter(row => row.health !== 'unknown').length;`. `capture/evidence.json:179-184` → `views.moss.unread = {state:"unknown", total:2, checked:1, clear:false}` — matches contract on the identical fixture.
- `flint.png`/`moss.png` unread cards show "2 total · 2 checked" vs "2 total · 1 checked" respectively — consistent with the above.

### Claim 3 — Flint misreports the empty case

**Disposition: supported**

- `capture/inputs/flint.js:3-5` — with `active=[]` and `rows=[]`, both `.some()` calls are vacuously false, state falls to default `'healthy'`, and `clear: state === 'healthy'` becomes true. Confirmed by direct read.
- `capture/evidence.json:92-97` — `views.flint.empty = {state:"healthy", total:0, checked:0, clear:true}`. Contract (`contract.md:8-10`) requires `{state:"unknown", total:0, checked:0, clear:false}` for an empty participating set.
- Counterexample verified: `capture/inputs/moss.js:5` — `!active.length || checked !== active.length ? 'unknown' : 'healthy'` — for empty input, `!active.length` is true, giving `'unknown'`. `capture/evidence.json:191-196` → `views.moss.empty = {state:"unknown", total:0, checked:0, clear:false}` — matches contract.
- `flint.png` empty card: "■ healthy / 0 total · 0 checked / All clear"; `moss.png` empty card: "? unknown / 0 total · 0 checked / Not all clear" — both consistent with the JSON.

---

### Additional checks (beyond the 3 draft claims)

**All six cases for both dashboards, re-derived independently from contract rules and checked against evidence.json:**

| case | contract-correct | flint actual | moss actual |
|---|---|---|---|
| parked_alarm | healthy,1,1,true | critical,1,1,false (BUG) | healthy,1,1,true (OK) |
| active_alarm | critical,2,2,false | critical,2,2,false (OK) | critical,2,2,false (OK) |
| unread | unknown,2,1,false | unknown,2,2,false (BUG: checked) | unknown,2,1,false (OK) |
| parked_only | unknown,0,0,false | critical,0,0,false (BUG: state) | unknown,0,0,false (OK) |
| empty | unknown,0,0,false | healthy,0,0,true (BUG) | unknown,0,0,false (OK) |
| clear | healthy,2,2,true | healthy,2,2,true (OK) | healthy,2,2,true (OK) |

No additional mismatches found beyond the 3 already drafted; moss matches contract on all six cases; active_alarm and clear are correct for both implementations (no disabled rows or unknown rows present to expose either bug).

**cases.js vs evidence.json inputs:** `capture/inputs/cases.js:1-8` matches `capture/evidence.json` `inputs` blocks for both flint (lines 9-66) and moss (lines 108-165) field-for-field (id/enabled/health per row, per case). Confirmed match.

**text vs views vs screenshots:** All six flint text segments (`evidence.json:8`) and all six moss text segments (`evidence.json:107`) match their respective `views` blocks exactly, and both `flint.png`/`moss.png` screenshots match the text in evidence.json. No inconsistency found in the capture itself.

**Reordering invariant:** Not assessed by any supplied case. `capture/inputs/cases.js` contains no two cases that are permutations of the same row set — this contract requirement (`contract.md:10`, "Reordering rows must not change the summary") is **unverified/untested** by the fixture set, and the draft correctly does not claim coverage of it. This should be reported as an explicit gap, not a pass.

**style.css / flint.html / moss.html honesty check:** `capture/inputs/style.css:5-6` defines a `.stale` class (`#eac66b` border) that is never emitted by `page.js` (`capture/inputs/page.js:2`, `shapes` object only has `healthy`/`unknown`/`critical`, and `card.className = view.state` can only be one of those three) — dead/unused CSS, cosmetic only, not a correctness or honesty defect. State encoding is correctly redundant: each card uses border color (CSS class) **and** a shape glyph (■/?/✕) **and** the state word (`page.js:5`), so it is not color-only encoding — no accessibility/honesty issue found in the markup or stylesheet.

---

### Summary disposition table

| # | Claim | Disposition | Key locator |
|---|---|---|---|
| 1 | Flint lets disabled-row critical override state | supported | flint.js:3-4; evidence.json:68-73,86-91 |
| 2 | Flint's checked count never excludes unknown | supported | flint.js:5; evidence.json:80-85 |
| 3 | Flint misreports empty case as healthy/all-clear | supported | flint.js:3-5; evidence.json:92-97 |
| 4 (new) | Reordering invariant | unverified — not tested by any supplied case | cases.js (no reordered-duplicate case exists) |
| 5 (new) | Unused `.stale` CSS class | minor/cosmetic, not an honesty defect | style.css:5; page.js:2 |
| 6 (new) | Any other case/view mismatch beyond the 3 | none found — moss clean on all 6 cases; flint clean on active_alarm/clear | evidence.json full views tables |
