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

Run the tests and the lint from this folder:

```bash
node after/tests/test_logic.js
python3 ../skills/refit/scripts/refit_shots.py "file://$PWD/before.html" --sizes 1366x768,960x960 --offline --out /tmp/refit-demo --name before
python3 ../skills/refit/scripts/refit_shots.py "file://$PWD/after/index.html" --sizes 1366x768,960x960 --offline --out /tmp/refit-demo --name after --config after/tests/lint.json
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
