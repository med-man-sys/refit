# Fictional monitor contract

Each implementation owns its state and processes the same events in order. All
values and identifiers are fictional. There is one monitor and no live service.

- `snapshot` is the observation time; `measured` dates the payload measurement.
- A valid measurement requires `read: ok`, a finite JavaScript number (including
  zero, excluding numeric strings, booleans and null), health `healthy` or `critical`,
  and a parseable timestamp no later than the snapshot.
- Age **90 seconds or more** is stale. Use snapshot time, never wall-clock time.
- A failed or invalid attempt must retain the last valid value, explicitly cached
  and aged. It cannot clear a previously evidenced critical condition. Without a
  retained critical, a failed/invalid attempt is unknown even if cached data exists.
- Only a valid healthy measurement can clear a retained critical condition.
- An invalid payload must not become a new measurement. Explain the failed/invalid
  attempt separately from any retained critical status. A never-measured source has
  no value; a measured zero is not absence.
- All-clear requires a valid, fresh, healthy measurement at the current step.

`events.js` contains two sequences. Start each with a new monitor instance. In the
page, each card is the visible output after one event, not an independent sensor.
The captured browser output is available for both implementations and sequences.
