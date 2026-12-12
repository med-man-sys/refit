#!/usr/bin/env python3
"""Run ONE read-only Refit role (auditor, sceptic, critic, reviewer, confirmer) on an engine, or prepare it for a person.
Standard library only. It needs the `claude` command for the engines claude and model.

Usage:
  run_role.py --engine claude --brief refit/work/u03/review-brief.md --schema refit/work/u03/review-brief.schema.json --cwd DEV
  run_role.py --engine model  --brief ... --schema ... --cwd DEV --engine-env refit/engine.env
  run_role.py --engine person --brief ... --schema ...        writes a fill-in form and says what to do
  Options for claude and model: --model NAME (cheaper Claude model, or the model id on the server), --keep-raw (also save
  the raw CLI output when the result is valid). Engine claude only: --keep-endpoint (see below).

Engines:
  claude  Claude Code, headless, with your normal login (the default engine of Refit). It refuses to run while
          ANTHROPIC_BASE_URL is set (a shell set up for a local model), unless you pass --keep-endpoint because that
          address is a gateway that serves Claude. After the run it refuses a result when the model that did most of the
          work is not a Claude model, unless --keep-endpoint. It keeps your environment, except the variables of a
          Claude Code session that may have started it and the local-model tuning variables.
  model   Claude Code, headless, started with --bare and pointed at another model through the variables in --engine-env
          (a local server or a gateway that speaks the Anthropic Messages API). See references/engines.md.
  person  No model. Writes <brief stem>.form.json, a form made from the schema. You read the brief and fill the form in.

Read-only, by Claude Code's permission rules. Edit, Write and NotebookEdit are never offered. The allow rules are git
diff, log, show and status (plain, and with git -C and the exact --cwd path). Reads and searches stay in the working
folders (--cwd and each --add-dir), and Bash may also run Claude Code's built-in read-only commands there (ls, cat, grep
and similar). Output redirects and the git options that write files or run programs (--output, --ext-diff, --no-index,
--textconv) are denied. THIS IS NOT A SANDBOX: Claude Code's docs say that permission rules match command text and are
not a security boundary, and the allow rules in your own user settings still apply. Run it on your own repository; for
an endpoint you do not trust use a throw-away copy (git worktree add ../review-copy HEAD) or a container.

The result is taken from the structured output (--json-schema) when there is one, otherwise from the last JSON object
in the final answer. It is written to --result only if check_result.py accepts it. Before a run, an existing --result file
is renamed to <result stem>.prev.json, so a failed run leaves no result file. A result that is not accepted is saved as
<result stem>.raw.txt and the exit code is 1. Writing roles (implement, fix) are not run here: run them in an
interactive Claude Code session on the engine you chose.

Exit codes: 0 valid result written (or form written, for person); 1 result invalid or missing, or (engine claude) the
model was not a Claude model; 2 usage error; 3 timeout.
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
import urllib.parse

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_result as cr  # noqa: E402  (same folder)

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

DEFAULT_LOCK = os.path.expanduser("~/.cache/refit/browser.lock")   # the lock refit_shots.py takes by default
DEFAULT_TOOLS = "Read,Grep,Glob,Bash"
GIT_READ = ("diff", "log", "show", "status")
# No bare "Read", "Grep" or "Glob" here: a bare name pre-approves paths outside the working folders. Without it,
# Claude Code allows reads and searches in --cwd and each --add-dir only, and dontAsk mode denies the rest.
# These are the only allow rules by default: git in its plain form, and git -C with the exact --cwd path (see allow_rules).
NEVER_TOOLS = ["Edit", "Write", "NotebookEdit"]
# git options that write a file or run a program. A "*" before the subcommand would also match git -c core.fsmonitor=...,
# so these are deny rules and the allow rules never put a "*" before the subcommand.
DENY_GIT = ["Bash(git *--output*)", "Bash(git *--ext-diff*)", "Bash(git *--no-index*)", "Bash(git *--textconv*)"]
SETTINGS = {"disableAllHooks": True,
            "permissions": {"blockReadsOutsideWorkingDirectories": True, "blockWritesOutsideWorkingDirectories": True}}
DEFAULT_ENGINE_ENV = {"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
# Names the engine environment file may set. Their values are never printed, except the two that are safe to show.
SHOWN = ("ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL")
# The variables that recipe 2 in references/engines.md exports. Engine claude refuses to run while ANTHROPIC_BASE_URL is
# set, and prints an unset line for these.
RECIPE2_VARS = ("ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL",
                "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL",
                "CLAUDE_CODE_MAX_CONTEXT_TOKENS", "CLAUDE_CODE_MAX_OUTPUT_TOKENS", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC")
# Recipe 2 tuning variables that engine claude drops (unless --keep-endpoint): they describe a local model, not Claude.
TUNING_VARS = ("CLAUDE_CODE_MAX_CONTEXT_TOKENS", "CLAUDE_CODE_MAX_OUTPUT_TOKENS", "CLAUDE_CODE_AUTO_COMPACT_WINDOW",
               "CLAUDE_CODE_SUBAGENT_MODEL", "CLAUDE_CODE_ATTRIBUTION_HEADER")
# Variables of a Claude Code session that may have started this script. Engine claude never passes them on.
SESSION_VARS = ("CLAUDECODE", "CLAUDE_AGENT_SDK_VERSION", "CLAUDE_EFFORT", "CLAUDE_PID", "MCP_CONNECTION_NONBLOCKING")
# Engine claude keeps the owner's environment. Of the CLAUDE_CODE_* variables it keeps only these: the ones that
# Claude Code's environment-variable reference (code.claude.com/docs/en/env-vars, as of 12 Dec 2026) documents, minus the
# ones that plainly belong
# to a running session (set by Claude Code itself, or naming a session): BRIDGE_SESSION_ID, CHILD_SESSION, ENABLE_TASKS,
# MESSAGING_SOCKET, MESSAGING_TOKEN, PROVIDER_MANAGED_BY_HOST, REMOTE, REMOTE_SESSION_ID, SESSION_ID,
# STARTUP_FAILURE_RESULTS, SUBAGENT_MODEL, TASK_LIST_ID. Any other CLAUDE_CODE_* variable (undocumented, so set by a
# session or a host) is dropped. Login, provider, certificate and network variables are in the list and stay.
DOCUMENTED_CLAUDE_CODE_VARS = (
    "CLAUDE_CODE_ACCESSIBILITY", "CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD",
    "CLAUDE_CODE_ALT_SCREEN_FULL_REPAINT", "CLAUDE_CODE_ALWAYS_ENABLE_EFFORT", "CLAUDE_CODE_API_KEY_HELPER_TTL_MS",
    "CLAUDE_CODE_ARTIFACT_AUTO_OPEN", "CLAUDE_CODE_ARTIFACT_COMMENTS", "CLAUDE_CODE_ARTIFACT_COMMENTS_AUTOREACT",
    "CLAUDE_CODE_ARTIFACT_PUBLISH_EDITS", "CLAUDE_CODE_ATTRIBUTION_HEADER", "CLAUDE_CODE_ATTRIBUTION_PROJECT",
    "CLAUDE_CODE_AUTOMOUNT_ROOTS", "CLAUDE_CODE_AUTO_BACKGROUND_WORKER_CHECKIN_SECONDS",
    "CLAUDE_CODE_AUTO_COMPACT_WINDOW", "CLAUDE_CODE_AUTO_CONNECT_IDE", "CLAUDE_CODE_AUTO_MODE_MODEL",
    "CLAUDE_CODE_AUTO_MODE_SERVER", "CLAUDE_CODE_AWS_CHAIN_RESOLVE_TIMEOUT_MS", "CLAUDE_CODE_BASH_EDIT_DIFF",
    "CLAUDE_CODE_BG_TASKS_REPORT_RUNNING", "CLAUDE_CODE_BS_AS_CTRL_BACKSPACE", "CLAUDE_CODE_CERT_STORE",
    "CLAUDE_CODE_CLIENT_CERT", "CLAUDE_CODE_CLIENT_KEY", "CLAUDE_CODE_CLIENT_KEY_PASSPHRASE",
    "CLAUDE_CODE_CONFIG_LOCK_WAIT_MS", "CLAUDE_CODE_CONNECT_TIMEOUT_MS", "CLAUDE_CODE_CUSTOM_HEADERS_HELPER_TTL_MS",
    "CLAUDE_CODE_DEBUG_LOGS_DIR", "CLAUDE_CODE_DEBUG_LOG_LEVEL", "CLAUDE_CODE_DISABLE_1M_CONTEXT",
    "CLAUDE_CODE_DISABLE_ADAPTIVE_THINKING", "CLAUDE_CODE_DISABLE_ADVISOR_TOOL",
    "CLAUDE_CODE_DISABLE_AGENT_PROGRESS_SUMMARIES", "CLAUDE_CODE_DISABLE_AGENT_VIEW",
    "CLAUDE_CODE_DISABLE_ALTERNATE_SCREEN", "CLAUDE_CODE_DISABLE_ARTIFACT", "CLAUDE_CODE_DISABLE_ATTACHMENTS",
    "CLAUDE_CODE_DISABLE_AUTH_REFRESH_LOCK", "CLAUDE_CODE_DISABLE_AUTO_MEMORY",
    "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS", "CLAUDE_CODE_DISABLE_BEDROCK_CONTENT_TYPE_DEFAULT",
    "CLAUDE_CODE_DISABLE_BEDROCK_CONTENT_TYPE_GUARD", "CLAUDE_CODE_DISABLE_BG_EXIT_HANDOFF",
    "CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP", "CLAUDE_CODE_DISABLE_BG_STABLE_PATH",
    "CLAUDE_CODE_DISABLE_BUNDLED_SKILLS", "CLAUDE_CODE_DISABLE_CFC_PROMPT", "CLAUDE_CODE_DISABLE_CLAUDE_MDS",
    "CLAUDE_CODE_DISABLE_CRON", "CLAUDE_CODE_DISABLE_DANGEROUS_RM_TIMEOUT",
    "CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME", "CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS",
    "CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS", "CLAUDE_CODE_DISABLE_FAST_MODE", "CLAUDE_CODE_DISABLE_FEATURE_FLAGS",
    "CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY", "CLAUDE_CODE_DISABLE_FILE_CHECKPOINTING",
    "CLAUDE_CODE_DISABLE_FILE_MENTIONS", "CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS",
    "CLAUDE_CODE_DISABLE_INLINE_SHELL_RM_PROMPT", "CLAUDE_CODE_DISABLE_LEGACY_MODEL_REMAP",
    "CLAUDE_CODE_DISABLE_MCP_TASK_BACKGROUND", "CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK",
    "CLAUDE_CODE_DISABLE_MOUNTED_DRIVE_RM_PROMPT", "CLAUDE_CODE_DISABLE_MOUSE", "CLAUDE_CODE_DISABLE_MOUSE_CLICKS",
    "CLAUDE_CODE_DISABLE_MTLS_RELOAD_ON_STALE_CONNECTION", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC",
    "CLAUDE_CODE_DISABLE_NONSTREAMING_FALLBACK", "CLAUDE_CODE_DISABLE_NOTIFICATION_PRESENCE_CHECK",
    "CLAUDE_CODE_DISABLE_OFFICIAL_MARKETPLACE_AUTOINSTALL", "CLAUDE_CODE_DISABLE_PERMISSION_PROMPT_NOTIFY_HOOKS",
    "CLAUDE_CODE_DISABLE_POLICY_SKILLS", "CLAUDE_CODE_DISABLE_POWERSHELL_CMD_RM_DENY",
    "CLAUDE_CODE_DISABLE_PROXY_SCHEME_REPAIR", "CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK",
    "CLAUDE_CODE_DISABLE_REPLAYED_THINKING_PROBE", "CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION",
    "CLAUDE_CODE_DISABLE_SHELL_HEAD_START", "CLAUDE_CODE_DISABLE_SHIP", "CLAUDE_CODE_DISABLE_STREAM_DAMAGE_CHECK",
    "CLAUDE_CODE_DISABLE_STRUCTURED_OUTPUTS", "CLAUDE_CODE_DISABLE_SUBSTITUTION_RM_PROMPT",
    "CLAUDE_CODE_DISABLE_TERMINAL_TITLE", "CLAUDE_CODE_DISABLE_THINKING",
    "CLAUDE_CODE_DISABLE_ULTRAREVIEW_TRUST_CHECK", "CLAUDE_CODE_DISABLE_ULTRATHINK",
    "CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR", "CLAUDE_CODE_DISABLE_UNKNOWN_MODEL_WINDOW_ENFORCEMENT",
    "CLAUDE_CODE_DISABLE_VIRTUAL_SCROLL", "CLAUDE_CODE_DISABLE_WEB_FETCH",
    "CLAUDE_CODE_DISABLE_WINDOWS_SHELL_LAUNCHER", "CLAUDE_CODE_DISABLE_WORKFLOWS",
    "CLAUDE_CODE_DROP_UNAVAILABLE_DEFERRED_TOOL", "CLAUDE_CODE_EFFORT_LEVEL", "CLAUDE_CODE_EMIT_SESSION_STATE_EVENTS",
    "CLAUDE_CODE_ENABLE_AUTO_MODE", "CLAUDE_CODE_ENABLE_AWAY_SUMMARY", "CLAUDE_CODE_ENABLE_BACKGROUND_PLUGIN_REFRESH",
    "CLAUDE_CODE_ENABLE_CFC", "CLAUDE_CODE_ENABLE_FEEDBACK_SURVEY_FOR_OTEL",
    "CLAUDE_CODE_ENABLE_FINE_GRAINED_TOOL_STREAMING", "CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY",
    "CLAUDE_CODE_ENABLE_OPUS_4_7_FAST_MODE", "CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION",
    "CLAUDE_CODE_ENABLE_SHARE_BUNDLE", "CLAUDE_CODE_ENABLE_TELEMETRY", "CLAUDE_CODE_ENABLE_TODO_TOOLS",
    "CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS", "CLAUDE_CODE_EXIT_AFTER_STOP_DELAY",
    "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS", "CLAUDE_CODE_EXPERIMENTAL_CODE_MODE", "CLAUDE_CODE_EXTRA_BODY",
    "CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS", "CLAUDE_CODE_FORCE_SESSION_PERSISTENCE",
    "CLAUDE_CODE_FORCE_STRIKETHROUGH", "CLAUDE_CODE_FORCE_SYNC_OUTPUT", "CLAUDE_CODE_FORCE_TERMINAL_IMAGES",
    "CLAUDE_CODE_FORK_SUBAGENT", "CLAUDE_CODE_FORWARD_SUBAGENT_TEXT", "CLAUDE_CODE_FULL_SIGN_IN_LINK",
    "CLAUDE_CODE_GATEWAY_HINT_HEADERS", "CLAUDE_CODE_GATEWAY_MODEL_DISCOVERY_TIMEOUT_MS", "CLAUDE_CODE_GIT_BASH_PATH",
    "CLAUDE_CODE_GLOB_HIDDEN", "CLAUDE_CODE_GLOB_NO_IGNORE", "CLAUDE_CODE_GLOB_TIMEOUT_SECONDS",
    "CLAUDE_CODE_GOAL_CHECKIN_MINUTES", "CLAUDE_CODE_GZIP_REQUEST_BODIES", "CLAUDE_CODE_HIDE_CWD",
    "CLAUDE_CODE_IDE_HOST_OVERRIDE", "CLAUDE_CODE_IDE_SKIP_AUTO_INSTALL", "CLAUDE_CODE_IDE_SKIP_VALID_CHECK",
    "CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS", "CLAUDE_CODE_LOOP_KEEPALIVE", "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS",
    "CLAUDE_CODE_MAX_CONTEXT_TOKENS", "CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH", "CLAUDE_CODE_MAX_OUTPUT_TOKENS",
    "CLAUDE_CODE_MAX_RETRIES", "CLAUDE_CODE_MAX_SUBAGENTS_PER_SESSION", "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH",
    "CLAUDE_CODE_MAX_TURNS", "CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION", "CLAUDE_CODE_MCP_ALLOWLIST_ENV",
    "CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS", "CLAUDE_CODE_MCP_STARTUP_WAIT_MS", "CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT",
    "CLAUDE_CODE_NATIVE_CURSOR", "CLAUDE_CODE_NEW_INIT", "CLAUDE_CODE_NONBLOCKING_STDOUT",
    "CLAUDE_CODE_NONSTREAMING_TIMEOUT_RETRIES", "CLAUDE_CODE_NO_FLICKER", "CLAUDE_CODE_OAUTH_REFRESH_TOKEN",
    "CLAUDE_CODE_OAUTH_SCOPES", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_OPUS_4_6_FAST_MODE_OVERRIDE",
    "CLAUDE_CODE_OTEL_CONTENT_MAX_LENGTH", "CLAUDE_CODE_OTEL_DIAG_STDERR", "CLAUDE_CODE_OTEL_FLUSH_TIMEOUT_MS",
    "CLAUDE_CODE_OTEL_HEADERS_HELPER_DEBOUNCE_MS", "CLAUDE_CODE_OTEL_SHUTDOWN_TIMEOUT_MS",
    "CLAUDE_CODE_OVERLOADED_RETRY_BASE_DELAY_MS", "CLAUDE_CODE_OVERLOADED_RETRY_MAX_DELAY_MS",
    "CLAUDE_CODE_PACKAGE_MANAGER_AUTO_UPDATE", "CLAUDE_CODE_PERFORCE_MODE", "CLAUDE_CODE_PLUGIN_CACHE_DIR",
    "CLAUDE_CODE_PLUGIN_DIRS", "CLAUDE_CODE_PLUGIN_DIR_WATCH", "CLAUDE_CODE_PLUGIN_GIT_TIMEOUT_MS",
    "CLAUDE_CODE_PLUGIN_KEEP_MARKETPLACE_ON_FAILURE", "CLAUDE_CODE_PLUGIN_PREFER_HTTPS",
    "CLAUDE_CODE_PLUGIN_SEED_DIR", "CLAUDE_CODE_POWERSHELL_RESPECT_EXECUTION_POLICY",
    "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS", "CLAUDE_CODE_PROCESS_WRAPPER", "CLAUDE_CODE_PROJECT_DIR_NAME",
    "CLAUDE_CODE_PROMPT_CACHE_TTL", "CLAUDE_CODE_PROPAGATE_TRACEPARENT", "CLAUDE_CODE_PROXY_RESOLVES_HOSTS",
    "CLAUDE_CODE_RESTRICTED", "CLAUDE_CODE_RESUME_HINT_COMMAND", "CLAUDE_CODE_RESUME_INTERRUPTED_TURN",
    "CLAUDE_CODE_RESUME_INTERRUPTED_TURN_MAX_AGE_MS", "CLAUDE_CODE_RESUME_PROMPT",
    "CLAUDE_CODE_RESUME_SHOWS_CUT_OFF_CALLS", "CLAUDE_CODE_RETRY_WATCHDOG", "CLAUDE_CODE_RETRY_WATCHDOG_MAX_WAIT_MS",
    "CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS", "CLAUDE_CODE_SAFE_MODE", "CLAUDE_CODE_SCRIPT_CAPS",
    "CLAUDE_CODE_SCROLL_SPEED", "CLAUDE_CODE_SEND_FEEDBACK", "CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS",
    "CLAUDE_CODE_SHELL", "CLAUDE_CODE_SHELL_PREFIX", "CLAUDE_CODE_SIMPLE", "CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT",
    "CLAUDE_CODE_SKIP_ANTHROPIC_AWS_AUTH", "CLAUDE_CODE_SKIP_ANTHROPIC_GOOGLE_CLOUD_AUTH",
    "CLAUDE_CODE_SKIP_AWS_CRED_CACHE", "CLAUDE_CODE_SKIP_BEDROCK_AUTH", "CLAUDE_CODE_SKIP_FAST_MODE_NETWORK_ERRORS",
    "CLAUDE_CODE_SKIP_FAST_MODE_ORG_CHECK", "CLAUDE_CODE_SKIP_FOUNDRY_AUTH", "CLAUDE_CODE_SKIP_MANTLE_AUTH",
    "CLAUDE_CODE_SKIP_MODEL_ACCESS_MEMORY", "CLAUDE_CODE_SKIP_PROMPT_HISTORY", "CLAUDE_CODE_SKIP_VERTEX_AUTH",
    "CLAUDE_CODE_STOP_HOOK_BLOCK_CAP", "CLAUDE_CODE_STRICT_INLINE_SHELL_RM_PROMPT", "CLAUDE_CODE_SUBAGENT_EFFORT",
    "CLAUDE_CODE_SUBAGENT_HISTORY", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE", "CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL",
    "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB", "CLAUDE_CODE_SYNC_PLUGIN_INSTALL",
    "CLAUDE_CODE_SYNC_PLUGIN_INSTALL_TIMEOUT_MS", "CLAUDE_CODE_SYNC_SKILLS",
    "CLAUDE_CODE_SYNC_SKILLS_INSTALL_TIMEOUT_MS", "CLAUDE_CODE_SYNC_SKILLS_WAIT_TIMEOUT_MS",
    "CLAUDE_CODE_SYNTAX_HIGHLIGHT", "CLAUDE_CODE_TMPDIR", "CLAUDE_CODE_TMUX_TRUECOLOR",
    "CLAUDE_CODE_TOOL_MEMORY_CGROUP_EXCLUDE", "CLAUDE_CODE_TOOL_MEMORY_LIMIT", "CLAUDE_CODE_TRANSCRIPT_LOCAL_GC",
    "CLAUDE_CODE_USER_DIALOG_TIMEOUT_MS", "CLAUDE_CODE_USE_ANTHROPIC_AWS", "CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD",
    "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_FOUNDRY", "CLAUDE_CODE_USE_MANTLE", "CLAUDE_CODE_USE_POWERSHELL_TOOL",
    "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_WARN_DISK_FREE_GIB", "CLAUDE_CODE_WARN_MEMORY_FREE_GIB",
    "CLAUDE_CODE_WEBFETCH_CACHE_TTL_MS", "CLAUDE_CODE_WEBFETCH_DEADLINE_MS", "CLAUDE_CODE_WEBFETCH_SILENCE_MS",
    "CLAUDE_CODE_WEB_SEARCH_REFILLS_PER_HOUR", "CLAUDE_CODE_WORKER_CHECKIN_SCHEDULE",
    "CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS", "CLAUDE_CODE_WORKFLOW_PREFIX_STAGGER_MS",
    "CLAUDE_CODE_YOU_SHOULD_KNOW_DEBUG",
)
SECRET_WORDS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "PASSWD", "CREDENTIAL", "COOKIE")

PROMPT = """You are doing one role of a Refit run, headless. The brief below is your whole task.

Three rules for this run:
1. There is no tool to write files in this run. Do not try to write the result file that the brief names.
2. Use only the tools you have. Read (and Grep and Glob, where you have them) show files in the working folders. You already work in the
   project folder, so run git without -C. Bash is for git diff, git log, git show and git status, and for the
   read-only commands that Claude Code allows in the working folders (ls, cat, grep and similar). Anything that
   writes is refused: do not try to change anything. Read files in small parts, because your working memory is
   limited.
3. End your answer with the result as one JSON object that follows the schema below, and write nothing after it.
   Give the JSON as plain text (a ```json fence is fine). The reader takes the last JSON object in your answer.

THE SCHEMA THE RESULT MUST FOLLOW
{schema}

THE BRIEF
{brief}
"""


def die(msg, code=2):
    print(f"run_role: {msg}", file=sys.stderr)
    sys.exit(code)


def read_text(path, what):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        die(f"cannot read {what} {path}: {e}")


def shown_url(url):
    """The base URL as it may be printed: scheme, host, port and path only. A user name, a password, a query and a
    fragment are left out, because a gateway key is sometimes put there."""
    try:
        p = urllib.parse.urlsplit(url)
        host = p.hostname or ""
        if ":" in host:
            host = f"[{host}]"
        port = f":{p.port}" if p.port else ""
    except ValueError:
        return "(not shown: not a valid URL)"
    if not p.scheme or not host:
        return "(not shown: not a valid URL)"
    return f"{p.scheme}://{host}{port}{p.path}"


def parse_engine_env(path):
    """KEY=VALUE lines; blank lines and # comments allowed; 'export ' and one pair of quotes tolerated."""
    env = {}
    for n, line in enumerate(read_text(path, "the engine env file").splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("export "):
            s = s[7:].lstrip()
        if "=" not in s:
            die(f"{path} line {n}: expected KEY=VALUE")
        k, v = s.split("=", 1)
        k, v = k.strip(), v.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k):
            die(f"{path} line {n}: the text before '=' is not a variable name (the line is not shown, it may hold a secret)")
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]
        env[k] = v
    return env


def allow_rules(cwd):
    """The allow rules: read-only git, and git -C with the exact --cwd path (the briefs write git -C "<DEV>" ...).
    No "*" stands before the subcommand, because such a "*" also matches git -c core.fsmonitor=<script>."""
    rules = [f"Bash(git {c} *)" for c in GIT_READ]
    rules += [f'Bash(git -C "{cwd}" {c} *)' for c in GIT_READ]
    if " " not in cwd:
        rules += [f"Bash(git -C {cwd} {c} *)" for c in GIT_READ]
    return rules


def child_env(engine, engine_env, keep_endpoint=False):
    """The environment the claude child gets. Never printed, except the names of dropped proxy variables."""
    env = dict(os.environ)
    if engine == "claude":
        # The owner's environment, except (1) the variables of a Claude Code session that may have started us and (2) the
        # recipe 2 tuning variables, which describe a local model. --keep-endpoint keeps (2): the caller has said that
        # the endpoint serves Claude.
        for k in list(env):
            if k in SESSION_VARS:
                del env[k]
            elif k.startswith("CLAUDE_CODE_") and k not in DOCUMENTED_CLAUDE_CODE_VARS:
                del env[k]
            elif k in TUNING_VARS and not keep_endpoint:
                del env[k]
        return env
    # model: nothing of yours that looks like a credential may reach another server, and no Claude session variable.
    for k in list(env):
        up = k.upper()
        if (up.startswith(("ANTHROPIC_", "CLAUDE", "MCP_", "AWS_", "GOOGLE_", "AZURE_", "OPENAI_", "GEMINI_"))
                or up in ("SSH_AUTH_SOCK", "SSH_AGENT_PID")
                or any(w in up for w in SECRET_WORDS)):
            del env[k]
        elif up in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY") and "@" in env[k]:      # a password in the URL
            print(f"run_role: dropped the proxy variable {k} (its value holds a user name or password)", flush=True)
            del env[k]
    env.update(engine_env)
    host = re.sub(r"^\w+://", "", engine_env.get("ANTHROPIC_BASE_URL", "")).split("/")[0].rsplit(":", 1)[0].strip("[]")
    if host in ("127.0.0.1", "localhost", "::1"):                      # a proxy variable must not catch a local server
        for k in ("NO_PROXY", "no_proxy"):
            env[k] = ",".join(x for x in (env.get(k, ""), "127.0.0.1", "localhost", "::1") if x)
    return env


def claude_supports(flag, env):
    try:
        r = subprocess.run(["claude", "--help"], capture_output=True, text=True, timeout=60, env=env)
    except (OSError, subprocess.SubprocessError):
        return False
    return flag in (r.stdout + r.stderr)


def last_json_object(text, schema=None):
    """The last top-level JSON object in text; when a schema is given, the last one that is valid for it, if any."""
    dec = json.JSONDecoder()
    found, i = [], 0
    while True:
        i = text.find("{", i)
        if i < 0:
            break
        try:
            obj, end = dec.raw_decode(text, i)
        except ValueError:
            i += 1
            continue
        if isinstance(obj, dict):
            found.append(obj)
        i = end
    if not found:
        return None
    if schema is not None:
        for obj in reversed(found):
            if not cr.validate(obj, schema):
                return obj
    return found[-1]


def take_lock(path):
    if fcntl is None:
        print("run_role: no file locks on this system; continuing without the lock", file=sys.stderr)
        return None
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    f = open(path, "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print(f"run_role: waiting for the lock {path} (another job holds it)", flush=True)
        fcntl.flock(f, fcntl.LOCK_EX)
    return f


def kill_group(p):
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def run_claude(cmd, env, cwd, prompt, seconds):
    """Run the command in its own process group. Returns (stdout, stderr, returncode, timed_out)."""
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         cwd=cwd, env=env, start_new_session=True)
    try:
        out, err = p.communicate(input=prompt, timeout=max(1.0, seconds))
        return out, err, p.returncode, False
    except subprocess.TimeoutExpired:
        kill_group(p)
        try:
            out, err = p.communicate(timeout=20)
        except subprocess.SubprocessError:
            out, err = "", ""
        return out or "", err or "", None, True
    except BaseException:
        kill_group(p)
        raise


def form_for_person(a, schema):
    stem = os.path.splitext(os.path.abspath(a.brief))[0]
    form = stem + ".form.json"
    kept = os.path.exists(form)
    if not kept:
        with open(form, "w", encoding="utf-8") as f:
            json.dump(cr.skeleton(schema), f, indent=2, ensure_ascii=False)
            f.write("\n")
    result = os.path.abspath(a.result) if a.result else stem + "-result.json"
    check = f'python3 "{os.path.join(HERE, "check_result.py")}" "{result}" --schema "{os.path.abspath(a.schema)}"'
    print(f"run_role: engine=person, no model is used")
    print(f"  1. Read the brief:   {os.path.abspath(a.brief)}")
    print(f"  2. Fill in the form: {form}" + ("  (kept: it already existed)" if kept else ""))
    print("     Replace every \"<fill in: ...>\" and every null. Where the brief finds nothing, use an empty list [].")
    print(f"  3. Save the filled form as: {result}")
    print(f"  4. Check it:         {check}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--engine", required=True, choices=["claude", "model", "person"])
    ap.add_argument("--brief", required=True, help="the brief (from render_brief.py, or any text)")
    ap.add_argument("--schema", required=True, help="the schema the result must follow (schemas/*.json)")
    ap.add_argument("--result", help="where to write the checked result (default: <brief stem>-result.json)")
    ap.add_argument("--cwd", default=".", help="the folder the agent works in, usually DEV (default: .)")
    ap.add_argument("--engine-env", help="engine model: a file of KEY=VALUE lines (see templates/engine.env.example)")
    ap.add_argument("--timeout", type=float, default=60, metavar="MINUTES", help="default 60; on timeout the whole process group is killed")
    ap.add_argument("--tools", default=DEFAULT_TOOLS, help=f"the built-in tools to offer (default {DEFAULT_TOOLS})")
    ap.add_argument("--allow", action="append", default=[], metavar="ENTRY",
                    help="an extra allowedTools entry, for example 'Bash(bash /path/gate.sh *)'; repeatable")
    ap.add_argument("--add-dir", action="append", default=[], metavar="DIR",
                    help="a folder besides --cwd and the brief's folder that the agent may read; repeatable")
    ap.add_argument("--model", metavar="NAME", help="passed to claude as --model (both engines); with engine model it "
                    "overrides ANTHROPIC_MODEL. Lets a second opinion use a cheaper Claude model, for example haiku")
    ap.add_argument("--keep-raw", action="store_true",
                    help="also save the raw CLI output as <result stem>.raw.txt when the result is valid (shows the "
                         "permission denials and the final text afterwards)")
    ap.add_argument("--keep-endpoint", action="store_true",
                    help="engine claude only: do not refuse when ANTHROPIC_BASE_URL is set, keep the local-model tuning "
                         "variables (except CLAUDE_CODE_SUBAGENT_MODEL, which is always dropped), and do not require a "
                         "Claude model. Use it when that address is a gateway that serves Claude")
    ap.add_argument("--no-json-schema", action="store_true", help="do not pass --json-schema; take the last JSON object of the answer")
    ap.add_argument("--no-lock", action="store_true", help="engine model: do not take the machine-wide lock")
    ap.add_argument("--lock", default=DEFAULT_LOCK, metavar="FILE",
                    help="engine model: the lock file (default: the one refit_shots.py uses, so a local model and the "
                         "screenshot browser never run at once)")
    a = ap.parse_args()

    schema_text = read_text(a.schema, "the schema")
    try:
        schema = json.loads(schema_text)
    except ValueError as e:
        die(f"{a.schema} is not valid JSON: {e}")
    brief = read_text(a.brief, "the brief")
    stem = os.path.splitext(os.path.abspath(a.brief))[0]
    result_path = os.path.abspath(a.result) if a.result else stem + "-result.json"

    if a.keep_endpoint and a.engine != "claude":
        die("--keep-endpoint is only for --engine claude")
    if a.engine == "person":
        return form_for_person(a, schema)

    cwd = os.path.abspath(a.cwd)
    if not os.path.isdir(cwd):
        die(f"--cwd {cwd} is not a folder")
    if a.model is not None and not a.model.strip():
        die("--model is empty. Give a model name, or leave --model out")
    engine_env = {}
    if a.engine == "model":
        if not a.engine_env:
            die("--engine model needs --engine-env FILE (copy templates/engine.env.example)")
        engine_env = dict(DEFAULT_ENGINE_ENV)
        engine_env.update(parse_engine_env(a.engine_env))
        if a.model:
            engine_env["ANTHROPIC_MODEL"] = a.model.strip()
        if not engine_env.get("ANTHROPIC_BASE_URL"):
            die(f"{a.engine_env} must set ANTHROPIC_BASE_URL (the server's address, without /v1 at the end)")
        if not engine_env.get("ANTHROPIC_MODEL"):
            print("run_role: warning: ANTHROPIC_MODEL is not set; list the id with GET <base url>/v1/models", file=sys.stderr)
        if not engine_env.get("ANTHROPIC_AUTH_TOKEN") and not engine_env.get("ANTHROPIC_API_KEY"):
            engine_env["ANTHROPIC_AUTH_TOKEN"] = "not-needed-for-a-local-server"
    if a.engine == "claude" and not a.keep_endpoint and os.environ.get("ANTHROPIC_BASE_URL"):
        unset = "unset " + " ".join(RECIPE2_VARS)
        die("engine claude refuses to run: ANTHROPIC_BASE_URL is set in this shell, so Claude Code would talk to that "
            "address, not to Claude. Run it from a shell without the recipe 2 variables of references/engines.md:\n"
            f"  {unset}\n"
            "Or pass --keep-endpoint, when that address is a gateway that serves Claude.")
    env = child_env(a.engine, engine_env, a.keep_endpoint)
    if not claude_supports("--print", env):
        die("the claude command is missing or does not answer; engines claude and model need Claude Code")

    adds = []
    for d in [os.path.dirname(os.path.abspath(a.brief))] + [os.path.abspath(x) for x in a.add_dir]:
        if d != cwd and d not in adds:
            adds.append(d)
    base = ["claude", "-p", "--output-format", "json", "--no-session-persistence", "--strict-mcp-config",
            "--settings", json.dumps(SETTINGS), "--permission-mode", "dontAsk"]
    if claude_supports("--setting-sources", env):          # the project's own settings and .mcp.json must not load
        base += ["--setting-sources", "user"]
    if a.model:
        base += ["--model", a.model.strip()]
    base += ["--tools", a.tools, "--disallowedTools"] + NEVER_TOOLS + DENY_GIT + ["--allowedTools"] + allow_rules(cwd) + a.allow
    if a.engine == "model":
        base.append("--bare")
    for d in adds:
        base += ["--add-dir", d]
    use_schema = (not a.no_json_schema) and claude_supports("--json-schema", env)
    prev = os.path.splitext(result_path)[0] + ".prev.json"
    if os.path.exists(result_path):
        os.replace(result_path, prev)
        print(f"run_role: the earlier result {result_path} was renamed to {prev}", flush=True)
    prompt = PROMPT.format(schema=json.dumps(schema, indent=1), brief=brief)

    lock = None
    if a.engine == "model" and not a.no_lock:
        lock = take_lock(os.path.abspath(os.path.expanduser(a.lock)))

    shown = ""
    if a.engine == "model":
        shown = " base=" + shown_url(engine_env["ANTHROPIC_BASE_URL"]) + (" model=" + engine_env["ANTHROPIC_MODEL"] if engine_env.get("ANTHROPIC_MODEL") else "")
    print(f"run_role: engine={a.engine}{shown} cwd={cwd} json-schema={'on' if use_schema else 'off'} timeout={a.timeout:g} min", flush=True)

    start = time.time()
    deadline = start + a.timeout * 60
    attempts = [True, False] if (use_schema and a.engine == "model") else [use_schema]
    result, data, raw, how, problems = None, {}, "", "", []
    try:
        for n, with_schema in enumerate(attempts):
            cmd = base + (["--json-schema", json.dumps(schema)] if with_schema else [])
            out, err, rc, timed_out = run_claude(cmd, env, cwd, prompt, deadline - time.time())
            raw = out + (("\n--- stderr ---\n" + err) if err.strip() else "")
            if timed_out:
                _save_raw(result_path, raw)
                print(f"run_role: engine={a.engine} TIMEOUT after {int(time.time() - start)} s (limit {a.timeout:g} min); process group killed; "
                      f"raw output saved as {_raw_path(result_path)}")
                return 3
            try:
                data = json.loads(out)
                if not isinstance(data, dict):
                    data = {}
            except ValueError:
                data = {}
            result, how = None, ""
            if isinstance(data.get("structured_output"), dict):
                result, how = data["structured_output"], "structured output"
            elif isinstance(data.get("result"), str):
                result, how = last_json_object(data["result"], schema), "last JSON object in the answer"
            if result is None:
                how = ""
                problems = [f"no result found ({'the CLI reported an error: ' + str(data.get('result'))[:200] if data.get('is_error') else 'no JSON object in the answer'}; exit code {rc})"]
            else:
                problems = cr.validate(result, schema)
            if result is not None and not problems:
                break
            if n + 1 < len(attempts):
                why = "; ".join(problems[:2])[:300]
                print(f"run_role: no valid result with --json-schema after {time.time() - start:.0f} s ({why}); "
                      "trying again without it (text extraction)", flush=True)
    finally:
        if lock:
            lock.close()

    took = time.time() - start
    usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
    parts = [f"engine={a.engine}"]
    mu = data.get("modelUsage") if isinstance(data.get("modelUsage"), dict) else {}

    def weight(k):
        v = mu.get(k)
        return sum(int(v.get(x) or 0) for x in ("inputTokens", "outputTokens")) if isinstance(v, dict) else 0
    models = sorted(mu, key=weight, reverse=True)       # the model that did most of the work first; side calls may add others
    if models:
        parts.append("model=" + models[0] + (f" (and {', '.join(models[1:])})" if len(models) > 1 else ""))
    elif engine_env.get("ANTHROPIC_MODEL"):
        parts.append("model=" + engine_env["ANTHROPIC_MODEL"])
    parts.append(f"duration={took:.0f}s")
    if usage:
        tin = sum(int(usage.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        parts.append(f"tokens in={tin} out={int(usage.get('output_tokens') or 0)}")
    if a.engine == "claude" and isinstance(data.get("total_cost_usd"), (int, float)):
        parts.append(f"cost=${data['total_cost_usd']:.4f}")
    if isinstance(data.get("num_turns"), int):
        parts.append(f"turns={data['num_turns']}")
    denied = data.get("permission_denials")
    if isinstance(denied, list) and denied:
        parts.append(f"permission_denials={len(denied)}")

    if a.engine == "claude" and not a.keep_endpoint and not (models and "claude" in models[0].lower()):
        _save_raw(result_path, raw)
        who = f"the model {models[0]!r}" if models else "no model (the CLI reported none)"
        print(f"run_role: {' '.join(parts)} NOT ACCEPTED: engine claude ran on {who}, which is not a Claude model, so no "
              f"result file was written; raw output saved as {_raw_path(result_path)}. "
              "Pass --keep-endpoint only if your endpoint serves Claude.")
        return 1
    if result is not None and not problems:
        os.makedirs(os.path.dirname(result_path), exist_ok=True)
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
            f.write("\n")
        kept = ""
        if a.keep_raw:
            _save_raw(result_path, raw)
            kept = f"; raw output kept as {_raw_path(result_path)}"
        print(f"run_role: {' '.join(parts)} result=VALID (from the {how}) -> {result_path}{kept}")
        return 0
    _save_raw(result_path, raw)
    print(f"run_role: {' '.join(parts)} result=INVALID; raw answer saved as {_raw_path(result_path)}")
    for p in problems[:30]:
        print("  " + p)
    return 1


def _raw_path(result_path):
    return os.path.splitext(result_path)[0] + ".raw.txt"


def _save_raw(result_path, raw):
    os.makedirs(os.path.dirname(result_path), exist_ok=True)
    with open(_raw_path(result_path), "w", encoding="utf-8") as f:
        f.write(raw)


if __name__ == "__main__":
    sys.exit(main())
