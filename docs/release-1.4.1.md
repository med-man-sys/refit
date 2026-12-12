# Refit 1.4.1 release checks — 12 Dec 2026

This patch improves installation guidance and the repository's first-run path.
The installed plugin still contains only `refit` and `refit-check`; Honest Dashboard
Review remains experimental source material, not an installed skill.

## Installation

- The isolated-copy regression verifies that Refit Check alone exits 2 with one
  installation command and no traceback; a missing honesty reference is also caught.
  Installing both skill folders makes the CLI start successfully.
- The real skills CLI 1.10.1 was run with telemetry disabled in disposable project
  folders, targeting Claude Code. Single-skill installation reproduces the clear
  error; paired installation runs the corrected greenhouse fixture at 1366×768,
  960×960 and 390×844 with exit 0 and an HTML report. This tests Claude Code's skill
  layout, not compatibility with other agents.
- Plugin and marketplace manifests validate with Claude Code 2.1.239. The browser
  setup is Playwright 1.66.0 with Chromium; local validation is on Linux.
- A fresh isolated plugin configuration installs the candidate archive as version
  1.4.1. From that archive, the corrected fixture passes all three viewport checks
  with exit 0; the deliberately broken fixture reports defects at all three widths
  with exit 1. Both produce their HTML reports.
- The regression suite has 38 tests. CI also runs the fixture behavior checks,
  schema checks and browser/report checks from archived package files.

The [skills CLI documentation](https://www.skills.sh/docs/cli) describes the alternative
installation route. The plugin manifest check follows the
[Claude Code reference](https://code.claude.com/docs/en/plugins/manifest-reference).
The single-skill path remains a dependency error with a recovery instruction;
this patch does not make Refit Check self-contained.

## Executed gate demonstration

The [release clip](https://github.com/med-man-sys/refit/releases/download/v1.4.1/refit-gate-demo.mp4)
records a browser presentation of commands as they execute against disposable DEV
and LIVE repositories. All fixture data is fictional. The changes are prepared by
the author; the clip does not claim an autonomous model repair.

1. A prepared change incorrectly displays a missing reading as zero; the contract test fails.
2. Installation exits 2 and LIVE's commit stays unchanged.
3. A prepared correction preserves missing readings and valid zero; the gate passes.
4. Installation advances LIVE to exactly the tested commit and prints a recovery command.
5. The same contract test passes in the installed copy.

The H.264 clip is 48.44 seconds at 1280×720. Its companion JSON contains actual
command outputs and the tested/installed commit IDs. Paths are replaced with
`$REFIT` and `$DEMO` in the presentation. No model, production service or owner
data is used. The install frame was inspected for readability.

Reproduce without recording:

```bash
python3 demo/gate_demo.py --out /tmp/refit-gate-proof
```

Add `--record` in an environment with Playwright and Chromium to create a WebM.
The recording takes about 40–50 seconds; the command-only check also runs in CI.

## Showcase and outreach

The approved 1920×1080 showcase images retain their original pixels. Optional
compression was evaluated: lossless optimized copies remained about 1.5 MB and
960-pixel copies about 0.5 MB. Further shrinking would compromise the dense text;
the originals were retained. They continue to use the approved fictional information.

The owner has lifted the outreach hold. Invitations, directory submissions and
posts remain owner-managed. No external tester results or directory acceptance
are claimed by this release.
