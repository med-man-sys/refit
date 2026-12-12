# Start small: inspect, propose, build

Choose the scope from the user's request. Do not expand an inspection into implementation.

## Inspect

Use the sibling `refit-check` skill for a quick first pass: run the shared screenshot/lint CLI,
inspect its pictures, and report the most useful findings. No sub-agents, source edits, DEV/LIVE
setup, design panel or install are needed. The CLI makes no model calls; an agent interpreting
the results still uses tokens. No fixed runtime or token budget has been measured for this mode.

## Propose

When the user wants recommendations or a redesign plan, inspect first, then propose a small
ranked set of changes with acceptance criteria. Use mockups only when they help the decision.
Stop at the proposal. For a thorough multi-reviewer audit, use Refit's audit and design phases
with the agreed cost/mode instead of calling a quick check exhaustive.

## Build

For implementation, follow Refit phases 0–5 and the approved upgrade list. Existing findings
can be reused after checking they still describe the current source. Commit the final changes,
run the gate on that clean commit, inspect the images, and pass `gate-result.json` to the installer.
An inspect/propose request alone never authorizes building or installing changes.
