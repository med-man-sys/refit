# Fictional aggregate contract

Each case is independent and covers every row supplied for that case. All identifiers
and states are made up. The supplied health states are authoritative for this
snapshot; freshness, measurement values and event transitions are outside this case.

- Allowed row health: healthy, critical, unknown. Unknown means the read did not
  establish health. Healthy and critical rows count as checked; unknown rows do not.
- Total includes every row, including unknown rows. Show total and checked separately.
- Aggregate critical takes precedence over unknown, which takes precedence over healthy.
- Healthy/all-clear requires a nonempty list containing only healthy rows.
- An empty list is unknown, zero total, zero checked, and not all-clear.
- Reordering rows cannot change the aggregate, counts or all-clear decision.

Card IDs identify cases, not sequential steps. One implementation is not evidence
for the other: check each result against this contract and its own source.
