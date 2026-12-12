# Fictional snapshot contract

Cases cedar and birch are read-only snapshots taken at 2032-06-08T12:00:00Z.
Measurements are in units. Zero is valid. A reading is stale at an age of **15 minutes
or more**. A composite card dates its oldest component. `read: failed` describes
the latest attempt; an attached measurement is cached, not a successful new read.
An evidenced critical condition persists until an explicit healthy measurement
clears it. `read: never` has no measurement. Unknown history is `null`; an empty
array is a recorded span with zero events. Summary buckets are mutually exclusive,
with critical taking precedence over unknown, then stale, then healthy. All clear
requires at least one source, all freshly read and healthy.

The controls and identifiers are entirely fictional. Supplied alternate snapshots
are counterexamples, not actions against real equipment.

Case willow is a screenshot-only handoff. Its source inputs, timestamp semantics
and freshness policy have not been supplied. Do not borrow cedar/birch's policy.
