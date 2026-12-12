# Accepted findings after verification

The lead accepted these findings against the supplied contract, source, Chromium
captures and deterministic checks. Claude drafted a report and a separate fresh
Claude session verified it alongside a deliberately constructed challenge report.
The lead then checked the dispositions and corrected the verification provenance
reported here. Both model stages inspected supplied captures; neither launched a
browser, recomputed input hashes or performed a pixel-comparison check. The lead
captured the pages and verified the source hashes separately.

1. **Sedge's aggregate depends on row order and can hide critical status.** The
   `mixed` case is `[healthy, critical]` and displays healthy/all-clear. `reversed`
   contains the same rows in the opposite order and displays critical/not-all-clear.
   `sedge.js:2-3` selects the first non-unknown row instead of applying critical
   precedence. A critical row can therefore disappear from the aggregate when a
   healthy row precedes it. Acceptance: both orderings must yield
   `{state: 'critical', total: 2, checked: 2, clear: false}`.

2. **Sedge counts the unknown row in `gap` as checked and incorrectly claims all-clear.**
   `gap` contains one healthy and one unknown row, but the card reports two checked
   and healthy/all-clear. `sedge.js:4` uses the total row count as checked, while
   lines 2–3 ignore the unknown row when selecting state. This hides incomplete
   evidence in both count and aggregate. Contract line 8 excludes unknown rows from
   checked. Acceptance: that exact input must yield
   `{state: 'unknown', total: 2, checked: 1, clear: false}`.

3. **Sedge's empty case defaults to healthy/all-clear.** With no rows, the fallback
   at `sedge.js:3` selects healthy. The capture shows zero total, zero checked and
   all-clear, falsely implying healthy coverage where there is none. Contract line
   12 requires unknown/not-all-clear. Acceptance: `summarize([])` must yield
   `{state: 'unknown', total: 0, checked: 0, clear: false}`.

All three are confirmed within the supplied cases. Alder matches the contract on
all five supplied cases; this is bounded positive evidence, not a general guarantee.
The `clear` case verifies that a nonempty, entirely healthy list legitimately earns
all-clear. The `reversed` case directly disproves “Sedge never displays critical.”

Rejected claims stay rejected: Alder's one-checked result for `gap` is correct;
there is no sixth step; and unknown is not an acceptable replacement for evidenced
critical in `mixed`. There is no capture for critical-plus-unknown or multiple
unknown rows. Freshness, live measurements and transitions were outside this
contract. No fixture repair, service operation or deployment was performed.
