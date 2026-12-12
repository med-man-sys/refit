---
name: honest-dashboard-review
description: Review whether a dashboard or status page represents its evidence honestly, including failed reads, missing values, stale data, critical conditions and aggregate health claims. Use for a requested truth-state review of monitoring UI; not a general visual audit or an implementation workflow. Experimental Refit prototype.
---

# Honest Dashboard Review

This is a read-only prototype inside the Refit repository. It is not an installed plugin component.
Review the relation between source evidence and displayed claims, rather than treating a green lint
report or polished screenshot as proof of correctness.

## Establish the evidence contract

Locate the data supplied to the page, its renderer/state mapping, and the visible output. Distinguish
a current measurement, cached last-known data, a failed read, something never measured, and history
that was never recorded. Identify what timestamps mean and the project's freshness threshold. If a
threshold or meaning is absent, mark it unresolved rather than choosing one without evidence.

For a recorded snapshot, compare times to the snapshot time, not the reviewer's wall clock. Check
units, finite numbers, valid zero values, future/invalid timestamps, and the provenance of derived
counts. A client-side label cannot establish that a service is healthy.

## Trace and challenge claims

Read [Refit's truth-state rules](../../skills/refit/references/honesty.md) for applicable invariants.
Apply them to the target's actual contract; do not impose an example's exact colours, labels or
ten-minute threshold on unrelated systems. In particular, inspect:

- Whether failure or absence produces an invented value or a healthy presentation.
- Whether a retained reading is visibly last-known, dated and distinct from a fresh measurement.
- Whether a known critical condition disappears when another reading becomes unknown or stale.
- Whether labels, shapes and values agree, and aggregate counts reconcile with displayed rows.
- Whether “all clear” requires complete, healthy evidence and avoids the empty-list case.

Reproduce with supplied fictional fixtures or isolated local copies when available. Test the same
claim against at least one counterexample: zero versus absent, current versus stale, a failed read
with cached data, or incomplete versus entirely healthy inputs. Avoid exercising production controls
or starting services for a read-only review. Preserve the user's explicit scope and authorization.

Use visual lint for rendered layout, names and contrast only. Behavior assertions and source/data
tracing are separate evidence. Without the inputs or a reproducible state, report the claim as
unverified; a screenshot alone usually cannot establish freshness or correctness.

## Report actionable findings

For each finding, provide the input/state, code location, observed UI, expected behavior under the
identified contract, user impact, confidence and a proposed acceptance test. Distinguish reproduced
defects, source-supported risks and unassessed cases. Retain an evidenced critical status even when
other fields cannot be checked. Do not guess an outage's cause from its appearance.

Before accepting the report, follow the [claim-verification pass](references/claim-verification.md).
Record a short evidence ledger for each finding: the exact claim, case/step, source locator,
observed result, counterexample and expected acceptance result. This is evidence for the reader,
not a reasoning transcript. A plausible finding is still provisional until its wording and test
have been checked against that evidence.

For a recorded native handoff, use the [structured output contract](references/structured-report.md).
Pass that reference and the artifact manifest to the reviewer. A trusted local runner
exports the completed tool result with `scripts/verified_report.py`; deliver that
report without rewriting its findings. If export is unavailable or fails, report the
validation limitation instead of presenting a verified final narrative.
In format 2 the reviewer supplies each complete expected state once in its case;
the exporter generates acceptance checks for every affected case and control.

Keep owner-system details and reports local unless the user requests sharing. Return findings and
scope limits; route an authorized repair through the existing Refit workflow. Do not silently turn
the review into a redesign or deployment.

## Optional Claude reviewer

The [read-only reviewer definition](claude-agents/evidence-verifier.md) is a companion
for isolated Claude Code trials. A packaged candidate places it in the plugin's
root `agents/` directory. It is not installed by this source-only prototype.

## Exercise the prototype

The [status pair](../../demo/patterns/README.md) uses shared fictional inputs and a fixed snapshot.
Both versions pass initial visual lint; only the corrected version passes the truth-state checks.
Use its source inputs and rendered output for a bounded practice review. The deterministic checks
validate that fixture contract, not the quality of every model review using this prototype.
