# Phase 2: design

The output is **one binding document**, `refit/decisions.md`, plus mockups that agree with it. Every later agent
reads decisions.md first. When the pictures and decisions.md disagree, decisions.md wins; when an older and a newer
ruling disagree, the newer one wins.

## 1. Design panel

Start 3 or 4 designer agents, each with one angle, for example:
- the watchdog: what must the owner notice first;
- calm and legibility;
- daily use and speed;
- the look and character.

Each designer proposes upgrades. Each upgrade names the verified findings it closes, what it changes, what it must
not break, and the risks. Then run one or two critics. They judge every proposal against the findings, the owner's
constraints and the strengths noted in the audit, and they reject what adds weight without closing a finding.

To run a critic with `run_role.py`, use `schemas/critic-result.json`.

Merge the survivors into a numbered list of upgrades, U00 to Unn. Put foundations first: tokens and data plumbing,
then the panels, then modes and layouts. Write a rejected list too; it stops agents from rebuilding a rejected idea
later.

## 2. decisions.md

Start from `templates/decisions.md`. It must hold:

- **The character.** The two or three things that make this UI this UI. They are not up for redesign.
- **Canonical data.** The values every mockup uses, so all pictures agree.
- **Tokens.** Colours, the type scale, spacing, with names and values. Give contrast floors as numbers, measured
  against the worst ground.
- **The state grammar.** How ok, warning, critical, unknown and stale look. Use shape plus word, never colour alone.
- **Wording rules.** Duration notation, and the exact words for "read failed", "no data" and "not recorded"
  (`honesty.md`).
- **Per upgrade:** scope, out of scope, acceptance items that can be demonstrated, and the target mockup.
- **Rulings R1...** These settle disputes found while reviewing the mockups, each one short and binding.
- **Build rulings B1...** These are added during phase 4.

## 3. Mockups from the real code

- Start every mockup from a frozen copy of the real page. Use its own stylesheet and markup, with the new
  components ported in, never a drawing in another tool. This keeps the pictures honest about fonts, sizes and
  space.
- Build a shared design system file first (tokens, state glyphs, components). Have a reviewer attack it, then draw
  the frames from it.
- Draw each component as a state sheet: ok, warning, critical, unknown, stale, empty, and the longest real text.
  Then assemble page frames.
- Mark example values (data the real page may not have) visibly in the mockup, for example with a dotted
  underline. The build must show those only when the data really exists.
- Put an annotation layer (numbered markers and a legend) on a switch, so a `?clean` URL shows the bare picture.
- Lint every mockup with `scripts/refit_lint.js`. A mockup that fails the lint becomes a page that fails it.

## 4. Review the pictures and the words

Have several reviewers go through every picture and its legend. They report defects: contradictions with
decisions.md, clipped or unreadable text, states drawn wrongly, and claims the data cannot support. Settle the
disputed points in written rulings, fix the rest, and render and lint again. Then fact-check the report's
statements against the code and the data, and cut or correct every sentence that does not hold.

## 5. What a good upgrade spec looks like (for specs.json)

- **title:** what the owner gets, in their words ("A search that shows recent items first").
- **read:** the decisions.md sections, findings and mockup to read first.
- **scope:** concrete, testable lines. Name the checks to add ("extend the check: X selects Y and Enter would open
  it").
- **out:** what later upgrades do, so this one does not build it.
- **accept:** 3 to 5 items, each one demonstrable: a screenshot that matches a mockup, a check that passes, lint
  clean at a size, and "everything that worked before still works".
- **single:** true when one reviewer is enough; false for big or risky upgrades, which get a design reviewer and a
  behaviour reviewer.
