"""Execute and optionally record a gate/install demonstration in disposable repositories.

No model is called. The displayed terminal output comes from the executed commands.
The author prepares the broken and corrected changes; this is not an autonomous repair.
"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--record', action='store_true', help='record a 40-second browser presentation with Playwright')
    args = parser.parse_args()
    source, out = args.source.resolve(), args.out.resolve()
    if out == source or source in out.parents:
        parser.error('output must be outside the source tree')
    out.mkdir(parents=True, exist_ok=False)
    dev, live = out / 'dev', out / 'live'
    dev.mkdir()
    env = dict(os.environ, TZ='UTC')

    def run(command, cwd=dev):
        return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True)

    def git(*args, cwd=dev):
        result = run(['git', *args], cwd)
        if result.returncode:
            raise RuntimeError(result.stderr)
        return result.stdout.strip()

    git('init', '-q', '-b', 'main')
    git('config', 'user.name', 'Refit demo')
    git('config', 'user.email', 'demo@example.invalid')
    good = "function label(reading) { return reading === null ? 'No reading' : String(reading); }\nmodule.exports = {label};\n"
    (dev / 'page.js').write_text(good)
    (dev / 'test.js').write_text("const assert = require('node:assert/strict');\nconst {label} = require('./page.js');\nassert.equal(label(null), 'No reading', 'missing data must not look like zero');\nassert.equal(label(0), '0', 'measured zero must remain zero');\nconsole.log('PASS: missing reading and valid zero remain distinct');\n")
    git('add', 'page.js', 'test.js')
    git('commit', '-qm', 'Fictional status widget baseline')
    base = git('rev-parse', 'HEAD')
    git('clone', '-q', str(dev), str(live), cwd=out)
    (out / 'gate.tsv').write_text('status-contract\tnode test.js\n')
    scripts = source / 'skills/refit/scripts'
    receipt = out / 'gate/gate-result.json'
    gate = ['bash', str(scripts / 'gate.sh'), str(out / 'gate.tsv'), str(out / 'gate'), str(dev)]
    install = ['bash', str(scripts / 'install.sh'), '--dev', str(dev), '--live', str(live), '--gate-result', str(receipt)]
    events = []
    page = context = browser = playwright = lock = None
    try:
        if args.record:
            from playwright.sync_api import sync_playwright
            lock_path = Path.home() / '.cache/refit/browser.lock'
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            lock = lock_path.open('w')
            fcntl.flock(lock, fcntl.LOCK_EX)
            playwright = sync_playwright().start()
            browser = playwright.chromium.launch()
            context = browser.new_context(viewport={'width': 1280, 'height': 720},
                                          record_video_dir=str(out / 'video'), record_video_size={'width': 1280, 'height': 720})
            page = context.new_page()
            page.route('**/*', lambda route: route.abort())
            page.set_content('<html><style>body{margin:0;padding:44px;background:#101a22;color:#e5edf4;font:22px/1.5 system-ui}h1{font-size:36px;margin:0}small{color:#a9bac9}h2{font-size:28px;color:#81e4b2}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:18px/1.5 monospace;background:#182936;padding:24px;border-radius:12px}footer{position:fixed;bottom:28px;font-size:18px;color:#a9bac9}</style><h1>Refit: the commit must pass before installation</h1><small>Executed commands · fictional status widget · disposable DEV and LIVE copies</small><h2></h2><pre></pre><footer>Prepared changes, not a model repair. No production services or owner data.</footer></html>')

        def show(title, command, result, expected):
            assert result.returncode == expected, (title, result.returncode, result.stderr)
            output = (result.stdout + result.stderr).replace(str(source), '$REFIT').replace(str(out), '$DEMO')
            events.append({'title': title, 'command': command, 'exit_code': result.returncode, 'output': output})
            if page:
                page.locator('h2').evaluate('(el,text)=>el.textContent=text', title)
                page.locator('pre').evaluate('(el,text)=>el.textContent=text', '$ ' + command + '\n\n' + output[-1500:] + '\nExit: ' + str(result.returncode))
                page.wait_for_timeout(8000)

        (dev / 'page.js').write_text("function label(reading) { return String(reading || 0); }\nmodule.exports = {label};\n")
        git('commit', '-qam', 'Prepared broken upgrade: missing data becomes zero')
        failed = run(gate)
        assert not json.loads(receipt.read_text())['installable']
        show('1 / 5 — The proposed change fails its contract', 'gate.sh gate.tsv gate DEV', failed, 1)
        denied = run(install)
        assert denied.returncode != 0 and git('rev-parse', 'HEAD', cwd=live) == base
        show('2 / 5 — Installation is refused; LIVE stays at baseline', 'install.sh --dev DEV --live LIVE --gate-result gate/gate-result.json', denied, denied.returncode)
        (dev / 'page.js').write_text('// Missing readings stay explicit; measured zero is valid.\n' + good)
        git('commit', '-qam', 'Prepared correction: preserve missing and zero readings')
        target = git('rev-parse', 'HEAD')
        passed = run(gate)
        show('3 / 5 — The corrected commit passes', 'gate.sh gate.tsv gate DEV', passed, 0)
        installed = run(install)
        assert git('rev-parse', 'HEAD', cwd=live) == target
        show('4 / 5 — Only the tested commit reaches LIVE', 'install.sh --dev DEV --live LIVE --gate-result gate/gate-result.json', installed, 0)
        verified = run(['node', 'test.js'], live)
        show('5 / 5 — Verify the installed copy', 'cd LIVE && node test.js', verified, 0)
        (out / 'evidence.json').write_text(json.dumps({'fictional': True, 'model_calls': 0, 'base': base,
            'tested_commit': target, 'installed_commit': git('rev-parse', 'HEAD', cwd=live),
            'events': events, 'recorded': args.record}, indent=2) + '\n')
    finally:
        if context:
            video = page.video
            context.close()
            video.save_as(str(out / 'refit-gate-demo.webm'))
        if browser:
            browser.close()
        if playwright:
            playwright.stop()
        if lock:
            lock.close()
    print('Failed change refused; corrected exact commit installed and verified. Evidence:', out / 'evidence.json')


if __name__ == '__main__':
    main()
