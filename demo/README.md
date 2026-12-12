# Synthetic test fixture: greenhouse monitor

`before.html` is a made-up greenhouse monitor with the kinds of defect Refit finds on real dashboards. `after/` is the
same page after a lite Refit run: three auditors, a sceptic pass, and three upgrades built and installed one at a time
(U01 to U03, after U00 set up the gate).

This is a small made-up example for testing the checker, **not the real dashboard design**.
The real project's screenshots remain in the main README.

| Deliberately broken fixture | Corrected fixture |
| --- | --- |
| ![Synthetic greenhouse fixture with overlapping labels and a falsely reassuring sensor status](screenshots/before.png) | ![Corrected synthetic fixture with explicit missing data and readable status labels](screenshots/after.png) |

- `after/index.html`: the page. It shows a fixed snapshot of made-up data, and says so.
- `after/logic.js`: every decision the page draws (states, words, ages), kept out of the page so that it can be tested.
- `after/tests/test_logic.js`: 39 named assertions about the logic and the page, and a self-test that feeds 121
  deliberately wrong versions of the logic and the page to them. Each wrong version must fail exactly the assertions
  named for it. Plain Node, no dependency.
- `after/tests/lint.json`: the lint's hard list for this page, which holds every class of the lint.

The comments in `after/` name the run's upgrades (U00 to U03), its rulings and sections of its decisions document.
Those files are not included. Version 1.3 adds a viewport meta tag and a single-column layout below 600px;
the original run predates these small responsive improvements.

After the virtual-environment setup in the main README, run from the repository root:

```bash
node demo/after/tests/test_logic.js
.venv/bin/python refit-check "file://$PWD/demo/before.html" --driver playwright --offline --strict --out /tmp/refit-demo --name before
.venv/bin/python refit-check "file://$PWD/demo/after/index.html" --driver playwright --offline --strict --out /tmp/refit-demo --name after
```

What the lint reports on `before.html` at 960x960, and what changed in `after/`:

| Found | Example on the page | Fixed by |
| --- | --- | --- |
| text_under_min_px | 10 px footer | 12 px at the smallest |
| text_low_contrast | grey #55665b on #1c241f is 2.6:1 | #9fb7a7, over 7:1 |
| text_contrast_unproven | header text on a gradient | a solid ground |
| text_overlap | "sensor offline" drawn over "OK" | each line has its own place |
| text_outside_window, page_wider_than_window | a 2100 px event log | a dated list, newest first, that wraps |
| text_clipped | "north irrigation…" | the name wraps |
| small_target | a 16 px close button | the button goes: it did nothing |
| unnamed_control | an empty icon button | the button goes: it did nothing |
| img_without_alt | the pump icon, whose file is missing | the broken icon goes; the card says "stopped 13:12" |
| resource_failed (Playwright driver only) | the same missing icon file | the broken icon goes |
| js_errors | updateClock is not defined | the dead calls are removed |
| blocked request (listed by the Playwright driver only) | a web font from a CDN | no outside request |

The lint cannot see the worst defect of `before.html`: zone B shows a green **OK** for a sensor that has never
answered. The audit's "data truth" lens and `references/honesty.md` catch that kind. The after page shows "?" and
"no reading", says that the sensor is offline, and that no good reading was recorded.

## Replay the check

The [release attachments](https://github.com/med-man-sys/refit/releases/tag/v1.3.0) include a short MP4 and
`refit-walkthrough.html`, an interactive offline walkthrough. Download the HTML and open it in a browser:
use the three step buttons or play the 36-second replay. Both show actual checks of the released fixtures.
The corrections were prepared in advance; neither asset claims the CLI automatically repairs pages.

To regenerate from the current repository (the generator was added after the 1.3.0 ZIP), use the environment
above plus Node.js on PATH. Choose an output folder that does not already exist:

```bash
.venv/bin/python demo/walkthrough.py --out /tmp/refit-walkthrough
```

Add `--source /path/to/unpacked/refit-1.3.0` to check an unpacked release instead. The generator runs the
public CLI against both fixtures, checks all six actual viewport and PNG dimensions, and runs the fixture's
behaviour tests. It writes the HTML, screenshots, reports, raw logs and `evidence.json` with source hashes.
The HTML embeds the screenshots and needs no network connection or model calls. The HTML and evidence JSON
omit local paths; raw CLI logs and per-page JSON can contain paths, so review them before sharing.

## Additional patterns

The [form, dialog and status examples](patterns/README.md) extend this synthetic demo with keyboard,
validation and evidence checks. Their broken versions deliberately distinguish visual lint findings
from defects that require behavior tests or a data-truth review. They were added after release 1.4.0.
