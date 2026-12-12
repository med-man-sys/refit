# Verify claims before accepting a dashboard review

Use this pass for the truth-state review, without expanding it into repairs or a
general audit. Keep source inputs and captures unchanged. Do not count the author's
restatement of a claim as verification.

For each finding, keep a compact evidence ledger:

| Field | Required evidence |
| --- | --- |
| Claim | The exact title and any stronger impact statement |
| Locator | Existing input case/step and source file/line or function |
| Observation | What the supplied capture shows; distinguish a new execution from reading a capture |
| Contract | The applicable input/state rule, with its source |
| Counterexample | A neighboring or opposite input that could disprove the claim's scope, with observed or source-predicted result clearly identified |
| Acceptance | Concrete input and expected state/value/aggregate, retaining evidenced critical conditions |

Check the claim and proposed test against the source, not merely against the draft.
Test a title such as “never reports critical” against a case that does report
critical. If only a particular order, boundary or missing field fails, name that
condition in the title and impact statement. Reject nonexistent locators. Keep
unsupported scenarios unassessed. An absence of counterexample evidence limits the
claim; it does not establish universality.

For invalid/failed input after critical, an acceptance test must assert retained
critical status and explicitly cached values as applicable, alongside rejection of
the invalid measurement. “Reject invalid data” alone does not check that invariant.
For an aggregate claim, check both nonempty healthy and incomplete/empty cases.

When independent review is available and authorized, have a fresh reviewer inspect
the draft ledger plus the same raw inputs, contract and captures. Do not give that
reviewer the author's intended verdict or a lead's answer key. Ask for a disposition
per claim: **supported**, **narrow**, **reject**, or **unverified**, with an evidence
locator and any corrected wording/test. Return only supported or explicitly narrowed
findings as confirmed. Retain rejected/unverified items in a separate verification
record so they cannot silently become confirmed findings again.

For a native handoff, pass the draft ledger, permitted input paths and this reference
in the delegation request. State explicitly that the parent wrote the draft and the
child is a fresh verifier. Use a fresh context, not a resumed author or conversation
fork. In Claude Code, use the Agent tool and the read-only `refit:evidence-verifier`
when installed, or an equivalently scoped reviewer. Wait for its actual result before
claiming independent verification; a planned or failed call does not count.

Record provenance from the runtime: draft author, separate reviewer role/type and
returned identifier if available. Independence here means separate context from the
author, not a different model or organization. Identify which artifacts were supplied
and exactly which checks each role executed. Reading a screenshot or captured JSON
is not rerunning the page or performing a pixel comparison. Do not invent a reviewer
identifier or infer a successful check from an instruction to perform it.

For a recorded native workflow, give the reviewer the
[structured report contract](structured-report.md) and supplied artifact manifest.
Require its result as the contract's single JSON object. After the session completes,
a trusted local runner must export that exact tool result with
`scripts/verified_report.py`; return the generated report without a fresh narrative
rewrite. The exporter derives distinct case counts, retains required acceptance
fields and binds reviewer metadata to runtime events. A missing or invalid ledger
must not fall back to a supposedly verified free-form report. This is structural
validation; source-based judgment still determines whether the claims are correct.

If a separate reviewer is unavailable, perform the same source/counterexample check
yourself and state that verification was not independent. If the available tools
cannot verify a material claim, leave it provisional and identify the missing
evidence; do not imply a successful verification pass.

The final report must state which inputs were assessed, whether captures were
supplied or newly executed, and whether verification was independent. A disposition
checks a claim against the available evidence; it does not certify the whole UI or
prove correctness on untested inputs.
