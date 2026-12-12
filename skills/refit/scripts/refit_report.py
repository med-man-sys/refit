"""Render local screenshot/lint evidence as a standalone HTML document (no model calls)."""
import base64
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path


# Suggestions explain the check; they are not an automatically verified repair.
GUIDANCE = {
    'text_under_min_px': ('Small text', 'Increase the text size and check that it still fits at narrow widths.'),
    'text_low_contrast': ('Low text contrast', 'Adjust text or background colours, then measure contrast again.'),
    'text_contrast_unproven': ('Contrast needs visual review', 'A gradient, image or layered background prevents a reliable measurement. Inspect the actual background behind the text.'),
    'text_overlap': ('Text may overlap', 'Inspect the named elements. Adjust spacing or wrapping if their visible text collides.'),
    'text_clipped': ('Text may be clipped', 'Check whether truncation is intentional. Let essential labels wrap or expand their container.'),
    'text_outside_window': ('Text extends beyond the viewport', 'Check responsive sizing, positioning and wrapping at the affected width.'),
    'page_wider_than_window': ('Page overflows horizontally', 'Find fixed widths or minimum widths that exceed the viewport.'),
    'small_target': ('Small control target', 'Increase the interactive area and check nearby controls remain separate.'),
    'unnamed_control': ('Control has no detected name', 'Give the control a meaningful visible label or accessible name, then verify it with assistive technology.'),
    'img_without_alt': ('Image has no alt attribute', 'Add an appropriate text alternative, or empty alt text for a decorative image.'),
    'resource_failed': ('A resource failed to load', 'Check the reported resource and whether the page requires it. Offline restrictions can intentionally block requests.'),
    'js_errors': ('Page JavaScript error', 'Inspect the error, reproduce the affected interaction and fix its cause.'),
}


def text(value):
    return escape(str(value), quote=True)


def write_report(out, name, summary, strict=False):
    """Use only this completed run's reports; treat all page content as untrusted text."""
    out = Path(out)
    if not summary:
        raise ValueError('No completed viewports to report')
    groups, views = {}, []
    hard_views = sum(bool(row['hard']) for row in summary)
    for i, row in enumerate(summary):
        stem = out / (name + '-' + row['size'])
        report = json.loads(stem.with_suffix('.json').read_text(encoding='utf-8'))
        png = stem.with_suffix('.png').read_bytes()
        if not png.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError('Screenshot is not a PNG')
        image = base64.b64encode(png).decode('ascii')
        for kind, problem in report['problems'].items():
            if problem.get('count', 0) <= 0:
                continue
            groups.setdefault(kind, []).append((i, row['size'], kind in row['hard'], problem))
        blocked = len(report.get('blocked_requests', []))
        views.append(f'''<section id="view-{i}" class="view"><h2>{text(row['size'])}</h2>
<p>{'Configured hard failures found' if row['hard'] else 'No configured hard failures'} ·
{blocked} blocked request(s). The blocked-request list and inspected page URL are omitted from this HTML.</p>
<details open><summary>Screenshot — {text(row['size'])}</summary>
<img src="data:image/png;base64,{image}" alt="Captured page at {text(row['size'])}" loading="lazy"></details></section>''')
    cards = []
    # Hard checks first. Stable ordering makes repeated reports easy to compare.
    for kind, rows in sorted(groups.items(), key=lambda item: (not any(r[2] for r in item[1]), item[0])):
        title, suggestion = GUIDANCE.get(kind, (kind.replace('_', ' ').capitalize(), 'Inspect the evidence and reproduce the issue before changing the page.'))
        level = 'Gate failure' if any(r[2] for r in rows) else 'Review warning'
        evidence = []
        for index, size, hard, problem in rows:
            examples = problem.get('examples', [])
            formatted = json.dumps(examples, ensure_ascii=False, indent=2)
            evidence.append(f'''<details><summary><a href="#view-{index}">{text(size)}</a> ·
{text(problem['count'])} detection(s) · {'hard' if hard else 'warning'}</summary>
<pre>{text(formatted)}</pre></details>''')
        cards.append(f'''<article class="finding"><span class="tag {'hard' if level == 'Gate failure' else ''}">{level}</span>
<h3>{text(title)}</h3><p><code>{text(kind)}</code></p>
<p><strong>Suggested next step:</strong> {text(suggestion)}</p>{''.join(evidence)}</article>''')
    status = f'Hard failures at {hard_views} of {len(summary)} viewports' if hard_views else 'No configured hard failures'
    mode = 'Strict: every reported problem is a hard failure.' if strict else 'Configured checks: warnings do not necessarily fail the command.'
    nav = ' '.join(f'<a href="#view-{i}">{text(r["size"])}</a>' for i, r in enumerate(summary))
    findings = ''.join(cards) or '<p>No problems were reported by these checks. Continue with the manual review below.</p>'
    html = f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Refit Check report — {text(name)}</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#101914;color:#e4efe8;font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1120px;margin:auto;padding:32px 24px}}h1{{font-size:34px;line-height:1.2}}h2{{margin-top:32px}}h3{{margin:12px 0 6px}}
a{{color:#a2edbc}}nav{{display:flex;gap:12px;flex-wrap:wrap}}nav a,summary{{padding:10px 0;min-height:44px}}
.notice,.finding,.view{{background:#1b2920;border:1px solid #526959;border-radius:8px;padding:20px;margin:16px 0}}
.notice{{border-left:4px solid #e8c46a}}.tag{{display:inline-block;padding:4px 10px;background:#334439;border-radius:5px}}
.hard{{background:#57302f;color:#ffe2dc}}code,pre{{font:14px/1.5 ui-monospace,monospace}}
pre{{background:#101914;padding:14px;border-radius:5px;white-space:pre-wrap;overflow-wrap:anywhere}}
img{{display:block;max-width:100%;height:auto;border:1px solid #526959;margin-top:12px}}summary{{cursor:pointer}}
.meta{{color:#b5caba}}a:focus-visible,summary:focus-visible{{outline:3px solid #e8c46a;outline-offset:3px}}
@media(max-width:600px){{main{{padding:20px 14px}}h1{{font-size:28px}}.notice,.finding,.view{{padding:14px}}}}
</style><main><header><p class="meta">REFIT CHECK · LOCAL REPORT</p><h1>{text(status)}</h1>
<p>{len(groups)} reported problem class(es) across {len(summary)} viewport(s). Counts can include the same element at several widths.</p>
<p class="meta">Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · {text(mode)}</p></header>
<aside class="notice"><strong>Review before sharing.</strong> Screenshots and evidence can contain private page text,
identifiers and URLs. This report stays local, embeds its images and makes no network requests. It does not redact page content.</aside>
<nav aria-label="Report sections"><a href="#findings">Findings</a><a href="#manual">Manual review</a>{nav}</nav>
<section id="findings"><h2>Automated findings</h2><p>The level describes the configured check, not business impact.
Severity and the suggested remedy require review. Contrast marked “unproven” was not measured reliably.</p>{findings}</section>
<section id="manual"><h2>Human judgments — not assessed by this report</h2><ul>
<li>Does missing, failed or stale data look distinct from a healthy reading?</li>
<li>Do keyboard navigation, forms, dialogs and error states work?</li>
<li>Are clipped labels intentional, and is the visual hierarchy useful?</li>
<li>Does the proposed fix preserve behavior? Run the application's tests.</li></ul>
<p>These are review prompts, not passed checks. A clean lint result is not an accessibility certification or proof that the page is correct.</p></section>
<h2>Screenshots</h2>{''.join(views)}</main></html>'''
    target = out / (name + '-report.html')
    temporary = out / (name + '-report.html.tmp')
    try:
        temporary.write_text(html, encoding='utf-8')
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target
