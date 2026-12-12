#!/usr/bin/env python3
"""Screenshot a page at several sizes and lint each rendering with refit_lint.js (headless).

Usage:
  refit_shots.py URL [--sizes WIDTHxHEIGHT,...] [--out DIR] [--name NAME]
                 [--driver auto|playwright|selenium] [--offline] [--allow-host HOST ...] [--wait MS]
                 [--eval JS] [--scheme light|dark] [--config lint.json] [--strict] [--full-page] [--lock FILE]

  URL          file:///abs/path/index.html or http://localhost:PORT/...
  --driver     playwright (Chromium) or selenium (Firefox + geckodriver); auto tries Playwright, then Selenium
  --offline    restrict page requests (not a sandbox): Playwright permits file/data URLs, the page's own
               origin and --allow-host, and lists blocked URLs. Selenium sends requests through a dead proxy,
               localhost included.
  --eval JS    run this in the page before the lint (open a dialog, switch a tab); it may return a promise
  --config     JSON merged into the lint's cfg (minPx, fontScale, minContrast, minTarget, allow, hard, ...). A "hard"
               list replaces the default one; js_errors is hard unless such a list leaves it out (the ratchet of
               references/gate.md: each upgrade adds the classes it fixed)
  --lock       one browser at a time across processes (default: ~/.cache/refit/browser.lock)

Writes DIR/NAME-WxH.png and DIR/NAME-WxH.json per size, DIR/NAME-summary.json and an offline DIR/NAME-report.html.
The HTML embeds screenshots and page evidence; review private content before sharing. JS errors on the page count as the
hard failure js_errors. Exit 0 when no size has a hard failure, 1 when one has, 2 when the harness itself failed.
Setup, one of:  pip install playwright && python3 -m playwright install chromium
                pip install selenium   (plus Firefox and geckodriver on PATH)
Every browser runs in a throwaway profile; your own browser profile is never touched.
"""
import argparse
import fcntl
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import time
from urllib.parse import urlparse
from refit_report import write_report

HERE = os.path.dirname(os.path.abspath(__file__))


JS_ERRORS_HARD = True                                                # False only when --config gives a "hard" list without "js_errors"


def finish(rep, errors, blocked):
    if errors:
        rep["problems"]["js_errors"] = {"count": len(errors), "examples": errors[:6]}
        if JS_ERRORS_HARD:
            rep["hard"].append("js_errors")
    rep["blocked_requests"] = blocked
    return rep


def _on_pageerror(errors):
    def h(e):
        errors.append(str(e)[:300])
    return h


def _on_console(errors):
    def h(m):
        if m.type == "error":
            errors.append("console.error: " + m.text[:300])
    return h


def _router(allowed, blocked):
    def h(route):
        if allowed(route.request.url):
            route.continue_()
        else:
            blocked.append(route.request.url[:120])
            route.abort()
    return h


def verify_viewport(actual, width, height):
    if list(actual) != [width, height]:
        raise RuntimeError(f"requested viewport {width}x{height}, got {actual[0]}x{actual[1]}; "
                           "this size was not tested. Try --driver playwright for narrow viewports.")


def run_playwright(a, sizes, cfg, lint_src, save):
    from playwright.sync_api import sync_playwright
    origin = urlparse(a.url)

    def allowed(req_url):
        u = urlparse(req_url)
        if u.scheme in ("file", "data", "blob", "about"):
            return True
        if origin.scheme in ("http", "https") and (u.scheme, u.netloc) == (origin.scheme, origin.netloc):
            return True
        return u.hostname in set(a.allow_host)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for (w, h) in sizes:
                ctx = browser.new_context(viewport={"width": w, "height": h}, color_scheme=a.scheme, reduced_motion="reduce")
                page = ctx.new_page()
                errors, blocked = [], []
                # (Playwright passes as many arguments as a handler takes: bind the lists by closure, never as default
                # parameters, or the route handler gets the Request object in their place)
                page.on("pageerror", _on_pageerror(errors))
                page.on("console", _on_console(errors))
                if a.offline:
                    page.route("**/*", _router(allowed, blocked))
                page.goto(a.url, wait_until="load")
                page.wait_for_timeout(a.wait)
                if a.js:
                    page.evaluate(f"async () => {{ {a.js} }}")
                    page.wait_for_timeout(a.wait)
                page.add_script_tag(content=lint_src)
                rep = page.evaluate("cfg => window.__refitLint(cfg)", cfg)
                verify_viewport(rep["size"], w, h)
                png = save(w, h, None)
                page.screenshot(path=png, full_page=a.full_page)
                # Chromium reports a blocked request as a console error too; those are listed under blocked_requests instead
                errors = [e for e in errors if not (blocked and "net::ERR_FAILED" in e)]
                # a file that failed to load is not a script error (Firefox does not report it at all): a warning of its own
                failed = [e for e in errors if "Failed to load resource" in e]
                errors = [e for e in errors if e not in failed]
                if failed:
                    rep["problems"]["resource_failed"] = {"count": len(failed), "examples": failed[:6]}
                save(w, h, finish(rep, errors, blocked[:20]))
                ctx.close()
        finally:
            browser.close()


def run_selenium(a, sizes, cfg, lint_src, save):
    from selenium import webdriver
    from selenium.webdriver.firefox.options import Options
    from selenium.webdriver.firefox.service import Service
    if a.allow_host:
        print("refit_shots: --allow-host is not supported with the selenium driver (everything is blocked)", file=sys.stderr)
    os.environ.setdefault("SE_OFFLINE", "true")                       # Selenium Manager never downloads a driver or browser
    gecko = os.environ.get("REFIT_GECKODRIVER") or shutil.which("geckodriver")
    fox = os.environ.get("REFIT_FIREFOX") or shutil.which("firefox-esr") or shutil.which("firefox")
    if not gecko or not fox:
        raise RuntimeError("geckodriver or firefox not found on PATH (or set REFIT_GECKODRIVER / REFIT_FIREFOX)")
    logdir = tempfile.mkdtemp(prefix="refit-gecko-")
    log = os.path.join(logdir, "gecko.log")
    o = Options()
    o.binary_location = fox
    o.add_argument("-headless")
    o.set_preference("devtools.console.stdout.content", True)        # page JS errors reach the gecko log
    o.set_preference("datareporting.policy.dataSubmissionEnabled", False)
    o.set_preference("toolkit.telemetry.enabled", False)
    o.set_preference("app.update.enabled", False)
    o.set_preference("layout.css.devPixelsPerPx", "1.0")
    o.set_preference("ui.prefersReducedMotion", 1)
    if a.scheme:
        o.set_preference("layout.css.prefers-color-scheme.content-override", 0 if a.scheme == "dark" else 1)
    if a.offline:                                                        # every request to a port nothing listens on
        for k in ("http", "ssl"):
            o.set_preference(f"network.proxy.{k}", "127.0.0.1"); o.set_preference(f"network.proxy.{k}_port", 9)
        o.set_preference("network.proxy.type", 1)
        o.set_preference("network.proxy.share_proxy_settings", True)
        o.set_preference("network.proxy.allow_hijacking_localhost", True)
        o.set_preference("network.dns.disablePrefetch", True)
        o.set_preference("network.prefetch-next", False)
    drv = webdriver.Firefox(options=o, service=Service(executable_path=gecko, log_output=log))
    try:
        for (w, h) in sizes:
            drv.set_window_size(w, h)
            iw, ih = drv.execute_script("return [innerWidth, innerHeight]")
            drv.set_window_size(w + (w - iw), h + (h - ih))            # make the viewport, not the window, w x h
            start = os.path.getsize(log) if os.path.exists(log) else 0
            drv.get(a.url)
            time.sleep(a.wait / 1000)
            if a.js:
                drv.execute_async_script("const done = arguments[arguments.length - 1]; (async () => { " + a.js + " })().then(() => done(), e => done(String(e)))")
                time.sleep(a.wait / 1000)
            rep = drv.execute_script(lint_src + "\nreturn window.__refitLint(arguments[0]);", cfg)
            verify_viewport(rep["size"], w, h)
            png = save(w, h, None)
            if a.full_page:
                drv.get_full_page_screenshot_as_file(png)
            else:
                drv.save_screenshot(png)
            with open(log, encoding="utf-8", errors="replace") as f:
                f.seek(start)
                text = f.read()
            errors = [ln.strip()[:300] for ln in text.splitlines() if re.search(r"JavaScript error|uncaught exception|console\.error", ln)]
            rep = finish(rep, errors, ["(not listed by the selenium driver)"] if a.offline else [])
            save(w, h, rep)
    finally:
        drv.quit()
        shutil.rmtree(logdir, ignore_errors=True)


def main(default_sizes="1920x960,1366x768,960x960", prog=None):
    ap = argparse.ArgumentParser(prog=prog, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--sizes", default=default_sizes, help=f"viewport sizes (default: {default_sizes})")
    ap.add_argument("--strict", action="store_true", help="fail on every reported problem, including warnings")
    ap.add_argument("--out", default="refit-shots")
    ap.add_argument("--name", default="page")
    ap.add_argument("--driver", default="auto", choices=["auto", "playwright", "selenium"])
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--allow-host", action="append", default=[])
    ap.add_argument("--wait", type=int, default=800, help="ms to wait after load before the lint")
    ap.add_argument("--eval", dest="js", default=None)
    ap.add_argument("--scheme", choices=["light", "dark"], default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--full-page", action="store_true")
    ap.add_argument("--lock", default=os.path.expanduser("~/.cache/refit/browser.lock"))
    a = ap.parse_args()

    sizes = []
    for s in a.sizes.split(","):
        if not re.fullmatch(r"[1-9][0-9]*x[1-9][0-9]*", s.lower()):
            ap.error("--sizes must contain positive WIDTHxHEIGHT pairs")
        w, h = s.lower().split("x")
        sizes.append((int(w), int(h)))
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", a.name):
        ap.error("--name must be a simple filename stem (letters, digits, hyphens, underscores)")
    cfg = {}
    global JS_ERRORS_HARD
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(os.path.dirname(a.lock) or ".", exist_ok=True)
    summary = []

    def save(w, h, rep):
        tag = f"{a.name}-{w}x{h}"
        png = os.path.join(a.out, tag + ".png")
        if rep is None:
            return png
        verify_viewport(rep["size"], w, h)
        if a.strict:
            rep["hard"] = sorted(k for k, v in rep["problems"].items() if v["count"])
        with open(os.path.join(a.out, tag + ".json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, indent=1, ensure_ascii=False)
        warn = {k: v["count"] for k, v in rep["problems"].items() if k not in rep["hard"]}
        summary.append({"size": f"{w}x{h}", "hard": rep["hard"], "warnings": warn, "png": png})
        print(f"{w}x{h}: " + ("HARD " + ", ".join(f"{k} {rep['problems'][k]['count']}" for k in rep["hard"]) if rep["hard"] else "no hard failure")
              + ("; warnings " + ", ".join(f"{k} {n}" for k, n in warn.items()) if warn else ""))
        return png

    drivers = ["playwright", "selenium"] if a.driver == "auto" else [a.driver]
    lock = open(a.lock, "w")
    fcntl.flock(lock, fcntl.LOCK_EX)                                     # one browser at a time
    try:
        # Clear this run's outputs so a failed retry cannot expose old passing evidence.
        paths = [os.path.join(a.out, a.name + suffix) for suffix in
                 ("-summary.json", "-report.html", "-report.html.tmp")]
        for w, h in sizes:
            paths.extend(os.path.join(a.out, f"{a.name}-{w}x{h}.{ext}") for ext in ("json", "png"))
        for path in paths:
            if os.path.exists(path):
                os.unlink(path)
        try:
            if a.config:
                with open(a.config, encoding="utf-8") as f:
                    cfg = json.load(f)
                if not isinstance(cfg, dict):
                    raise ValueError("lint config must be a JSON object")
            JS_ERRORS_HARD = "hard" not in cfg or "js_errors" in cfg["hard"]
            with open(os.path.join(HERE, "refit_lint.js"), encoding="utf-8") as f:
                lint_src = f.read()
        except (OSError, ValueError, TypeError) as e:
            print(f"refit_shots: setup error: {str(e)[:300]}", file=sys.stderr)
            return 2
        last = None
        for d in drivers:
            quiet = len(drivers) > 1 and d != drivers[-1]               # a broken first driver must not bury the run in its tracebacks
            if quiet:
                logging.getLogger("asyncio").setLevel(logging.CRITICAL)
                sys.stderr.flush()
                saved_fd, noise = os.dup(2), tempfile.TemporaryFile()
                os.dup2(noise.fileno(), 2)
            last = None
            try:
                (run_playwright if d == "playwright" else run_selenium)(a, sizes, cfg, lint_src, save)
            except Exception as e:                                       # the harness failed, not the page
                last = f"{d}: {e}".splitlines()[0][:300]
            finally:
                if quiet:
                    sys.stderr.flush()
                    os.dup2(saved_fd, 2)
                    os.close(saved_fd)
                    if last is None or summary:                          # it worked, or failed half-way: show what it printed
                        noise.seek(0)
                        sys.stderr.write(noise.read().decode("utf-8", "replace"))
                    noise.close()
            if last is None or summary:                                  # done, or failed half-way (never mix two browsers)
                break
            print(f"refit_shots: the {d} driver does not work here ({last})" + ("; trying the next one" if d != drivers[-1] else ""), file=sys.stderr)
        if last:
            print(f"refit_shots: harness error: {last}", file=sys.stderr)
            return 2
        try:
            report_path = write_report(a.out, a.name, summary, a.strict)
        except Exception as e:
            print(f"refit_shots: report error: {str(e)[:300]}", file=sys.stderr)
            return 2
        with open(os.path.join(a.out, a.name + "-summary.json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=1)
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()
    bad = [s["size"] for s in summary if s["hard"]]
    print(("hard failures at " + ", ".join(bad)) if bad else f"no hard failure at {len(summary)} sizes")
    print(f"report: {report_path}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
