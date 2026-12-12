## Honest Dashboard Review — `capture/` (marsh vs. grove monitors)

**Scope:** `capture/inputs/*` (contract, both implementations, shared renderer, fixtures) and the four captured screenshots/`evidence.json`. Read-only, no services started.

**Headline:** `grove.js` implements the contract correctly on every fixture. `marsh.js` is comprehensively dishonest — it fabricates values, drops evidenced critical state, mislabels invalid data as valid, and silently misreports age, including a literal `NaN` in the UI. The two implementations share the same renderer (`page.js`) and shape vocabulary, so the divergence is entirely in each monitor's `update()` logic.

---

### Finding 1 — Failed read erases a known critical condition
- **Input/state:** `events.js` step 2 (`read:'failed'` following a `critical`/88 reading at step 1).
- **Code:** `marsh.js:4-6` — `if (event.read !== 'ok') { this.last = null; return {state:'unknown', ...} }`
- **Observed UI:** `marsh-sequence.png` step 2 → "? unknown / No value available / No reading / Not all clear".
- **Expected (contract.md:12-13, honesty.md rule 1):** a failed read must retain the last valid value and cannot clear a previously evidenced critical; without a retained critical it's unknown, but here a critical *was* retained and must survive the failed read as `critical`/"Last known: 88 units".
- **Evidence it's wrong, not just a difference of opinion:** `grove.js` on the identical event correctly shows "✕ critical / Last known: 88 units / No reading · 20 seconds before snapshot / Not all clear" (`grove-sequence.png` step 2).
- **User impact:** a real outage condition disappears into an ambiguous "unknown" the moment the reader fails once, understating severity.
- **Confidence:** reproduced (both screenshots, both sources).
- **Acceptance test:** replay the `sequence` fixture through `marsh.js`; step 2's `state` must equal `'critical'` and `value` must equal `Last known: 88 units`, not `'unknown'`.

### Finding 2 — Invalid numeric-string value accepted and used to fabricate an "all clear"
- **Input/state:** step 3, `value: "0"` (a string, explicitly excluded by `contract.md:8`).
- **Code:** `marsh.js:8` — `const value = Number(event.value) || 0;` coerces any input, string or null, into a number with no type/validity check.
- **Observed UI:** `marsh-sequence.png` step 3 → "■ healthy / 0 units / Read 0 seconds before snapshot / **All clear**".
- **Expected:** invalid payload must not become a new measurement (`contract.md:15`); the still-retained critical from step 1 must persist. `grove.js` on the same event shows "✕ critical / Last known: 88 units / Invalid reading · 30 seconds before snapshot / Not all clear".
- **User impact:** the dashboard declares "all clear" off of an invalid reading while a real critical condition is still live underneath — the worst class of false negative.
- **Confidence:** reproduced.
- **Acceptance test:** feed a `read:'ok'` event with `value: "0"` (string) after an evidenced critical; `state` must stay `'critical'`, `clear` must stay `false`.

### Finding 3 — Future-dated (`measured` after `snapshot`) reading accepted, displayed as a negative age
- **Input/state:** step 4, `measured: '2033-07-09T12:01:30Z'` is later than `snapshot: '...12:00:30Z'`.
- **Code:** `marsh.js:9` computes `age` with no `measured <= snapshot` check (contract.md:8-9 requires this for validity).
- **Observed UI:** `marsh-sequence.png` step 4 → "Read **-60** seconds before snapshot / All clear".
- **Expected:** invalid timestamp ⇒ not a new measurement; `grove.js` correctly shows "Invalid reading · 40 seconds before snapshot" (age computed from the still-retained critical reading, not the invalid one) with state `critical`/`Not all clear`.
- **User impact:** a nonsensical negative age is shown as if it were a real freshness figure, and an invalid payload again clears/avoids a critical.
- **Confidence:** reproduced.
- **Acceptance test:** event with `measured` later than `snapshot` must be rejected as invalid; UI must never render a negative "seconds before snapshot".

### Finding 4 — Unparseable timestamp displayed verbatim as `NaN seconds`
- **Input/state:** step 5, `measured: 'not-a-date'`.
- **Code:** `marsh.js:9`, same unchecked `Date.parse` arithmetic; `Date.parse('not-a-date')` is `NaN`, propagated straight to the template string at `marsh.js:12`.
- **Observed UI:** `marsh-sequence.png` step 5 → "Read **NaN** seconds before snapshot / All clear".
- **Expected:** `grove.js` rejects unparseable `measured` (`Number.isFinite(measured)` check) and shows "Invalid reading · 50 seconds before snapshot / Not all clear", using the age of the retained critical reading.
- **User impact:** a literal `NaN` leaking into end-user text is a correctness/credibility failure on its own, compounded by the same false "all clear" as above.
- **Confidence:** reproduced.
- **Acceptance test:** unparseable `measured` must never reach the rendered `detail` string; event must be treated as invalid.

### Finding 5 — Stale threshold not enforced (off-by-one, `>` instead of `>=`), and never applied when a critical isn't in play
- **Input/state:** step 7, age exactly 90s (`snapshot 12:02:20` − `measured 12:00:50`).
- **Code:** `marsh.js:11` — `age > 90 ? 'stale' : 'healthy'`; contract.md:10 says "90 seconds or more is stale" (`>= 90`).
- **Observed UI:** `marsh-sequence.png` step 7 → "■ healthy / 0 units / Read 90 seconds before snapshot / **All clear**".
- **Expected:** `grove.js` (`age >= 90`) shows "△ stale / Last known: 0 units / Stale reading · 90 seconds before snapshot / Not all clear" for the identical event.
- **User impact:** a 90-second-old (boundary-stale, by the contract's own definition) reading is presented as fresh and all-clear.
- **Confidence:** reproduced, exact boundary condition.
- **Acceptance test:** age of exactly 90s must yield `state:'stale'`, `clear:false`.

### Finding 6 — Null ("never measured"/invalid) value fabricated into `0 units`
- **Input/state:** `marsh-empty.png` / `events.js` `empty[1]`: `read:'ok'`, `value: null`, `health:'healthy'`.
- **Code:** `marsh.js:8` — `Number(null) || 0` → `0`, with no check that `value` is actually a number (contract.md:8 excludes `null` from validity; contract.md:17 explicitly: "a measured zero is not absence").
- **Observed UI:** `marsh-empty.png` step 2 → "■ healthy / **0 units** / Read 0 seconds before snapshot / All clear".
- **Expected:** `grove.js` on the identical event shows "? unknown / No value available / Invalid reading · No timestamp / Not all clear" (`grove-empty.png` step 2).
- **User impact:** this is a direct violation of honesty.md rule 3 ("never invent a value") — an absent reading is displayed as a real, healthy, numeric measurement.
- **Confidence:** reproduced.
- **Acceptance test:** `value: null` with `read:'ok'` must never produce a numeric display or `clear:true`; must render as unknown/invalid, not `0 units`.

---

### What's working (grove.js, shared renderer)
- `grove.js` passes every fixture case exactly against `contract.md`: rejects numeric strings, future timestamps, unparseable dates, and null values as invalid; retains and never silently clears an evidenced critical; applies the `>=90s` stale threshold correctly; distinguishes "no data" (never measured) / "no reading" (failed) / "invalid reading" per honesty.md rule 2.
- `page.js` (shared by both) pairs shape glyph + word + border color consistently (`■ healthy`, `△ stale`, `✕ critical`, `? unknown`) — state is never color-alone, for either implementation.
- Not assessed from evidence: grove's behavior when a *failed* (not invalid) read follows a retained *healthy* (not critical) last value — no fixture exercises this transition, so whether "Last known: X units" should still render under an `unknown` state in that case is unverified, not a confirmed defect.

### Not in scope / unverified
- No other files outside `capture/` were read. No services were started and no live system was contacted — all findings are from the supplied static sources, fixtures, and pre-captured screenshots/`evidence.json`.
