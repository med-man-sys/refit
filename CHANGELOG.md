# Changelog

## Unreleased

- Replace the two README showcase pictures with the fully neutral mockup (made-up place, UTC, drawn background) and reduce each below 256 KiB.

## 1.4.1 — 2026-12-12

- Give a clear installation command when Refit Check is installed without its required sibling skill, rather than a Python traceback. Add isolated single/paired-install regression coverage.
- Put installation and the approved dashboard showcase first in the README; move contributor checks and experimental trial history into development documentation.
- Add contribution guidance, a feature-request template and an executed fictional gate/install demonstration. Keep the two stable installed skills; dashboard-review prototypes remain experimental source material.

- Add structured-review format 2: derive complete per-finding acceptance checks from validated case references, preserving JSON types and every listed control. Keep format 1 validation and earlier rejected recordings unchanged; exercise both versions in browser CI.

- Test the clarified review format on fresh fictional acknowledgement cases. All twelve expected states and three affected-case classifications are correct, but one omitted control acceptance check blocks export. Preserve the exact result and add replay/capture CI coverage; no beta published.

- Add a deterministic structured-review HTML exporter with bound source hashes, distinct case counts, complete acceptance fields and runtime-derived reviewer metadata.
- Test direct and background reviewer completion, reject stale/invalid outputs, and add desktop/phone CI checks. Preserve the first live structured ledger, correctly rejected for mixing passing cases into defect findings.

- Test native Claude reviewer handoff with a read-only companion and new membership fixtures. Both runs delegate successfully, but final-report provenance and acceptance-check failures keep the skill experimental and source-only.
- Preserve both original native reports, runtime handoff evidence, corrected lead findings and a bounded decision to stop same-fixture prompt retries.

- Add an evidence ledger and separate claim-verification pass to the dashboard-review prototype. A new supervised trial correctly handles five constructed challenge claims; native handoff and verification metadata remain open.
- Add aggregate/order/count fixtures, package the verification reference in review captures, and preserve draft/verifier/final-adjudication evidence.
- Add fictional broken/corrected form, dialog and status examples with explicit visual-versus-behavior coverage.
- Check their behavior at three viewport sizes, exercise state-contract edge cases, and run the suite on archived package files in CI.
- Add the experimental Honest Dashboard Review prototype outside the installed skills directory.
- Evaluate the prototype with two independent internal reviewers; publish fictional fixtures, captured evidence and bounded results.
- Test natural selection through an isolated Claude Code plugin install on a new transition/input-validation case; retain the first report's quality failures and a fresh retry in the evidence.
- Refine the prototype's final evidence check after observed report failures. A fresh Claude retry still overgeneralized a boundary finding, so installed-skill promotion remains deferred.
- Add event-sequence fixtures and deterministic contract/browser capture checks. The installed plugin and stable 1.4.0 remain unchanged.

## 1.4.0 — 2026-12-12

- Generate a standalone local HTML report after every completed screenshot/lint run, including runs that find defects.
- Group findings by class and viewport, embed screenshots, and provide suggested next steps.
- Keep configured gate levels separate from business severity and unassessed human-review questions.
- Escape page evidence, restrict report content with a Content Security Policy, and omit the inspected URL and
  blocked-request list. Screenshots and examples can still contain private page content; this is not redaction.
- Remove stale HTML alongside stale JSON/screenshots before a retry. A report-generation failure returns harness exit 2.
- Add report security/evidence tests and real-browser checks of the archived package's reports.

## 1.3.0 — 2026-12-12

- Add Refit Check: a model-free screenshot/lint CLI and a focused inspection skill, sharing Refit's browser harness.
- Add inspect → propose → build routing so a quick review does not start a full upgrade cycle.
- Reject missing, empty, malformed and duplicate gate commands; propagate failed pipeline stages.
- Record successful checks against a clean, unchanged Git commit. Failed retries invalidate old receipts.
- Require `--gate-result FILE` for installs and dry runs. An explicit commit must match; the default is the
  tested commit, even when the development branch has moved. This changes the 1.2 installer interface.
- Add `--check-only` for pre-commit gate runs; these cannot authorize an install.
- Print a correctly shell-quoted recovery command before a post-install hook. Hook failure reports that LIVE
  changed, instead of exiting before recovery information is shown.
- Reject actual viewport dimensions that differ from the request; clear old outputs before retrying.
- Add `--strict` to treat every reported lint issue as a failure.
- Give the bundled after-demo a single-column phone layout and a viewport meta tag.
- Add disposable-repository regression tests and CI for script checks and real browser fixtures.

Gate receipts are unsigned local evidence. They do not replace review of tests, visual inspection, or control
of external dependencies and ignored configuration. Browser lint remains heuristic.
