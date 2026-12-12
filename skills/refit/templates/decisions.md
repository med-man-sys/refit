# decisions.md: the binding design for <PROJECT>

This document wins over the mockups and over every older note. Later sections and rulings win over earlier ones.
Every agent reads it before working.

## 0. Character (do not lose it)

- <the two or three things that make this UI this UI, e.g. "one screen, no scrolling at 1920x960", "keyboard first">

## 1. Canonical data

The values every mockup and every fixture uses, so all pictures agree. Mark the values that are examples only.

| Fact | Value | Example only? |
|---|---|---|
| | | |

## 2. Tokens

| Token | Value | Use |
|---|---|---|
| --ink-hi | | headings, live numbers |
| --ink | | body text |
| --ink-2 | | secondary |
| --ink-3 | | the dimmest text allowed (state its contrast on the worst ground) |
| --ok / --warn / --crit / --unk | | state colours, never alone |

- Type scale: <e.g. 12 / 13 / 16 px working sizes, display sizes from 30 px>
- Contrast floor: <e.g. 5.8:1 against the worst panel ground #......>
- Minimum target size: <e.g. 24 px>

## 3. State grammar

| State | Glyph (drawn in CSS) | Word | Colour |
|---|---|---|---|
| ok | filled square | ok | --ok |
| warning | triangle | <word> | --warn |
| critical | cross | <word> | --crit |
| unknown | ? | no reading | --unk |
| stale | <look> | <age> | dimmed |

## 4. Wording

- Durations: <e.g. 4s, 2m, 7h, 3d, ~2w, and ≥ when the true start is unknown>
- The read failed: "no reading". Never measured: "no data". Never recorded: "not recorded".
- Fix hints: <allowed form, e.g. "fix: <repo>"; never a command that changes state>

## 5. The upgrades

### U01 <title>
- Closes: F.., F..
- Scope: ...
- Out of scope: ...
- Acceptance: ...
- Target picture: report/mockups/....html

## 6. Rejected (never build these)

- <idea>: <why>

## Rulings (from the review of the mockups; binding)

**R1 <short name>.** <the ruling in two to four sentences, and how the gate checks it>

## Rulings of the build (added in phase 4; binding)

**B1 <short name> (review of upgrade NN).** <the ruling, and the assertion that holds it>
