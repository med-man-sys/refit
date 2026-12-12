# Try Refit in ten minutes

Start with the CLI to check that the browser works. It runs without a Claude account or model calls.
The optional plugin adds instructions for Claude Code; using those instructions in a chat consumes model usage.

## 1. Download and set up

Download `refit-1.4.1.zip` and `refit-1.4.1.sha256` from the
[release](https://github.com/med-man-sys/refit/releases/tag/v1.4.1). On Linux, from the download folder:

```bash
sha256sum -c refit-1.4.1.sha256
unzip refit-1.4.1.zip
cd refit-1.4.1
python3 -m venv .venv
.venv/bin/python -m pip install playwright==1.66.0
.venv/bin/python -m playwright install chromium
```

Use Python 3.10 or newer. On macOS, the checksum command is `shasum -a 256 -c refit-1.4.1.sha256`;
macOS has not been verified here. On Windows use WSL; native Windows is unsupported by the browser lock.
If `venv` is unavailable, install your operating system's Python venv package. If Chromium reports missing
system libraries on Linux, Playwright's `install --with-deps chromium` installs them and may need administrator
rights. A virtual environment isolates Python packages, not operating system libraries.

## 2. See a passing check and a failing check

From the unzipped repository root:

```bash
.venv/bin/python refit-check "file://$PWD/demo/after/index.html" --driver playwright --offline --strict --out /tmp/refit-trial --name after
echo $?
.venv/bin/python refit-check "file://$PWD/demo/before.html" --driver playwright --offline --strict --out /tmp/refit-trial --name before
echo $?
```

The first exit code should be **0**, the second **1**. The second command intentionally finds page defects;
that is a successful demonstration of the checker. Exit **2** means setup or execution failed.

Open `/tmp/refit-trial/after-report.html` and `before-report.html` in your browser for the complete
offline reports. They group findings by viewport, embed screenshots and separate automated results
from unassessed human-review questions. Their suggestions are guidance rather than verified repairs.

You can also open `/tmp/refit-trial/after-390x844.png` and `before-390x844.png` in your image viewer.
Also compare the `960x960` and `1366x768` images. Each has a matching JSON report;
`before-summary.json` and `after-summary.json` collect the results.

These are **synthetic greenhouse fixtures**, with fictional data and prepared corrections. They are not the real
dashboard design shown in the main README. The checker records problems; it does not edit or repair the page.
Visual lint cannot prove that an "OK" label is truthful. Read the screenshots as well as the reports.

## 3. Optional: install the Claude Code plugin

In your terminal, with Claude Code installed:

```bash
claude plugin marketplace add med-man-sys/refit
claude plugin install refit@refit
claude plugin list
```

For the downloaded version, replace the first command's repository name with the absolute path to the
unzipped folder. Use a fresh extraction without `.venv`, or install the plugin before the Python setup:
Claude Code 2.1.239 copied the local folder's virtual environment into its plugin cache during this test.
The equivalent commands inside Claude Code start with `/plugin`; see the
[official installation guide](https://code.claude.com/docs/en/plugins/install).
Start a new Claude Code session after installing, then ask:

> Use Refit Check on my local page. Report findings only. Do not change the source.

Give it the page's local URL or file path. For an HTTP development server, omit `--offline` if it requires
other origins; that option allows same-origin traffic and is not a network sandbox.

## 4. Tell us where you got stuck

Try this on a UI you can share, or keep your own screenshots private. Use the repository's
[first-run feedback form](https://github.com/med-man-sys/refit/issues/new?template=first_run.md).
Useful feedback answers four questions:

- Did installation and the two fixture commands work? Include OS, Python and Claude Code versions if relevant.
- Did the difference between a page defect and a checker failure make sense?
- What was the most useful finding, or an apparent false positive?
- Which instruction needed explaining?

Remove private URLs, paths, identifiers, credentials and business data from anything you attach.
The initial target is feedback from 3–5 people; no external tester results are claimed yet.

## Recorded verification

See [the 1.4.1 release checks](release-1.4.1.md) for current install validation and
the [earlier first-run record](first-run-validation.md) for the initial environment and limits.
The [walkthrough](../demo/README.md#replay-the-check) can be regenerated from executed checks.
