# The gate

The gate is a fixed list of commands that must all exit 0 before any commit is installed. It is what lets several
agents change a working UI without breaking it. Build it in phase 4's first upgrade (U00 or U01) and extend it with
every upgrade after that.

## What a gate contains

1. **Behaviour checks on fixtures** (`tests/check.py` or the project's test runner). This part has the most worth:
   - The UI is loaded headless and fed **recorded and altered data**: the real response, then copies with one fault
     each (a field missing, an error, a stale timestamp, an empty list, a huge value, a hostile string).
   - A **fake clock** makes time-dependent text testable ("2m ago", countdowns, a change of daylight-saving time).
   - **Hermetic:** the page under test cannot reach the network or real services. Block every request that is not a
     fixture.
   - **Assertions are named claims**, for example `header-numbers-add-up` or `unknown-is-never-green`. Each has a
     self-test with a correct synthetic page that must pass and one or more **wrong pages** that must fail.
   - The rule that keeps checks honest: **a new assertion must be shown failing on the commit before the change.**
     A check that never failed proves nothing.
2. **Screenshot lint at several sizes** (`scripts/refit_shots.py`): every page or view, every state that is not
   shown by default (dialogs, an expanded card, an error state, an empty state), and both colour modes. The hard
   failures:
   - text under the minimum size;
   - text under the contrast floor;
   - a page wider than the window;
   - text pushed out of the window;
   - JavaScript errors.

   Extend the lint with the project's own geometry rules ("the header is at most 80 px high", "no card ends below the
   footer").
3. **Pure logic tests** for the functions that decide (alert rules, ranking, parsing): frozen inputs, and no access
   to the page.
4. **A harness self-test.** The test transport really blocks the network, and the fake clock really is fake.
5. **An idle or performance measurement** when the UI runs all day: mutations, timers and animation frames during 30
   s of idle, before and after. An upgrade may not raise the count by more than what it really changes.

## Writing gate.txt

One command per line, `name<TAB>command`, run from the DEV folder:

```
check	python3 tests/check.py
shots	python3 <this skill's folder>/scripts/refit_shots.py file://$PWD/index.html --sizes 1920x960,1366x768,960x960 --out tests/out --offline
logic	python3 tests/test_rules.py
selftest	python3 tests/harness_selftest.py
```

`scripts/gate.sh refit/gate.txt OUTDIR DEV` runs the lines in order. It writes each command's output to
`OUTDIR/<name>.txt` and the pass/fail lines to `OUTDIR/gate.txt`, then ends with DONE. Each command sees `$OUTDIR`
(absolute), so a lint line can write `--out "$OUTDIR/shots"`.

## Commit-bound install receipts

The default gate requires a clean Git worktree, including untracked files, before and after its
commands. Commit source and tests first. Keep generated reports outside DEV or explicitly ignored
by Git. The gate rejects missing/empty command files, duplicate/unsafe names and pipeline failures.
A failed retry removes any old receipt in the same output directory.

A passing run writes `OUTDIR/gate-result.json`: the full commit ID, command-file hash and per-check
exit codes. Pass that file to `install.sh --dev DEV --live LIVE --gate-result OUTDIR/gate-result.json`.
The installer pins the receipt's commit even if DEV's branch moves; an explicit `--commit` must
match it. Dry runs also require a receipt. Both Git clones and worktrees are supported.

During implementation, append `--check-only` to run checks with uncommitted work. Its record is
explicitly non-installable. After committing, the lead runs the normal gate again.

Receipts are local workflow evidence, not signed attestations or protection from a malicious agent.
Review the commands and test changes. Keep dependencies, ignored configuration, fixtures and the
test environment controlled: a Git commit alone does not identify those external inputs. Visual
inspection and owner approval remain separate requirements.

## The ratchet: a green gate on a page that still has known defects

The page you start from fails the lint; that is why you are here. Do not let the gate stay red until the last
upgrade, and do not ignore a red gate. Keep the lint config in the project, `tests/lint.json`, and give the gate's
lint line `--config tests/lint.json`. Its `hard` list holds only the classes that are already fixed:

```
before U01 (the lead commits it)   {"hard": []}
U01 fixes the overlap              {"hard": ["text_overlap"]}
U02 fixes size and contrast        {"hard": ["text_overlap", "text_under_min_px", "text_low_contrast", ...]}
the last upgrade                   every class the lint reports, js_errors included
```

Never end on `{}`: an empty config means the lint's default list, which is shorter than the explicit lists before
it (it leaves out text_clipped, text_contrast_unproven, small_target and img_without_alt), so it would loosen the
gate.

Each upgrade's scope says which classes it adds, and the implementer adds them in the same commit that fixes them,
so every commit carries the gate it must pass and the gate is green before and after. A list may only grow; a
reviewer reports any class taken out. `js_errors` is hard unless a `hard` list leaves it out; leave it out only while
a known script error waits for its upgrade, and name that upgrade in progress.md.

## Rules that keep a gate honest

- Never weaken an assertion to make it pass. An expected failure (XFAIL) may only be removed by making it pass.
- Reviewers diff `tests/` against the commit before and report any weakened or deleted assertion.
- When a check misfires, narrow it to its exact claim, and show that the old broken page still fails it.
- The lead runs the gate on the exact commit that is installed. A green run from the agent is a claim, not proof.
- Keep one browser at a time on small or hot machines. The scripts take a file lock (`--lock`).
- The gate takes time (20 minutes is normal for a rich UI). While they work, agents run only the checks they touch,
  and run the whole gate with `--check-only` before they commit.

## Building the first gate for a project that has none

The first upgrade (U00) adds the gate and changes nothing in the UI:
- a headless loader with fixtures, the network blocked, and a fake clock;
- 5 to 10 assertions on what the audit found;
- the lint at the owner's sizes;
- a README section on how to run it.

The gate must pass on today's page, except for the audit's findings, which are marked as expected failures. Each
later upgrade turns its expected failures into passes.
