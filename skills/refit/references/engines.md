# Engines: other models, local models, a second opinion, or by hand

Refit was built and measured with Claude doing every role. The method does not depend on that. This file shows how to
run a role on another model, how to keep your code on your own machine, how to add a Claude check only where you want
one, and how to do a role yourself.

The default does not change. If you set nothing up, Claude does every role.

## Roles

| Role | Reads | Returns | Writes files? | Runs through |
| --- | --- | --- | --- | --- |
| Lead | everything; the rulings are yours | rulings, gate runs, installs, `progress.md` | yes (`refit/`, and LIVE through `install.sh`) | your session, or you by hand |
| Auditor (one per lens) | the source, data, measurements and one lens | findings in the format of `audit.md` | no | `run_role.py` |
| Sceptic | the findings and the source | confirmed, narrowed or refuted, with evidence | no | `run_role.py` |
| Designer | verified findings, decisions | mockup files | yes (`refit/report/`) | a session on the engine |
| Critic | the designers' proposals and the findings | a judgement | no | `run_role.py` |
| Implementer | the brief, DEV | `impl-result.json`, and a commit in DEV | yes (DEV) | a session on the engine |
| Reviewer | the brief, DEV, the diff | `review-result.json` | no | `run_role.py` |
| Fixer | the brief and the lead's rulings | `fix-result.json`, and a commit in DEV | yes (DEV) | a session on the engine |
| Confirmer | the fixes | `review-result.json` | no | `run_role.py` |

Every role except the lead takes a brief and returns JSON that follows a schema in `schemas/`, or the files its brief
names. The gate scripts (`refit_lint.js`, `refit_shots.py`, `gate.sh`, `install.sh`) use no model at all.

Which schema each read-only role uses with `run_role.py`:

- Auditor: `schemas/audit-result.json`, the finding format of `audit.md`.
- Sceptic: `schemas/sceptic-result.json`, one ruling per finding.
- Critic: `schemas/critic-result.json`, one verdict per proposal.
- Reviewer and confirmer: the schema that `render_brief.py` writes next to the brief (`schemas/review-result.json`).

The briefs for auditors, sceptics and critics are written by the lead. `check_result.py --self-test` covers every
schema in the folder.

## The three engines

- **claude** (default): a Claude Code sub-agent, or `run_role.py --engine claude` for a read-only role. It uses your
  normal Claude login.
- **model**: Claude Code pointed at another model through an Anthropic-compatible endpoint: a local server, or a
  gateway. `run_role.py --engine model` starts Claude Code with `--bare` and with the variables from your
  `refit/engine.env`.
- **person**: someone does the role by hand from the same brief and fills in a result form
  (`run_role.py --engine person`; see `references/manual.md`).

The lead can be any of the three: a normal Claude Code session (the default), a Claude Code session started on
another model, or you, following `references/manual.md`.

Every result is checked the same way, whatever produced it: first `scripts/check_result.py` against the schema, then
the lead's rulings, then the gate. Only the gate protects the live copy, and it is the same for every engine.

## What works with Claude Code and other models

Running Claude Code on a model other than Claude is not supported by Anthropic. You do it at your own risk, and some
features do not work there. Anthropic's gateway page says: "Anthropic doesn't endorse, maintain, or audit third-party
gateway products, and doesn't support routing Claude Code to non-Claude models through any gateway." From Claude Code
v2.1.196, Remote Control turns off when `ANTHROPIC_BASE_URL` points elsewhere. WebSearch needs Anthropic's server
tools, so it may not work on other servers.

Claude Code can be pointed at any server that offers the Anthropic Messages API. You set these variables:

- `ANTHROPIC_BASE_URL`: the server's address, with no `/v1` at the end (Claude Code adds `/v1/messages`);
- `ANTHROPIC_AUTH_TOKEN`: any non-empty value when the server has no key;
- the model: `ANTHROPIC_MODEL`, or `claude --model`, or (for vLLM) the three `ANTHROPIC_DEFAULT_*_MODEL` variables.

Claude Code sends tool calls, so the model and its chat template must support tools.

The settings differ per server. Each server's own docs give them, and the table copies what they say. This project
ran only llama.cpp, with one role, and that run did not finish (see "What was measured"). The other rows come from the
servers' own docs and were not run here.

| Server | Version | `ANTHROPIC_BASE_URL` | Token | The model is chosen by | Context | Tool calls |
| --- | --- | --- | --- | --- | --- | --- |
| llama.cpp `llama-server` (run here, did not finish) | Messages API from PR #17570, merged 2025-11-28 | `http://127.0.0.1:8080` | any value; no key unless you start it with `--api-key` | `ANTHROPIC_MODEL` | `-c` sets the context size, `-np` the number of slots | `--jinja` (the default in builds from 2025-11-27); `--chat-template-file` for a model whose built-in template lacks tool support |
| Ollama (not run here) | 0.14.0 or later; its API is a subset | `http://localhost:11434` | `ANTHROPIC_AUTH_TOKEN=ollama` (required, ignored), `ANTHROPIC_API_KEY=""` | `claude --model` (`ANTHROPIC_MODEL` also works, but it is a Claude Code setting) | at least 64000 tokens: `OLLAMA_CONTEXT_LENGTH=64000`. The default by VRAM is far lower: 4k under 24 GiB | choose a model that supports tools. Not supported: count_tokens, tool_choice, prompt caching and more (docs.ollama.com/api/anthropic-compatibility) |
| LM Studio (not run here) | 0.4.1 or later (its changelog); later versions fixed Claude Code errors (0.4.3, 0.4.7), so use a recent one | `http://localhost:1234` | `ANTHROPIC_AUTH_TOKEN=lmstudio`; its docs also set `CLAUDE_CODE_ATTRIBUTION_HEADER=0` | `claude --model` | more than about 25k | its blog says function calling works out of the box; some models do better than others |
| vLLM (not run here) | 0.11.1 or later | `http://localhost:8000` | `ANTHROPIC_API_KEY=dummy` and `ANTHROPIC_AUTH_TOKEN=dummy` | the three `ANTHROPIC_DEFAULT_*_MODEL=NAME`; a name with "/" needs `--served-model-name` | its pages name no minimum; `--max-model-len` is your choice | `vllm serve ... --served-model-name NAME --enable-auto-tool-choice --tool-call-parser <parser>`. On vLLM 0.17.1 or older also set `CLAUDE_CODE_ATTRIBUTION_HEADER=0`. WebSearch fails (it needs server tools) |
| LiteLLM, a gateway that translates (not run here) | see its docs | `http://localhost:4000` | `ANTHROPIC_AUTH_TOKEN=<a LiteLLM virtual key>`; unset `ANTHROPIC_API_KEY` | `ANTHROPIC_MODEL=<a model_name in its config>` | the client-side window is set with `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, which takes 100000 or more only | depends on the model behind the gateway |

The port and the token value are the default of each server, so they differ. `templates/engine.env.example` has the
llama.cpp values; change them from this table.

A model that only speaks another format works through a gateway that translates, or through a provider's own
Anthropic-compatible endpoint.

## Recipes

### 1. All Claude (the default)

Nothing to set up. Refit runs as described in `SKILL.md`.

### 2. Local only

You need a model with reliable tool calls and a large context window, and you should expect it to be much slower
than Claude. Use lite mode (`references/cost.md`).

Start Claude Code on the local server, then ask for a Refit as usual:

```bash
export ANTHROPIC_BASE_URL=http://127.0.0.1:8080
export ANTHROPIC_AUTH_TOKEN=not-needed-for-a-local-server
export ANTHROPIC_MODEL=your-model-id
export ANTHROPIC_DEFAULT_OPUS_MODEL=your-model-id
export ANTHROPIC_DEFAULT_SONNET_MODEL=your-model-id
export ANTHROPIC_DEFAULT_HAIKU_MODEL=your-model-id
export CLAUDE_CODE_SUBAGENT_MODEL=your-model-id
export CLAUDE_CODE_MAX_CONTEXT_TOKENS=32768
export CLAUDE_CODE_MAX_OUTPUT_TOKENS=8192
export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
claude
```

The three `ANTHROPIC_DEFAULT_*` lines point the aliases `opus`, `sonnet` and `haiku` at your model, and
`CLAUDE_CODE_SUBAGENT_MODEL` points the sub-agents at it. So every model alias and every sub-agent uses your model,
not Claude.

Be clear about what stays local. Claude Code sends the brief and the files the agent reads to the server named in
`ANTHROPIC_BASE_URL`. `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` turns off Claude Code's non-essential traffic:
auto-updates, telemetry, error reporting, release notes and availability checks. In a whole session, your MCP
servers, plugins and web tools may still use the network. This was not checked.

With a non-Anthropic `ANTHROPIC_BASE_URL`, MCP tool search is off, so every MCP tool's schema is loaded into the
context. Turn off the MCP servers you do not need, because a small window fills fast.

A whole session does not run with `--bare`. In the mock test (see "Plumbing checks"), Claude Code 2.1.239 without
`--bare` added a message with the role `system` after the first user message. A chat template that accepts a system
message only at the start of the conversation may reject such a request, with an error like the one in the measured
run ("System message must be at the beginning").

This recipe has not been shown to work. Only a single read-only role was tried on a local model, and it did not
finish (see "What was measured"). A whole Refit on a local model was not tried.

### 3. Local work, with an optional Claude second opinion

1. Do the work locally: a whole session as in recipe 2, or single roles through `run_role.py`.
2. At the checkpoints you choose, run the checking roles on Claude:
   - after the audit: the sceptic pass over the findings;
   - after each upgrade: the reviewer, with the brief rendered with `--by`.
3. Run the Claude pass from a shell without the recipe 2 variables. `run_role.py --engine claude` refuses to run while
   `ANTHROPIC_BASE_URL` is set, and says which variables to unset; `--keep-endpoint` is only for a gateway that serves
   Claude.
4. Run them in one of two ways:

```bash
python3 scripts/render_brief.py --spec refit/specs.json --upgrade U03 --role review \
  --impl refit/work/u03/impl-result.json --out refit/work/u03/review-brief.md --by "a local model"
python3 scripts/run_role.py --engine claude --brief refit/work/u03/review-brief.md \
  --schema refit/work/u03/review-brief.schema.json --cwd "<DEV>" --add-dir refit
```

The sceptic pass has no render script. You write its brief (the findings to attack, and where the source is), and pass
the sceptic schema. `--model haiku` makes it cheaper:

```bash
python3 scripts/run_role.py --engine claude --brief refit/audit/sceptic-brief.md \
  --schema schemas/sceptic-result.json --cwd "<DEV>" --add-dir refit --model haiku
```

or open a normal Claude Code session in the project and ask Refit for a second opinion on `refit/`.

Only that pass uses Claude, and Claude sees only the files it reads.

### 4. By hand

Follow `references/manual.md`. The scripts measure and gate, a person fills in the forms, and `check_result.py`
checks them.

### 5. Mixed

Any role on any engine. For example: the audit on Claude, the build on a local model, and the reviews on Claude.
Record the choice for each role in `refit/progress.md`, so the hand-over says who did what.

## run_role.py

```text
python3 scripts/run_role.py --engine {claude,model,person} --brief BRIEF.md --schema BRIEF.schema.json \
  [--result FILE] [--cwd DIR] [--engine-env FILE] [--timeout MINUTES] [--tools LIST] [--allow ENTRY] \
  [--add-dir DIR] [--model NAME] [--keep-raw] [--keep-endpoint] [--no-json-schema] [--no-lock] [--lock FILE]
```

It runs one read-only role: auditor, sceptic, critic, reviewer or confirmer. The writing roles (implement, fix) are
not run by this script. Run them in an interactive Claude Code session on the engine you chose.

- **Read-only, by Claude Code's permission rules.** `Edit`, `Write` and `NotebookEdit` are never offered, and the
  prompt says so. The result is taken from the structured output when the CLI gives one, and otherwise from the last
  JSON object in the final text. It is kept only if `check_result.py` accepts it. Otherwise the raw answer is saved
  next to it as `<result stem>.raw.txt` and the exit code is 1.
- **Tools.** The default tools are Read, Grep, Glob and Bash. Engine `model` runs with `--bare`, and there CLI 2.1.239
  offered only Bash and Read (see "Plumbing checks"). Reads and searches stay in the working folders, by
  Claude Code's own rules. Bash may run `git diff`, `git log`, `git show` and `git status`, and Claude Code's built-in
  read-only commands (`ls`, `cat`, `grep` and similar) in those folders. The briefs write `git -C "<DEV>" diff ...`;
  that form is allowed with the exact `--cwd` path and no other path. Output redirects, and the git options that write
  files or run programs (`--output`, `--ext-diff`, `--no-index`, `--textconv`), are denied. Anything else is denied
  in a headless run. If the reviewer must run something (for example the gate), add it:
  `--allow "Bash(bash /path/to/gate.sh *)"`. The run passes `--setting-sources user` when the CLI lists it, so the
  project's own `.claude/settings.json`, `settings.local.json` and `.mcp.json` are not loaded.

  This is not a sandbox. Claude Code's docs say that permission rules match command text and are not a security
  boundary. The allow rules in your own user settings still apply. Run it on your own repository. For an endpoint you
  do not trust, run it on a throw-away copy (`git worktree add ../review-copy HEAD`) or in a container.
- **Folders.** The agent may read `--cwd` and each `--add-dir`, and the brief's folder is added for you, with every
  folder under it. So keep the brief in a folder of its own inside the project, such as `refit/work/u03/`, never in
  your home folder or a downloads folder. Add the `refit/` folder, because the brief points at `decisions.md` and the
  findings there. The settings also carry `permissions.blockReadsOutsideWorkingDirectories` and
  `blockWritesOutsideWorkingDirectories`. Claude Code's docs describe them for newer versions (the reads key from
  v2.1.257, the writes key from v2.1.314). CLI 2.1.239 started with them and did not reject
  them, but in a mock test they had no effect: a bare `Read` allow rule (`--allow Read`) still let a read outside the
  working folders run. What keeps reads inside the working folders is the absence of a bare `Read`, `Grep` and
  `Glob` allow rule. Do not add one.
- **Environment.** Engine `claude` keeps your environment, except the variables of a Claude Code session that may
  have started the script (`CLAUDECODE`, `CLAUDE_PID`, `CLAUDE_EFFORT`, `CLAUDE_AGENT_SDK_VERSION`,
  `MCP_CONNECTION_NONBLOCKING`, and every `CLAUDE_CODE_*` variable that Claude Code's environment-variable reference
  does not document or that belongs to a session) and the recipe 2 tuning variables. The list of documented variables
  in `run_role.py` is a copy of that reference as of 12 December 2026, so a variable documented later is dropped until
  the list is updated. Login, provider, certificate and proxy variables stay. Engine `model` drops every variable whose name starts with ANTHROPIC, CLAUDE, MCP, AWS,
  GOOGLE, AZURE, OPENAI or GEMINI, or contains KEY, TOKEN, SECRET, PASSWORD, PASSWD, CREDENTIAL or COOKIE, and
  `SSH_AUTH_SOCK`, `SSH_AGENT_PID` and any `HTTP_PROXY`, `HTTPS_PROXY` or `ALL_PROXY` whose value holds a "@" (a
  password in the URL). It prints one line naming each proxy variable it dropped, never a value, and adds only what is
  in `--engine-env`. Other variables stay. The script prints the base URL and model id, and never another value.
- **Engine claude and a redirected endpoint.** Before it calls Claude Code, engine `claude` exits with 2 if
  `ANTHROPIC_BASE_URL` is set and not empty. A shell set up for recipe 2 would send the "Claude second opinion" to
  your local model. The message names the variable (never its value) and gives the `unset` line for every variable
  that recipe 2 exports. After the run it checks the model that did most of the work: if its name does not contain
  "claude", it writes no result file, saves the raw output and exits with 1. `--keep-endpoint` skips both checks and
  keeps the tuning variables, except `CLAUDE_CODE_SUBAGENT_MODEL`, which engine `claude` always drops. It is for a
  gateway that serves Claude, and a usage error with the other engines.
- **`--model NAME`.** Passed to Claude Code as `--model`, for both engines. With engine `model` it overrides
  `ANTHROPIC_MODEL`. It lets a second opinion use a cheaper Claude model, for example `--model haiku`.
- **`--keep-raw`.** Also saves the raw CLI output as `<result stem>.raw.txt` when the result is valid. It shows the
  permission denials and the final text afterwards.
- **Lock.** For engine `model` it takes the lock that `refit_shots.py` uses, `~/.cache/refit/browser.lock`, and
  prints "waiting for the lock" if another job holds it, so a local model and the screenshot browser never run at
  once. `--no-lock` skips it, `--lock FILE` picks another file.
- **Exit codes.** 0 a valid result was written; 1 invalid or missing, or the engine `claude` model was not a Claude
  model; 2 usage error; 3 timeout (the whole process group is killed). The exit code is the signal. Before a run, an
  earlier `--result` file is renamed to `<result stem>.prev.json` (and the script says so), so a failed run leaves no
  result file, and the previous one is kept.
- **Summary.** One line: engine, model, duration, whether the result is valid, and tokens and cost when the CLI
  reports them. A local model has no cost line.

## Setting up a local model

1. Start a server that offers the Messages API, with a model that supports tools. The table above has the flags of
   each server. For llama.cpp: `llama-server` with the model, `--jinja`, a context size (`-c`) and a port. Check
   `llama-server --help` for your build.
2. Find the model id: `curl http://127.0.0.1:8080/v1/models`. Use the id exactly as listed in `ANTHROPIC_MODEL`.
3. Copy `templates/engine.env.example` to `refit/engine.env` and edit it. Change the port and the token value to the
   ones of your server (see the table).
4. Set `CLAUDE_CODE_MAX_CONTEXT_TOKENS` to the window the server really runs with. Claude Code cannot know the window
   of an id it does not recognise. Also set `CLAUDE_CODE_MAX_OUTPUT_TOKENS` well below the window (8192 for a
   32768 window), because Claude Code reserves 32000 for an unknown id. `CLAUDE_CODE_AUTO_COMPACT_WINDOW` only accepts
   100000 or more, so for a small window leave it unset.
5. One request at a time, unless the server has more slots. Do not run two roles against one slot at once.
6. Try one short role first, and check the summary line before you rely on the model. If a run stops with a server
   error, `run_role.py` prints it and saves the raw answer, and you can try `--no-json-schema`.

A gateway key is sent with `--bare`, which engine `model` uses. In the mock test (see "Plumbing checks"), a key in
`ANTHROPIC_AUTH_TOKEN` was sent as `Authorization: Bearer <key>`, and a key in `ANTHROPIC_API_KEY` as `x-api-key`.
No real gateway was tried. Put the key in the variable that your gateway reads.

## What was measured

This is one small test, not a benchmark. One review role, on one tiny page, on one laptop with an 8 GB GPU. Do not
read it as a statement about local models in general.

The task: the reviewer's role for one upgrade of a 38-line test page, an earlier and simpler "after" page of the demo
that still claimed things it could not know. It is not the `demo/after/` page that ships. The brief was about 8,700
characters. The implementer's report held one claim that the page could not back up, and the reviewer had to find
what the page claims or shows that it cannot know.

| Engine | Model | Time | Result |
| --- | --- | --- | --- |
| claude | the default model of the Claude Code login | 314 s | valid, 9 findings |
| model | Qwen3.6-35B-A3B on llama.cpp (32768-token window, one slot; the model is larger than the 8 GB GPU, so part of it ran on the CPU) | 686 to 1315 s per attempt | no valid result in 3 attempts |

**Claude.** `run_role.py --engine claude` took 314 s over 22 turns. The CLI reported 241,226 input tokens, 24,539
output tokens and a cost of 1.1075 US dollars. The result came as structured output and passed `check_result.py`.
It had 2 high, 5 medium and 2 low findings. They included the ones the brief was looking for: the header claims a
refresh every 30 s that nothing on the page does, both buttons promise actions the page cannot perform, "read 12s
ago" is a relative age that a static page cannot know, and the page says "three zones" while it shows two. The CLI
reported 2 permission denials, from git commands that the first allow list did not cover (see attempt 3 below). The
first version of the summary line named the first model in the CLI's usage list, which was a small Claude model,
so the model that did most of the work was not recorded for this run. The script now names the model with the most
tokens.

**Local model.** All three attempts ended without a valid result. Nothing was written to `--result`.

1. Only the window set (`CLAUDE_CODE_MAX_CONTEXT_TOKENS=32768`), `--json-schema` on, then the automatic fallback to
   text. 879 s in all. The last try stopped after 18 turns with "Autocompact is thrashing: the context refilled to
   the limit". Claude Code reserves 32000 tokens for the answer when it does not know the model id, which leaves
   almost nothing of a 32768-token window.
2. Added `CLAUDE_CODE_MAX_OUTPUT_TOKENS=8192`. The compaction error did not come back. `--json-schema` failed after
   566 s, and the text try after 22 turns, both with the same server error: HTTP 500, "Jinja Exception: System
   message must be at the beginning". 1,315 s in all. Three git commands were denied here, because the briefs write
   `git -C "<DEV>" diff ...` and the allow list had only `git diff`.
3. Allowed the `git -C` forms, and left `--json-schema` off. No denials. The same HTTP 500 came after 17 turns, at
   686 s.

What this shows, and what it does not:

- The structured output (`--json-schema`) did not work with this model and server. Text extraction was never reached,
  so it was not tested with a model that finished.
- The model's chat template raised an error in the middle of a run. The cause was not found. One guess is that
  Claude Code sent a system message after the conversation had started and this template does not accept that. That
  is a guess. A different chat template, or another model, may not have the problem.
- The model was slow: 11 to 22 minutes per attempt on this laptop, for 17 to 22 turns of tool calls. No attempt
  produced a final answer, so nothing is known about the quality of its review.
- Single read-only roles were attempted. A whole Refit on a local model was not.

### Plumbing checks (they say nothing about the quality of any model)

After the permission and environment rules changed, two kinds of check were run with Claude Code 2.1.239. They show
that the scripts and the settings work. They do not show how well any model reviews.

**A mock server, no model.** A small script that answers the Messages API with a fixed result (`/v1/messages`,
streaming, and `/v1/messages/count_tokens`), and logs only paths, header names, tool names and the roles and block
types of the messages. Never a header value or body text. What it showed:

- Engine `model` with `--bare` and `ANTHROPIC_AUTH_TOKEN` sent `Authorization: Bearer <that token>`. With only
  `ANTHROPIC_API_KEY` it sent `x-api-key`. In both runs the result was valid.
- With `--json-schema` the CLI offered a tool named `StructuredOutput` and took the result from it. With
  `--no-json-schema` the result was taken from the text of the answer. Both gave a valid result.
- Engine `claude` with `ANTHROPIC_BASE_URL` set exited with 2, and the mock saw no request. With `--keep-endpoint` and
  a dummy `ANTHROPIC_AUTH_TOKEN` it reached the mock, the request carried the dummy token (so not your login), and the
  result was valid.
- With the network cut off except loopback (`unshare -rn`), engine `model` still gave a valid result: it needed no
  other network service. Its only other request was a `HEAD /api/hello` to the base URL.
- With `--bare`, the CLI offered only Bash and Read, not Grep and Glob, although `--tools` named all four. Without
  `--bare` it offered all four.
- As a clue for the "System message must be at the beginning" error: with `--bare`, `system` was a list of 3 text blocks
  and its length did not change between requests. In a two-turn run the messages were user, assistant, user, with no
  system message in the conversation. Without `--bare` (engine `claude`), the CLI added a message with the role
  `system` after the first user message. So the guess above is not supported for the `--bare` requests in this mock
  test. The cause of the template error is still unknown.

**One real Claude run (the only one), with `--model haiku`.** It made 16 calls on a throw-away repository, 6 that
should work and 10 that should be refused. It took 74 s and cost 0.14 US dollars as the CLI reported it. The plain
`git log`, `git show` and `git status`, the `git -C` form with the exact folder, a Read inside the folder and `ls` ran.
These were refused: `git diff --output=FILE`, `git log --output=FILE`, `git -C . -c core.fsmonitor=...`, an
environment variable `GIT_EXTERNAL_DIFF`, an output redirect, `git diff --no-index`, a Read of two files outside the
working folders (one under the temp folder, one under the home folder), `cat` of an outside file, and a Grep in an
outside folder. After the run no file that a refused call would have written existed, and the text of the two test
files that sat outside the folders was not in the raw output. This is a check of the rules on one version of the CLI,
with one model. It is not proof of a security boundary.

## Limits and honesty

- Quality depends on the model. Smaller models miss more defects, slip on the rules in a brief, and may end without a
  usable result. `check_result.py` catches a malformed result. It cannot tell a missed defect from a clean page.
- Treat a review by a weaker model as one opinion. For work that matters, run the reviewer on Claude too (recipe 3),
  or on a second person.
- The gate is what protects the live copy. It is the same for every engine, and it uses no model.
- `--by` tells a reviewer that the work it checks was not done by Claude, and that every claim in the report is
  unverified. An empty `--by` is an error.
- The deny rule for `--output` also refuses git options that only start with it, such as `--output-indicator-new`.
- Engine `claude` keeps a result only when the model's name contains "claude". With a cloud provider such as Bedrock, a
  model id without that word (an inference-profile ARN, for example) fails the check. Pass `--keep-endpoint` there.

## Privacy

- **Local model:** the brief and the files the agent reads go to your server. With a server on your own machine they
  stay there. `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` turns off Claude Code's non-essential traffic. In a whole
  session, your MCP servers, plugins and web tools may still use the network. This was not checked.
- **claude:** the files the agent reads go to Anthropic.
- **Gateway or hosted endpoint:** the files go to that provider. Read its terms.
- **By hand:** nothing leaves your machine.

## Other agent tools

Other agent tools may load a `SKILL.md` skill folder. This was not tested, and nothing here claims that Refit works
in them.
