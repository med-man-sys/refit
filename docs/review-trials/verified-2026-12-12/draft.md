## Review summary

**Scope assessed:** `capture/inputs/{sedge,alder,page,cases}.js`, `contract.md`, both HTML shells, `style.css`, and the supplied browser capture (`evidence.json` text/views + `sedge.png`/`alder.png`). Two independent `summarize()` implementations (Sedge, Alder) are driven by the same 5 fixture cases (`mixed`, `reversed`, `gap`, `empty`, `clear`) against the same `contract.md`. Verification was **not independent** (single reviewer) — I checked each rendered claim against `contract.md` and against the sibling implementation as a counterexample, as the capture's own screenshots/evidence.json were pre-supplied, not executed by me.

**Bottom line:** **Sedge's aggregate health claims and checked counts cannot be trusted.** Alder's match the contract on every supplied case.

---

### Finding 1 — Sedge's aggregate state is order-dependent; a critical row can render as "healthy / All clear"
- **Input/state:** `cases.mixed` = `[Cove:healthy, Dune:critical]` vs `cases.reversed` = `[Dune:critical, Cove:healthy]` (same two rows, reordered).
- **Locator:** `capture/inputs/sedge.js:1-5` (`decisive = rows.find(row => row.health !== 'unknown')`).
- **Observation (reproduced in capture):** `sedge.png`/`evidence.json` show `mixed` → "■ healthy · 2 total · 2 checked · All clear" while listing "Dune: critical" in the same card; `reversed` → "✕ critical · Not all clear" for the identical row set, order swapped.
- **Contract:** `contract.md` line 10 ("critical takes precedence over unknown, which takes precedence over healthy") and line 13 ("Reordering rows cannot change the aggregate, counts or all-clear decision").
- **Counterexample:** Alder on the same two inputs returns `critical`/`Not all clear` regardless of order (`evidence.json` views.mixed/reversed both critical) — confirms the contract is satisfiable and Sedge's divergence is a defect, not an ambiguity in the contract.
- **Impact:** A genuinely critical service can display as a green "All clear" purely due to row ordering — the worst class of dashboard failure (rule 1/8 in `honesty.md`).
- **Confidence:** High — reproduced in the supplied screenshot/evidence capture, not just inferred from source.
- **Acceptance test:** `summarize([{health:'critical'},{health:'healthy'}])` and `summarize([{health:'healthy'},{health:'critical'}])` must both yield `{state:'critical', clear:false}`.

### Finding 2 — Sedge counts unknown rows as "checked" and swallows them into "All clear"
- **Input/state:** `cases.gap` = `[Cove:healthy, Reef:unknown]`.
- **Locator:** `sedge.js:1-5` — `checked: rows.length` (never subtracts unknowns); `decisive` skips unknown rows entirely when picking state.
- **Observation (reproduced):** Sedge's `gap` card: "■ healthy · 2 total · 2 checked · All clear · Cove: healthy · Reef: unknown" — Reef is listed as unknown yet counted as checked, and the card claims "All clear."
- **Contract:** `contract.md` line 7 ("Healthy and critical rows count as checked; unknown rows do not") and line 11 ("Healthy/all-clear requires a nonempty list containing only healthy rows").
- **Counterexample:** Alder on the identical `gap` input returns "? unknown · 2 total · 1 checked · Not all clear" — matches contract exactly.
- **Impact:** An unread row is hidden inside an inflated checked count and a false all-clear — violates `honesty.md` rules 2, 7, and 8 directly.
- **Confidence:** High, reproduced in capture.
- **Acceptance test:** `summarize([{health:'healthy'},{health:'unknown'}])` must equal `{total:2, checked:1, state:'unknown', clear:false}`.

### Finding 3 — Sedge's empty-list case defaults to "healthy / All clear" instead of unknown
- **Input/state:** `cases.empty = []`.
- **Locator:** `sedge.js:3` — `const state = decisive ? decisive.health : 'healthy';` (fallback is `'healthy'`, not `'unknown'`).
- **Observation (reproduced):** Sedge's `empty` card: "■ healthy · 0 total · 0 checked · All clear · No rows."
- **Contract:** `contract.md` line 12 — "An empty list is unknown, zero total, zero checked, and not all-clear."
- **Counterexample:** Alder's `empty` card: "? unknown · 0 total · 0 checked · Not all clear · No rows" — matches contract.
- **Impact:** A card with nothing measured presents identically to a card that measured everything and found it healthy — the exact failure mode `honesty.md` rule 8 ("all-clear is earned") warns against.
- **Confidence:** High, reproduced in capture.
- **Acceptance test:** `summarize([])` must equal `{total:0, checked:0, state:'unknown', clear:false}`.

### Alder — supported, with one gap left unassessed
Alder's `summarize()` (`alder.js:1-6`) matches the contract on all 5 supplied cases (`mixed`, `reversed`, `gap`, `empty`, `clear` — see `evidence.json` views, confirmed against `alder.png`): checked excludes unknowns, critical takes precedence, empty→unknown/not-all-clear, order-independent via `.some()`/`.filter()`.
- **Unassessed (not in fixtures, not executed):** no case combines a critical row with an unknown row, or multiple unknowns, in the same card. Tracing the source suggests Alder would still handle these correctly (`.some()` finds critical regardless of position; `checked` filter is order-independent) — but this is a source-level read, not a reproduced capture, so I'm leaving it **provisional**.

### Not assessed / out of scope
- File integrity: `evidence.json` includes `sha256` hashes for each input file, but no hashing tool was available in this review pass, so those hashes were not recomputed against the files on disk — provenance of the capture rests on the supplied screenshots matching the supplied source, which I did cross-check manually and found consistent.
- Freshness/staleness, live measurement behavior, and event transitions are explicitly out of scope per `contract.md` line 5.
