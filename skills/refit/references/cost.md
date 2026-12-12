# Cost, time and modes

Refit spends tokens on purpose: independent reviewers and re-run gates are what make the result trustworthy. Tell
the owner the expected cost before phase 1, and offer a smaller mode when the page is small.

## Modes

| Mode | Audit | Design | Build loop per upgrade | Good for |
|---|---|---|---|---|
| lite | 3 lenses, 1 sceptic pass | no panel; the lead writes the upgrades; no mockups, or rough ones | implement, then lead gate (review only for risky upgrades) | a small page, 3 to 6 upgrades |
| standard | 5 to 7 lenses, sceptic batches | 3 designers, 1 critic, mockups with a lint | implement, 1 reviewer, fix, lead gate | most dashboards and tools, 6 to 12 upgrades |
| full | 9 lenses, sceptics on every finding | 4 designers, 2 critics, mockup reviews, a fact-check | implement, 1 or 2 reviewers, fix, an optional confirm round, lead gate | a long-lived UI people depend on, 12 or more upgrades |

## What to expect (measured on a real full run)

The measured project was a single-file dashboard of about 2,000 lines, with a plan of 17 upgrades:
- Audit, design and report took roughly a day of agent time.
- One upgrade took 3 to 5 hours of wall-clock time:

  | Step | Time |
  |---|---|
  | implement | about 1.5 h |
  | review | about 1 h |
  | fix | 1.5 to 2 h |
  | the lead's gate | 20 to 30 min, mostly browser time |

- Sub-agents used between 100k and 330k tokens per step. Reviews and fixes of rich upgrades took the most.
- A monthly or weekly usage limit can stop an agent mid-work. Its uncommitted edits stay in DEV, and the same agent
  can be resumed later.

## What to expect from lite mode (measured on the bundled demo)

The demo page `demo/before.html` (45 lines) went through a lite run: 3 auditors, 1 sceptic, 3 upgrades, a reviewer
and a fixer for the risky first upgrade only. `demo/after/` is the result.

| Step | Tokens (sub-agent) |
|---|---|
| 3 auditors | about 55k each |
| sceptic | about 70k |
| U01 implement, review, fix | about 130k, 90k, 170k |
| U02 implement | about 145k |
| U03 implement | about 155k |
| **total** | **about 0.93 million**, plus the lead's own work |

Wall-clock time was about three hours, most of it spent waiting for the browser: Refit lets only one browser run at
a time. The review of U01 was worth its cost: it found that no test ran the page's own drawing code, so a page that painted an unknown zone green
would still have passed every test.

## Other engines (one small test)

One review role on a 38-line test page (an earlier, simpler "after" page of the demo), run through
`scripts/run_role.py`. This is one test on one laptop with an
8 GB GPU, not a benchmark. Details are in `references/engines.md`.

| Engine | Time | Tokens | Cost |
|---|---|---|---|
| claude | 314 s | 241,226 in, 24,539 out (as the CLI reported) | 1.1075 US dollars (as the CLI reported) |
| local model (Qwen3.6-35B-A3B, llama.cpp, 32768-token window) | 686 to 1,315 s per attempt, three attempts | 21,254 to 105,867 in, 1,113 to 1,659 out (the last try of each attempt) | none; no valid result |

The local runs did not finish: the first ran out of context, and in the other two the server raised a chat-template
error part-way through, so no review came out.
Nothing was measured for a local model doing a whole upgrade. Each failed attempt ran for 11 to 22 minutes, so expect
it to be slow. A role done by hand costs no tokens.

## Ways to spend less

- Use lite mode, and fewer upgrades: merge small ones.
- Use one reviewer instead of two, and skip the confirm round unless a high finding was fixed.
- Skip mockups for upgrades that change behaviour, not looks.
- Keep the gate fast. Let agents run only the scenarios they touch, and the whole gate once before they commit.
- Run several upgrades in parallel only if they touch separate files and the machine can take several browsers.
  Usually it cannot, so one at a time is the default.
