## Review of ./capture — Marsh vs Grove monitor

Both pages (`marsh.html`, `grove.html`) render the same `events.js` sequences through `page.js`, using an identical shape/color/word legend (`style.css`, `page.js:5`), so presentation primitives are sound. The divergence is entirely in each `Monitor.update()` logic. **Grove's implementation matches `contract.md` in every traced case. Marsh's does not** — it is unsafe to trust Marsh's on‑screen health claims as data changes. Findings below are reproduced directly from the supplied `events.js`/`evidence.json`, cross-checked against the contract and confirmed in the screenshots.

### 1. A failed read erases a known critical condition
- **Input/state:** `marsh-sequence` step 2 — prior step was a valid, fresh `critical` (88 units); this event is `read: "failed"`.
- **Code:** `marsh.js:4-7` — any `event.read !== 'ok'` sets `this.last = null` and returns `state: 'unknown'` unconditionally.
- **Observed:** card shows `? unknown / No value available / No reading / Not all clear` (screenshot `marsh-sequence.png`, step 2).
- **Expected:** contract — "a failed/invalid attempt... cannot clear a previously evidenced critical condition." Grove shows the contract-correct behavior for the identical event: `✕ critical / Last known: 88 units / No reading · 20 seconds before snapshot / Not all clear`.
- **Impact:** an operator sees a critical incident silently become "unknown" the instant the sensor has one failed poll — the known problem disappears from the board.
- **Confidence:** high (reproduced from supplied fixture, confirmed in screenshot and code).
- **Acceptance test:** replay `events.sequence[1]` after `events.sequence[0]`; assert state stays `critical` with `Last known: 88 units`, not `unknown`.

### 2. Invalid payload types are accepted as valid measurements, clearing the critical and declaring all-clear
- **Input/state:** step 3, `value: "0"` (a numeric **string**, excluded by contract), `health: "healthy"`.
- **Code:** `marsh.js:8` — `Number(event.value) || 0` silently coerces any input (strings, null) to a number with no type/finite check.
- **Observed:** `■ healthy / 0 units / Read 0 seconds before snapshot / All clear`.
- **Expected:** contract — a numeric string is not a valid measurement and "must not become a new measurement"; the retained critical must persist. Grove: `✕ critical / Last known: 88 units / Invalid reading · 30 seconds before snapshot / Not all clear`.
- **Impact:** a malformed payload (e.g., a stringified sensor value) can flip the dashboard straight from critical to a false all-clear.
- **Confidence:** high.
- **Acceptance test:** feed a `value` of type string; assert it never satisfies "valid measurement" and never changes `clear` to true.

### 3. Future-dated ("impossible") measurement accepted, exposing a negative age and clearing the critical
- **Input/state:** step 4, `measured` is 60s **after** `snapshot`.
- **Code:** `marsh.js:9` computes `age` with no `measured <= now` check.
- **Observed:** `■ healthy / 0 units / Read -60 seconds before snapshot / All clear`.
- **Expected:** contract requires "a parseable timestamp no later than the snapshot" for validity. Grove: `✕ critical / Last known: 88 units / Invalid reading · 40 seconds before snapshot / Not all clear`.
- **Impact:** besides wrongly clearing the critical, a raw negative age ("-60 seconds") is leaked straight into the UI — an internally nonsensical number presented as if it were a normal reading.
- **Confidence:** high.
- **Acceptance test:** feed `measured > snapshot`; assert invalid/unknown, never a displayed negative age.

### 4. Unparseable timestamp leaks `NaN` into the UI and still clears the critical
- **Input/state:** step 5, `measured: "not-a-date"`.
- **Code:** `marsh.js:9` — `Date.parse('not-a-date')` is `NaN`, propagated into `age` with no guard.
- **Observed:** `■ healthy / 0 units / Read NaN seconds before snapshot / All clear`.
- **Expected:** contract requires a parseable timestamp for validity. Grove: `✕ critical / Last known: 88 units / Invalid reading · 50 seconds before snapshot / Not all clear`.
- **Impact:** literal `NaN` text rendered to users is a correctness tell on its own, compounding the same false all-clear as above.
- **Confidence:** high.

### 5. Staleness threshold is off by one at the boundary, and stale data is never distinguished from fresh
- **Input/state:** step 7, `age` is exactly 90s (contract: "90 seconds or more is stale").
- **Code:** `marsh.js:11` — `age > 90 ? 'stale' : 'healthy'` (strict `>`, should be `>=`).
- **Observed:** `■ healthy / 0 units / Read 90 seconds before snapshot / All clear` — identical presentation to a genuinely fresh 0s-old reading.
- **Expected:** Grove at the same step: `△ stale / Last known: 0 units / Stale reading · 90 seconds before snapshot / Not all clear`.
- **Impact:** this is rule 4 of the honesty contract ("stale data says so") failing outright — Marsh has no reachable stale state in this dataset and presents month/old-looking cached values as current with no age distinction in shape or clear-status.
- **Confidence:** high.
- **Acceptance test:** feed `age = 90` exactly; assert `stale`, not `healthy`, and `clear: false`.

### 6. A `null` value (no data) is invented as "0 units" and declared all-clear
- **Input/state:** `marsh-empty` step 2 — `read: "ok"`, `value: null`.
- **Code:** `marsh.js:8` — `Number(null)` evaluates to `0`, so `Number(null) || 0` yields `0` rather than being rejected.
- **Observed:** `■ healthy / 0 units / Read 0 seconds before snapshot / All clear`.
- **Expected:** contract — "a never-measured/absent value has no value; a measured zero is not absence," and rule 3 "never invent a value." Grove for the same event: `? unknown / No value available / Invalid reading · No timestamp / Not all clear`.
- **Impact:** this is the most serious category of bug under the honesty rules — a genuinely absent reading is fabricated into a specific, confident-looking number and an all-clear.
- **Confidence:** high.
- **Acceptance test:** feed `value: null` with `read: "ok"`; assert the result is `unknown`/"No value available", never a numeric reading.

### What checked out fine
- Shape + color + word are applied consistently and never color-alone, in both apps (`page.js:5`, `style.css:5-6`) — rule 6 holds.
- The "never" vs "failed" wording distinction ("No data" vs "No reading") is correctly implemented in Marsh's ternary (`marsh.js:6`) even though the surrounding state logic is broken — the words themselves don't conflate the two absence types.
- Grove satisfies every traced contract rule across both sequences: retains/ages the critical correctly, rejects all four classes of invalid payload (string value, null value, future timestamp, unparseable timestamp), only clears on a valid fresh healthy read (step 6 in both fixtures), and correctly flags the exact-90s reading as stale with `clear:false`.

### Net assessment
If Marsh is (or resembles) the production dashboard's logic, **its health claims cannot be trusted whenever the underlying data is anything other than a clean, valid, on-time "ok" payload.** In the 7-step sequence it declares "All clear" 5 times where only 1 (step 6) is contractually earned — including immediately after a real critical reading, using string-typed values, future timestamps, unparseable timestamps, and a stale (expired) reading. It also fabricates a "0 units" reading from a `null`/no-data payload. Grove's logic, by contrast, reproduces the contract correctly on every supplied fixture. This review only traces the supplied evidence in `./capture`; no services were started and nothing was changed.
