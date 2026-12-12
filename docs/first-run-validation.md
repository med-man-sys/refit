# First-run verification — 2026-12-12

Tested the public **v1.3.0** release ZIP, downloaded from GitHub rather than copied from the development checkout.
The published checksum matched:

```text
e446a8f73ac0863cd3eef7b166300d1bc76f60a309a23bc5179e8983bd6a0ebe  refit-1.3.0.zip
```

Environment: Linux x86_64, Python 3.12.13, Playwright 1.66.0 and Claude Code 2.1.239.
A new virtual environment was bootstrapped with uv and ensurepip, followed by the documented pip install.
Chromium and its headless shell were downloaded into an empty, separate browser directory.
Playwright used its Ubuntu 24.04 fallback build on this host. Existing OS libraries were used;
this was not a clean operating-system VM or a macOS/Windows test.

| Check | Observed result |
| --- | --- |
| Release ZIP SHA-256 | Matches the published checksum |
| Local ZIP marketplace + plugin install | Installed and enabled, version 1.3.0 |
| GitHub marketplace + plugin install | Installed; both `refit` and `refit-check` discovered |
| Broken fixture, strict CLI | Exit 1; 11 hard classes at 1366×768, 12 at 960×960 and 390×844 |
| Corrected fixture, strict CLI | Exit 0; zero hard classes or warnings at all three sizes |
| Actual viewport and PNG dimensions | All six match the requested sizes |
| Fixture behavior and mutation suite | Exit 0; 39 assertions and 121 mutation cases pass |
| Generated walkthrough | Three steps inspected; controls work; no JS errors or horizontal overflow at 1280px and 390px |

The two plugin installation routes used separate `CLAUDE_CONFIG_DIR` directories. This verifies installation
and component discovery, not an authenticated Claude conversation, autonomous repair, model quality or cost.
No model calls were made. External tester feedback is still pending.
The local marketplace installer copied an existing `.venv` into its cache (17 MB with pip alone), so the guide
recommends a fresh extraction for local plugin installation. The GitHub route does not include that environment.

The accompanying HTML and video replay these actual CLI results using the prepared before/after fixtures.
`refit-walkthrough-evidence.json` in the release attachments includes the source-file hashes, viewport results
and UTC recording timestamp. Raw reports remain local because they include local filesystem paths.

Follow-up changes: consistent virtual-environment instructions, explicit expected exit codes, a first-run
guide and feedback template, and a reproducible walkthrough generator. CI now exercises files extracted from
`git archive` so development-only files cannot silently satisfy the browser demonstration.

A later [supervised one-upgrade trial](supervised-trial.md) records actual authenticated Claude audit/implementation calls, independent review, installation and rollback. The installation-only limits above apply to the earlier 1.3.0 first-run checks.
