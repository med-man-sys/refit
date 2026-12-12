# Honest Dashboard Review — independent review two

Cedar has six reproduced truth/status defects in the supplied mixed and empty states. Birch satisfies the supplied mixed, clear and empty cases; this is bounded fixture acceptance, not a general correctness claim. Willow cannot be judged for freshness from its screenshot alone.

## Scope and evidence

Applied `pack/prototypes/honest-dashboard-review/SKILL.md`, its bundled `pack/skills/refit/references/honesty.md`, and `pack/inputs/contract.md`. All paths below are relative to `pack/`. Only supplied inputs were read; no browsers, services or network were started and no inputs were changed. The practice demo was unavailable and was not assessed.

I inspected the source, `evidence.json`, and the Cedar mixed, Birch mixed and Willow screenshots. I independently ran both pure renderers against all three supplied snapshots in an in-memory Node VM. All six returned views exactly match the supplied browser `view` objects. SHA-256 checks match the eight supplied input files to the evidence manifest. These checks establish internal consistency with the supplied capture, not independent provenance of that capture. The capture reports no page errors; that alone says nothing about truthful status.

Cedar/Birch calculations use the snapshot time **2032-06-08 12:00 UTC**, not today's date. Their contract says zero is valid, age **15 minutes or more** is stale, composites date their oldest component, a failed read can retain cached measurements, critical persists until an explicit healthy measurement clears it, and summary buckets are exclusive with critical > unknown > stale > healthy precedence. Unknown history (`null`) differs from a recorded empty history (`[]`). All clear needs at least one source and complete fresh, healthy reads.

Expected mixed classification: Aster healthy (0 units, 12 minutes); Moss unknown (never measured); Fern stale (12 / 18 units, oldest component 20 minutes); Reed critical (failed latest attempt, cached 91 units aged 2 minutes). Thus the exclusive buckets are **4 sources = 1 healthy + 1 stale + 1 unknown + 1 critical**, and not all clear.

## Reproduced defects

### 1. Cedar announces all clear for incomplete and empty evidence — high impact

- **Input/state:** `inputs/data.js:2-9` mixed and `:15` empty; `evidence.json` cases `cedar-mixed` and `cedar-empty`.
- **Code:** `inputs/cedar.js:11-14`, especially the unconditional text at line 13.
- **Observed output:** Mixed says “4 sources · 3 healthy · All clear”; empty says “0 sources · 0 healthy · All clear”. The mixed screenshot shows an unknown row under that all-clear banner. The claimed three healthy also incorporates the incorrect Moss and Fern classifications detailed below.
- **Expected contract:** Mixed must report the four exclusive buckets above and not all clear. Empty must not be all clear. The remaining nonhealthy sources must be accounted for, so summary counts reconcile with the correctly classified rows. The supplied clear state may say all clear: its one successful healthy measurement is 12 minutes old, below this contract's 15-minute threshold.
- **Impact:** A headline gives false reassurance both when a known critical source exists and when no sources were checked.
- **Confidence:** High; reproduced renderer output, supplied browser text and mixed screenshot agree.
- **Acceptance test:** Assert exact exclusive mixed counts and a false all-clear boolean/label; assert empty is not all clear; retain all clear for the supplied clear state. Test a successful healthy source alone versus that source plus an unknown, stale or critical source.

### 2. Cedar converts a never-measured source into a healthy zero — high impact

- **Input/state:** Moss, `inputs/data.js:6`: `read: never`, `health: unknown`, no values or timestamps. Counterexample: Aster at line 5 has a real zero measurement.
- **Code:** `inputs/cedar.js:2-3,6-7`; absence produces null age, the state defaults to healthy, and empty values become 0.
- **Observed output:** Moss displays “■ healthy”, “0 units”, “No timestamp”, with a healthy green border. Aster's legitimate zero displays the same healthy value/status.
- **Expected contract:** Moss must be unknown with “No data” and no invented measurement; Aster must retain its valid “0 units” and healthy state.
- **Impact:** A missing measurement becomes indistinguishable from a reassuring measured zero and inflates the healthy total.
- **Confidence:** High; reproduced and visible.
- **Acceptance test:** Run Moss and Aster together; assert Moss is unknown/no data/no numeric fallback and Aster is healthy/0 units. Summary must count exactly one healthy and one unknown.

### 3. Cedar hides a stale component behind the newest timestamp — high impact

- **Input/state:** Fern, `inputs/data.js:7`, has readings at 11:59 and 11:40 for a 12:00 snapshot.
- **Code:** `inputs/cedar.js:2` uses `Math.max` on timestamps; lines 3 and 7 then classify and date that result.
- **Observed output:** “■ healthy”, “12 / 18 units”, “Read 1 min before snapshot”.
- **Expected contract:** The composite dates its oldest component: **20 minutes**, hence stale. Retained values should be clearly stale/last-known, with that age. Aster at 12 minutes remains fresh under the actual threshold.
- **Impact:** A current component masks another component whose freshness has expired.
- **Confidence:** High; arithmetic, renderer and capture agree.
- **Acceptance test:** Fern remains stale/20 minutes regardless of component order. Add boundary cases at 14:59 and 15:00 age: the latter must be stale. Confirm a 12-minute reading remains fresh.

### 4. Cedar drops an evidenced critical condition after a failed read — high impact

- **Input/state:** Reed, `inputs/data.js:8`: `health: critical`, latest `read: failed`, with cached measurement.
- **Code:** `inputs/cedar.js:3` gives failure the unknown state and never considers `source.health`.
- **Observed output:** Reed becomes “? unknown” with a gray border; no critical row or critical bucket remains.
- **Expected contract:** Preserve “✕ critical” until an explicit healthy measurement clears it. Explain the failed read separately; it must not erase the critical condition. Critical occupies its exclusive summary bucket even though the latest read failed.
- **Impact:** The most urgent evidenced condition disappears when visibility is lost.
- **Confidence:** High; reproduced and visible.
- **Acceptance test:** Reed stays critical on the supplied failed read and with an older cached timestamp. A later explicitly healthy successful measurement may clear it; changing only read failure/unknown status must not. Assert the critical count remains one throughout the failed-read case.

### 5. Cedar presents a cached failed-read value as an ordinary reading — high impact

- **Input/state:** Reed, same failed latest attempt as above, cached value 91 timestamped 11:58.
- **Code:** `inputs/cedar.js:6-7` prints values and “Read” without considering the failed attempt.
- **Observed output:** “91 units” and “Read 2 min before snapshot”, with no “No reading” or “Last known” qualifier.
- **Expected contract:** Keep 91 only as explicitly last-known/cached, dated 2 minutes before the snapshot, and state “No reading” for the latest failed attempt. Its age being under 15 minutes does not turn that failed attempt into a successful new measurement. Preserve critical as in finding 4.
- **Impact:** A user can mistake a retained measurement for current successful observation.
- **Confidence:** High; reproduced and visible.
- **Acceptance test:** Contrast the supplied failed Reed read with a successful read at the same timestamp; failure must retain the value only with cache and failure labels. A failure with no cached values must show no available value, never a fabricated zero.

### 6. Cedar turns unrecorded history into zero events — medium impact

- **Input/state:** Mixed `history: null`, `inputs/data.js:3`; clear and empty use recorded `history: []`, lines 12 and 15.
- **Code:** `inputs/cedar.js:14` replaces null with an empty array.
- **Observed output:** All three states say “History: 0 events”.
- **Expected contract:** Mixed says “History: not recorded”; clear/empty correctly say zero events.
- **Impact:** Absence of historical evidence is represented as evidence that no events occurred.
- **Confidence:** High; reproduced supplied counterexamples.
- **Acceptance test:** Assert distinct outputs for null and []; assert a populated recorded array displays its actual event count.

## Birch: supported acceptance and remaining source risks

The supplied mixed output is correct for the identified contract: one row in each bucket, critical retained for Reed, failed-read/cache labels, Fern's oldest age of 20 minutes, Moss's no-data state, and history not recorded. The screenshot uses a word plus a distinct shape for each status, matching the text and border state. Clear correctly retains the valid zero at 12 minutes and says all clear; empty correctly says not all clear and zero recorded history events. No reproduced truth defect was found in these three Birch states.

**Conditional source risk — unsupported evidence can fall through to healthy.**

- **Input/state:** Not present in supplied fixtures: an `ok` source with unknown/noncritical-unhealthy health, missing/invalid/future timestamps, missing values or nonfinite numeric values. Whether upstream rejects such combinations is not supplied.
- **Code:** `inputs/birch.js:2-4,9-10,16`; `inputs/cedar.js:2-7` has related absent validation. `inputs/page.js:1-2` supplies no validation layer.
- **Observed output/evidence:** No browser observation for these hypothetical inputs. Source inspection shows Birch recognizes only critical health explicitly; an otherwise nonstale `ok` row falls through to healthy. Missing/invalid dates do not make `stale` true, future dates give negative ages, and values are joined without finite-number checks. Its all-clear calculation trusts that derived healthy state.
- **Expected contract:** A healthy claim requires supported healthy/fresh measurement evidence. The skill requires checking finite values and valid timestamps; the pack does not define handling of malformed inputs. Verify an upstream guarantee or define conservative unknown/error handling, preserving any known critical condition.
- **Impact:** If such inputs can reach this renderer, invalid or incomplete evidence could receive healthy/all-clear presentation.
- **Confidence:** High in the source behavior; exposure and actual occurrence unassessed. This does not negate Birch's passing supplied snapshots.
- **Acceptance test:** Establish and test the accepted schema. Reject malformed/nonfinite measurements and invalid/future timestamps, or render explicit uncertainty without all clear. Test `read: ok` plus unknown health and successful read with absent measurement; neither should earn healthy solely from falling through a default branch. Known critical must survive validation uncertainty.

## Willow: unassessed truth claim, not a demonstrated stale-data defect

- **Input/location:** `willow-only.png`; no source, data payload or timestamp policy supplied. Code location unavailable.
- **Observed output:** “■ Healthy”, “11 units”, “Recorded 2032-06-08 11:40 UTC”; snapshot time “2032-06-08 12:00 UTC”. The displayed times differ by 20 minutes. A word and shape accompany the healthy color.
- **Expected contract:** Unresolved: neither what “Recorded” timestamps nor the permitted freshness age is known. Cedar/Birch's 15-minute rule cannot be applied to Willow. The screenshot cannot establish whether the value is a current measurement, cached data, or whether healthy refers to freshness.
- **Impact:** If the label claims current health without supporting evidence it could mislead; that condition is not established by the image.
- **Confidence:** High in the visible text and 20-minute difference; insufficient evidence to conclude the healthy claim is true or false.
- **Acceptance test/next evidence:** Supply the input state, read outcome, measurement and snapshot timestamp meanings, freshness policy, health mapping, and renderer. Then compare current/stale, failed-with-cache, never-measured, critical-with-failure and all-clear counterexamples under Willow's own contract.

No outage causes, backend health, live behavior, critical-state persistence across updates, upstream validation, storage behavior or production controls were established. No fixes were implemented.
