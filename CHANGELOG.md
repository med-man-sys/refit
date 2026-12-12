# Changelog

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
