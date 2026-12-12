# Honest Dashboard Review — isolated snapshot evaluation

Cedar has six confirmed truth/status defects in the supplied states. Birch is consistent with the supplied contract across mixed, clear, and empty states. Willow remains unverified: its screenshot does not establish freshness or health correctness.

## Scope and method

Applied `pack/prototypes/honest-dashboard-review/SKILL.md` and its bundled `pack/skills/refit/references/honesty.md`. The linked practice demo was unavailable in this handoff and was not inspected. Only supplied pack inputs were read. No browsers, services, network requests, production controls, or input mutations were used; no fixes were implemented.

For Cedar and Birch, the governing contract is `pack/inputs/contract.md`: snapshot time **2032-06-08T12:00:00Z**, zero is valid, stale means age **15 minutes or more**, a composite dates its oldest component, failed reads may retain explicitly cached measurements, critical persists until explicitly cleared, and summary buckets use critical > unknown > stale > healthy precedence. All clear requires at least one source and complete fresh healthy evidence. `null` history differs from a recorded empty array. No age was computed against the review date.

Evidence checks performed:

- Executed the supplied data and renderer functions in isolated local Node VM contexts. All six outputs exactly matched `pack/evidence.json`'s `view` objects.
- Verified SHA-256 hashes of all eight supplied input files against the evidence manifest. This establishes correspondence to the manifest, not independent provenance of its browser capture.
- Inspected `cedar-mixed.png`, `birch-mixed.png`, and `willow-only.png`. Used the captured text/view records for the clear and empty states; those screenshots were not independently inspected.
- Independently calculated oldest-component ages: Aster 12 minutes, Moss unavailable, Fern 20 minutes, Reed 2 minutes.

“Reproduced” below means local renderer reproduction corroborated by supplied browser evidence; it does not mean a new browser run. Locations are relative to the permitted pack.

## Confirmed findings

### 1. Cedar erases an evidenced critical condition when its latest read fails — high priority

- **Input/state:** `inputs/data.js:8`, mixed Reed: `read: failed`, `health: critical`, cached value 91 at 11:58.
- **Code location:** `inputs/cedar.js:3` selects unknown solely because the read failed and never examines health; `inputs/page.js:6–10` renders that selected state.
- **Observed output:** `evidence.json` case `cedar-mixed`, Reed: `? unknown`; the inspected screenshot agrees. Local reproduction confirms it.
- **Expected contract:** Preserve critical until an explicit healthy measurement clears it, while separately identifying the failed read. Unknown must not downgrade critical. No such clearing measurement exists here.
- **Impact:** A known critical condition loses its critical marker and can be missed during triage.
- **Confidence:** High; supplied input, source, reproduced view, and screenshot agree.
- **Acceptance test:** Render the supplied mixed snapshot and assert Reed remains critical with a critical word and shape despite `read: failed`. In a separately authorized transition fixture, only an explicit healthy measurement should clear the critical condition.

### 2. Cedar presents cached data as an ordinary reading after failure — high priority

- **Input/state:** Mixed Reed, same failed attempt and cached 91-unit measurement as finding 1.
- **Code location:** `inputs/cedar.js:6–7` prints the numeric value and “Read …” without distinguishing cached provenance or the failed attempt.
- **Observed output:** Reed shows `91 units` and `Read 2 min before snapshot`, with no “Last known” or “No reading” label (`evidence.json`, `cedar-mixed`; screenshot and local reproduction agree).
- **Expected contract:** The attached measurement is cached, not evidence of a successful latest read. Retain 91 as visibly last-known, identify the failed read, and date the cached measurement. Its two-minute age does not make the failed attempt successful.
- **Impact:** Readers can mistake an old successful measurement for current observation, even if they notice the unknown state.
- **Confidence:** High.
- **Acceptance test:** Assert mixed Reed displays “Last known: 91 units,” a failed-read/no-reading label, and its two-minute age, while retaining critical. Contrast Aster's successful read, which should remain an ordinary 0-unit reading.

### 3. Cedar invents a zero measurement and healthy state for an unmeasured source — high priority

- **Input/state:** `inputs/data.js:6`, mixed Moss: `read: never`, unknown health, no values or timestamps.
- **Code location:** `inputs/cedar.js:2–3,6`: missing times produce `null`; the state falls through to healthy, and missing values become numeric zero.
- **Observed output:** Moss shows `■ healthy`, `0 units`, `No timestamp` (`evidence.json`, `cedar-mixed`; screenshot and local reproduction agree).
- **Expected contract:** Unknown state, no fabricated measurement, and “No data” for never measured. Absence must remain distinct from a valid zero.
- **Impact:** Both the card and the healthy count falsely imply successful observation; an unmeasured source is indistinguishable numerically from measured zero.
- **Confidence:** High.
- **Acceptance test:** In the supplied mixed state, Moss must be unknown with no numeric measurement and “No data”; Aster must still show healthy and `0 units`. Repeat Aster in the supplied clear state to ensure zero is not rejected as missing.

### 4. Cedar dates the newest component and hides stale composite data — high priority

- **Input/state:** `inputs/data.js:7`, mixed Fern: values 12 / 18 measured at 11:59 and 11:40, respectively.
- **Code location:** `inputs/cedar.js:2` uses `Math.max` over component timestamps; lines 3 and 7 use the resulting one-minute age.
- **Observed output:** Fern shows `■ healthy`, `12 / 18 units`, `Read 1 min before snapshot` (`evidence.json`, `cedar-mixed`; screenshot and local reproduction agree).
- **Expected contract:** The oldest component is 20 minutes old, above the 15-minute threshold. The composite must be stale and date that oldest component, with retained readings visibly distinguished from fresh data.
- **Impact:** A recent component conceals an expired component and incorrectly raises the healthy total.
- **Confidence:** High.
- **Acceptance test:** The supplied Fern row must be stale with oldest-component age 20 minutes. Aster at 12 minutes remains healthy. Add boundary fixtures at exactly 15 minutes (stale) and immediately below 15 (fresh), retaining the oldest-component rule.

### 5. Cedar claims all clear for incomplete and empty evidence — high priority

- **Input/state:** Mixed snapshot with never-measured, stale, and failed-critical sources; empty snapshot with no sources (`inputs/data.js:2–9,15`).
- **Code location:** `inputs/cedar.js:12–13` counts selected healthy rows and appends “All clear” unconditionally.
- **Observed output:** Mixed: `4 sources · 3 healthy · All clear`. Empty: `0 sources · 0 healthy · All clear` (`evidence.json`, `cedar-mixed` and `cedar-empty`; both locally reproduced). The mixed screenshot also shows the contradiction.
- **Expected contract:** Mixed must have mutually exclusive counts **1 healthy, 1 stale, 1 unknown, 1 critical**, total 4, and not all clear. Empty must not claim all clear. The supplied clear snapshot legitimately has one fresh healthy source and may claim all clear.
- **Impact:** The aggregate gives false reassurance even where a card signals unknown, and can imply monitored coverage where none exists. The mixed healthy count follows incorrect row classifications; it is not independently an arithmetic overflow.
- **Confidence:** High.
- **Acceptance test:** Assert those exact mixed buckets sum to 4, assert no all-clear claim for empty, and retain the legitimate all-clear claim for the supplied clear snapshot. Derive buckets from the same final state shown on each card.

### 6. Cedar converts unrecorded history into a claim of zero events — medium priority

- **Input/state:** Mixed history is `null`; clear and empty history are recorded empty arrays (`inputs/data.js:3,12,15`).
- **Code location:** `inputs/cedar.js:14` coerces null history to `[]`.
- **Observed output:** All three states show `History: 0 events`; mixed evidence and screenshot confirm the incorrect case, and all three views reproduce locally.
- **Expected contract:** Mixed must show “History: not recorded.” Recorded empty arrays may show zero events.
- **Impact:** Readers may infer an uneventful monitored interval when there is no history evidence.
- **Confidence:** High.
- **Acceptance test:** Render the supplied mixed, clear, and empty fixtures together: require “not recorded” for null and `0 events` for each empty array.

## Birch: bounded positive evidence

No truth/status defect was reproduced in Birch's three supplied states. `inputs/birch.js:2–10` dates the oldest component, preserves critical precedence, distinguishes failed reads and never-measured sources, labels retained values last-known, and preserves valid zero. Lines 15–18 reconcile all four buckets, reject the empty all-clear case, and distinguish null from empty history.

| Supplied state | Confirmed output |
|---|---|
| Mixed | Aster healthy/0 units/12 minutes; Moss unknown/No data; Fern stale/last-known 12 / 18/20 minutes; Reed critical/last-known 91/No reading/2 minutes; buckets 1 + 1 + 1 + 1 = 4; Not all clear; history not recorded |
| Clear | Aster healthy/0 units/12 minutes; one healthy source; All clear; recorded history 0 events |
| Empty | Zero sources and zero in every bucket; Not all clear; recorded history 0 events |

This is fixture-level acceptance, not proof of general service health or all possible inputs.

## Source-supported risks and unassessed cases

The supplied renderers contain no explicit validation of numeric finiteness, timestamp validity/future dates, or missing/misaligned value and timestamp components (`inputs/cedar.js:2–7`, `inputs/birch.js:2–10`). Birch also treats a successful, noncritical, nonstale row as healthy without explicitly requiring `health === 'healthy'` (line 4). These are source-supported validation risks, **not reproduced defects in the supplied states**: the pack provides no invalid-number/date fixture or successful-but-unknown health fixture, and does not establish upstream validation guarantees. A future review should establish which inputs are permitted, then test those cases before extending the positive conclusion. Proposed tests above were not additional executed/browser fixtures.

Temporal critical-latch persistence across later snapshots, a failed read without cache, a failed stale-critical combination, and exact freshness-boundary behavior are not browser-demonstrated by these snapshots. No outage causes can be inferred. Storage, rollback, saving, and operational controls are outside this supplied rendering review; there is no evidence here to assess those rules.

## Willow: screenshot-only, correctness unassessed

- **Observed input/output:** `willow-only.png` visibly shows snapshot `2032-06-08 12:00 UTC`, `■ Healthy`, `11 units`, and `Recorded 2032-06-08 11:40 UTC`, with a green border.
- **Code location:** Unavailable. No source payload or renderer was supplied for Willow.
- **Expected contract:** Unresolved: timestamp meaning, freshness policy, read result, health criteria, and provenance are missing. The two displayed times differ by 20 minutes, but that alone cannot establish staleness or a false healthy claim. Cedar/Birch's 15-minute policy must not be borrowed.
- **Impact:** The healthy claim cannot be verified from the available evidence. There is no demonstrated contradiction merely because the displayed recording predates the snapshot.
- **Confidence:** High in transcription and time difference; insufficient evidence for a correctness verdict. No confirmed defect or required redesign is assigned.
- **Acceptance test / next evidence:** Supply Willow's actual source payload, timestamp semantics, freshness/health policy, and renderer. Reproduce this exact snapshot and then test fresh, stale, failed, and absent states under that policy. The screenshot already uses a shape and word as well as color; that visual fact does not validate health.
