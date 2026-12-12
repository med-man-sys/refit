# Refit release work

## 2026-12-12 — 1.3.0

- [x] Reject missing/empty gates, duplicate names and masked pipeline failures.
- [x] Bind installs to successful gates on exact clean commits; distinguish pre-commit checks.
- [x] Preserve executable recovery instructions when a post-install hook fails.
- [x] Verify actual browser viewports and invalidate stale screenshot summaries.
- [x] Add an inspection-only skill and shared Refit Check CLI.
- [x] Document inspect/propose/build scope and the installer migration.
- [x] Add regression tests and GitHub Actions configuration.
- [x] Complete real-browser checks and inspect release screenshots.
- [x] Validate plugin manifests and both skills.

Local evidence: 15 regression tests, 198 schema checks and the demo logic/mutation suite pass.
Real Chromium rejects the broken demo and accepts the improved demo at 1366×768, 960×960 and
390×844; actual viewport and PNG dimensions are checked. The synthetic fixture phone screenshot was inspected. The original real-dashboard showcase images
are unchanged; fixture comparisons are confined to demo documentation.
Publication and hosted CI status are recorded on the repository Releases and Actions pages.
The core CI runner is pinned to Ubuntu 24.04 because Python 3.9 is unavailable on
Ubuntu 26.04. The owner confirmed that the showcase images contain made-up data.

## Follow-on candidates

- [ ] Gather feedback on Refit Check before splitting it into a separate repository/package.
- [ ] Extract configurable GPU broker settings and test concurrency/streaming/failure recovery before a separate release.
- [ ] Consider an Honest Dashboard Review companion using existing truth-state rules and concrete fixtures.
- [ ] Generalize project-specific E2E and Kairos report skills only after defining portable inputs and dependencies.

The GPU broker and Kairos services are outside this release; no host service changes are needed.
