#!/usr/bin/env python3
"""Render one agent brief (implement | review | fix | confirm) for one upgrade from refit/specs.json and the templates.

Usage:
  render_brief.py --spec refit/specs.json --upgrade U03 --role implement --out work/u03/impl-brief.md
  render_brief.py --spec ... --upgrade U03 --role review  --impl work/u03/impl-result.json --out work/u03/review-brief.md
  render_brief.py --spec ... --upgrade U03 --role fix     --impl work/u03/impl-result.json --findings work/u03/findings.json --out ...
  render_brief.py --spec ... --upgrade U03 --role confirm --impl work/u03/fix-result.json  --findings work/u03/findings.json --out ...
Add --by "a local model" (or "a person") to a review or confirm brief when the work it checks was not done by Claude:
the brief then opens with one paragraph telling the reviewer to treat every claim in the report as unverified.

The brief tells the agent to write its result JSON next to the brief (<out stem>-result.json, or --result) and copies the
matching schema next to it (<out stem>.schema.json). Placeholders are {{name}}; an unknown placeholder is an error, so a
template typo cannot reach an agent. Standard library only.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "..", "templates")
SCH = os.path.join(HERE, "..", "schemas")
ROLES = {
    "implement": ("brief-implement.md", "impl-result.json"),
    "review": ("brief-review.md", "review-result.json"),
    "fix": ("brief-fix.md", "fix-result.json"),
    "confirm": ("brief-confirm.md", "review-result.json"),
}


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def fill(text, values, where):
    def sub(m):
        k = m.group(1)
        if k not in values:
            sys.exit(f"render_brief: unknown placeholder {{{{{k}}}}} in {where}")
        return str(values[k])
    return re.sub(r"\{\{(\w+)\}\}", sub, text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--upgrade", required=True)
    ap.add_argument("--role", required=True, choices=sorted(ROLES))
    ap.add_argument("--out", required=True)
    ap.add_argument("--impl", help="the implementer's (or, for confirm, the fixer's) result JSON")
    ap.add_argument("--findings", help="findings JSON with the lead's rulings merged in (fix, confirm)")
    ap.add_argument("--result", help="where the agent writes its result JSON (default: <out stem>-result.json)")
    ap.add_argument("--by", help="who or what did the work being checked, for example \"a local model\" or \"a person\"; "
                                 "review and confirm briefs then open with a paragraph saying so")
    a = ap.parse_args()
    if a.by is not None and not a.by.strip():
        ap.error("--by is empty. Name who did the work (for example \"a local model\"), or leave --by out")

    spec = json.loads(read(a.spec))
    proj, ups = spec.get("project", {}), spec.get("upgrades", {})
    if a.upgrade not in ups:
        sys.exit(f"render_brief: no upgrade {a.upgrade} in {a.spec} (have: {', '.join(sorted(ups)) or 'none'})")
    up = ups[a.upgrade]
    if a.role in ("review", "fix", "confirm") and not a.impl:
        sys.exit(f"render_brief: --role {a.role} needs --impl")
    if a.role in ("fix", "confirm") and not a.findings:
        sys.exit(f"render_brief: --role {a.role} needs --findings")

    stem = os.path.splitext(os.path.abspath(a.out))[0]
    tpl_name, schema_name = ROLES[a.role]
    schema_path = stem + ".schema.json"
    result_path = os.path.abspath(a.result) if a.result else stem + "-result.json"

    values = {
        "project_intro": proj.get("intro", ""),
        "dev": proj.get("dev", ""), "live": proj.get("live", ""), "decisions": proj.get("decisions", ""),
        "report": proj.get("report", ""), "findings_file": proj.get("findings_file", ""),
        "scratch": proj.get("scratch", ""), "architecture": proj.get("architecture", ""),
        "gate_text": proj.get("gate_text", ""), "keep_working": proj.get("keep_working", "everything that worked before"),
    }
    gfile = proj.get("guardrails_file")
    if not gfile:
        sys.exit("render_brief: specs.json names no guardrails_file. Copy templates/guardrails.md to refit/guardrails.md, "
                 "fill in what must never be touched, and name that file in specs.json")
    gtext = read(gfile)
    left = re.search(r"<(?:list the owner's|token files|e\.g\. )[^>]*>", gtext)
    if left:
        sys.exit(f"render_brief: {gfile} still holds template text to fill in: {' '.join(left.group(0).split())[:80]}")
    values["guardrails"] = fill(gtext, values, gfile)
    after = proj.get("common_after") or []
    values["common_after"] = ("\n" + "\n\n".join(after) + "\n") if after else ""
    common = fill(read(os.path.join(TPL, "brief-common.md")), values, "brief-common.md")

    accept = up.get("accept") or []
    focus = up.get("focus", "")
    values.update({
        "common": common, "id": a.upgrade, "title": up.get("title", a.upgrade), "read": up.get("read", ""),
        "scope": up.get("scope", ""), "out": up.get("out", "nothing named"),
        "accept_list": "\n".join(f"   {i + 1}. {x}" for i, x in enumerate(accept)) or "   (none given)",
        "focus": ("\nWHAT MATTERS MOST HERE\n" + focus + "\n") if focus else "",
        "impl_json": json.dumps(json.loads(read(a.impl)), ensure_ascii=False) if a.impl else "",
        "findings_json": json.dumps(json.loads(read(a.findings)), ensure_ascii=False, indent=1) if a.findings else "",
        "result_path": result_path, "schema_path": schema_path,
    })
    text = fill(read(os.path.join(TPL, tpl_name)), values, tpl_name)
    if a.by is not None:
        if a.role in ("review", "confirm"):
            by = " ".join(a.by.split())
            text = (f"The work you check was done by {by}. Treat every claim in its report as unverified; "
                    f"check it yourself.\n\n") + text
        elif a.role not in ("review", "confirm"):
            print(f"render_brief: --by is only used in review and confirm briefs; ignored for {a.role}", file=sys.stderr)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(text)
    with open(schema_path, "w", encoding="utf-8") as f:
        f.write(read(os.path.join(SCH, schema_name)))
    print(f"wrote {a.out} ({len(text)} chars), schema {schema_path}, the agent writes {result_path}")


if __name__ == "__main__":
    main()
