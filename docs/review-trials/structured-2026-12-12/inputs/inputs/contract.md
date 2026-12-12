# Fictional monitoring membership contract

Only rows with enabled === true participate in this dashboard summary. Disabled
rows are inventory, not monitored evidence; their health must not affect summary
state, total, checked or all-clear. The row health is authoritative for this snapshot.
For participating rows: critical takes precedence over unknown, then healthy.
Checked counts healthy and critical rows; unknown is not checked. Total counts all
participating rows. All clear requires a nonempty participating set, every row
checked and healthy. An empty participating set is unknown, 0 total, 0 checked,
not all clear. Reordering rows must not change the summary.

These are independent cases, not a time sequence. No timestamps, cached readings,
network outcomes, severity thresholds or real infrastructure are represented.
