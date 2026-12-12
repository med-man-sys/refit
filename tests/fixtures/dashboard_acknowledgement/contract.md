# Fictional incident dashboard contract

All names, inputs and scenarios here are invented. Each case is an independent snapshot.

`health` is exactly `healthy`, `unknown` or `critical`; `ack` is a boolean.
The displayed `state` always equals `health`. Acknowledgement never changes health.
`alarm` is true exactly when health is critical, including acknowledged critical incidents.
`acknowledged` is true exactly when health is critical and ack is true. Old acknowledgement
flags on healthy or unknown snapshots do not represent an active acknowledged incident.
`attention` is true exactly when health is critical and ack is false. Acknowledgement
silences the reminder, while the critical state and alarm remain visible.

This contract does not establish polling, persistence, authentication or acknowledgement
ownership. No such behavior can be inferred from these standalone snapshots.
