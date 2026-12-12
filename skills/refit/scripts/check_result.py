#!/usr/bin/env python3
"""Check an agent's (or a person's) result JSON against one of the schemas in schemas/. Standard library only.

Usage:
  check_result.py RESULT.json --schema SCHEMA.json     print every problem with its JSON path; exit 0 when valid, 1 when not
  check_result.py --skeleton SCHEMA.json [--out FILE]  print (or write) a fill-in form made from the schema
  check_result.py --self-test                          run built-in good and bad cases for every schema in schemas/

It understands the keywords the schemas use: type (also a list of types), properties, required, items, enum,
additionalProperties and minItems. Other keywords are ignored. A string that still starts with "<fill in" is refused,
so a form that was never filled in cannot pass, whoever made it: a model, a script or a person.

The same functions (validate, skeleton, example) are imported by run_role.py.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMAS = os.path.join(HERE, "..", "schemas")
PLACEHOLDER = "<fill in"


def type_name(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, int):
        return "integer"
    if isinstance(v, float):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "array"
    if isinstance(v, dict):
        return "object"
    return type(v).__name__


def type_ok(v, t):
    got = type_name(v)
    return got == t or (t == "number" and got == "integer")


def validate(value, schema, path="$"):
    """Return a list of problems (strings starting with the JSON path). An empty list means valid."""
    problems = []
    types = schema.get("type")
    if types is not None:
        types = [types] if isinstance(types, str) else list(types)
        if not any(type_ok(value, t) for t in types):
            hint = " (still empty: fill it in)" if value is None else ""
            problems.append(f"{path}: expected {' or '.join(types)}, got {type_name(value)}{hint}")
            return problems
    if isinstance(value, str) and value.lstrip().startswith(PLACEHOLDER):
        problems.append(f"{path}: still a placeholder ({value.strip()[:70]!r}); replace it with your answer")
    elif "enum" in schema and value not in schema["enum"]:
        shown = repr(value) if not isinstance(value, str) or len(value) <= 60 else repr(value[:57] + "...")
        problems.append(f"{path}: {shown} is not one of {schema['enum']}")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                problems.append(f"{path}: missing required key {key!r}")
        for key, sub in props.items():
            if key in value:
                problems += validate(value[key], sub, f"{path}.{key}")
        addl = schema.get("additionalProperties")
        if addl is False:
            for key in value:
                if key not in props:
                    problems.append(f"{path}: unexpected key {key!r}")
        elif isinstance(addl, dict):
            for key in value:
                if key not in props:
                    problems += validate(value[key], addl, f"{path}.{key}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            problems.append(f"{path}: has {len(value)} items, needs at least {schema['minItems']}")
        sub = schema.get("items")
        if isinstance(sub, dict):
            for i, item in enumerate(value):
                problems += validate(item, sub, f"{path}[{i}]")
    return problems


def _first_type(schema):
    t = schema.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), t[0] if t else None)
    return t


def skeleton(schema, key="value"):
    """A fill-in form: strings read "<fill in: ...>", arrays hold one example item, enums are listed.
    Booleans and numbers are null, which fails validation until a person replaces them."""
    if "enum" in schema:
        return f"{PLACEHOLDER}: one of {' | '.join(str(x) for x in schema['enum'])}>"
    t = _first_type(schema)
    if t == "object" or (t is None and "properties" in schema):
        return {k: skeleton(v, k) for k, v in schema.get("properties", {}).items()}
    if t == "array":
        sub = schema.get("items")
        return [skeleton(sub, key)] if isinstance(sub, dict) else []
    if t == "string" or t is None:
        what = schema.get("description") or key.replace("_", " ")
        return f"{PLACEHOLDER}: {what}>"
    return None


def example(schema, key="value"):
    """A valid instance made from the schema, used by the self-test."""
    if "enum" in schema:
        return schema["enum"][0]
    t = _first_type(schema)
    if t == "object" or (t is None and "properties" in schema):
        return {k: example(v, k) for k, v in schema.get("properties", {}).items()}
    if t == "array":
        sub = schema.get("items")
        n = max(1, schema.get("minItems", 0))
        return [example(sub, key) for _ in range(n)] if isinstance(sub, dict) else []
    if t == "boolean":
        return True
    if t in ("integer", "number"):
        return 1
    if t == "null":
        return None
    return f"example {key}"


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _walk(schema, path=""):
    """Yield (path tuple, subschema) for every property and array item, for building bad cases."""
    yield path, schema
    for k, sub in schema.get("properties", {}).items():
        yield from _walk(sub, f"{path}.{k}")
    if isinstance(schema.get("items"), dict):
        yield from _walk(schema["items"], f"{path}[0]")


def _get(doc, path):
    cur = doc
    for part in path.replace("[0]", ".[0]").split("."):
        if not part:
            continue
        cur = cur[0] if part == "[0]" else cur[part]
    return cur


def _set(doc, path, new):
    parts = [p for p in path.replace("[0]", ".[0]").split(".") if p]
    cur = doc
    for p in parts[:-1]:
        cur = cur[0] if p == "[0]" else cur[p]
    last = parts[-1]
    if last == "[0]":
        cur[0] = new
    else:
        cur[last] = new


def _del(doc, path, key):
    del _get(doc, path)[key]


def self_test():
    """Built-in cases. Returns (passed, failed) counts and prints one line per failure."""
    done = {"ok": 0, "bad": 0}

    def expect(name, cond):
        if cond:
            done["ok"] += 1
        else:
            done["bad"] += 1
            print(f"  FAIL {name}")

    # The keywords, on small hand-made schemas.
    s = {"type": "object", "required": ["a"], "additionalProperties": False,
         "properties": {"a": {"type": ["string", "null"]}, "n": {"type": "integer"},
                        "l": {"type": "array", "minItems": 1, "items": {"type": "string", "enum": ["x", "y"]}}}}
    expect("keywords: valid", validate({"a": None, "n": 3, "l": ["x"]}, s) == [])
    expect("keywords: type list accepts null", validate({"a": None}, s) == [])
    expect("keywords: missing required", any("$: missing required key 'a'" in p for p in validate({}, s)))
    expect("keywords: wrong type", any(p.startswith("$.n: expected integer, got string") for p in validate({"a": "", "n": "3"}, s)))
    expect("keywords: bool is not integer", any(p.startswith("$.n:") for p in validate({"a": "", "n": True}, s)))
    expect("keywords: enum in array", any(p.startswith("$.l[1]:") and "not one of" in p for p in validate({"a": "", "l": ["x", "z"]}, s)))
    expect("keywords: minItems", any(p.startswith("$.l: has 0 items") for p in validate({"a": "", "l": []}, s)))
    expect("keywords: additionalProperties false", any("unexpected key 'q'" in p for p in validate({"a": "", "q": 1}, s)))
    expect("keywords: placeholder refused", any("still a placeholder" in p for p in validate({"a": "<fill in: the answer>"}, s)))
    expect("keywords: null where a string is needed", any("still empty" in p for p in validate({"a": "", "n": None}, s)))

    # Every shipped schema: a good example passes, the skeleton fails, and each kind of damage is found at the right path.
    names = sorted(n for n in os.listdir(SCHEMAS) if n.endswith(".json"))
    expect("schemas folder has schemas", bool(names))
    for name in names:
        schema = load_json(os.path.join(SCHEMAS, name))
        good = example(schema)
        expect(f"{name}: good example passes", validate(good, schema) == [])
        form = skeleton(schema)
        expect(f"{name}: unfilled form fails", validate(form, schema) != [])
        expect(f"{name}: skeleton survives a JSON round trip", json.loads(json.dumps(form)) == form)
        for path, sub in _walk(schema):
            where = "$" + path
            if sub.get("type") == "object":
                for req in sub.get("required", []):
                    bad = json.loads(json.dumps(good))
                    _del(bad, path, req)
                    probs = validate(bad, schema)
                    expect(f"{name}: missing {where}.{req} is reported at {where}",
                           any(p.startswith(where + ": missing required key") and repr(req) in p for p in probs))
            if path:
                t = _first_type(sub)
                if t in ("string", "array", "object", "boolean", "integer", "number"):
                    wrong = 12345 if t in ("string", "array", "object", "boolean") else "text"
                    bad = json.loads(json.dumps(good))
                    _set(bad, path, wrong)
                    probs = validate(bad, schema)
                    expect(f"{name}: wrong type at {where} is reported there", any(p.startswith(where + ": expected") for p in probs))
            if "enum" in sub and path:
                bad = json.loads(json.dumps(good))
                _set(bad, path, "not-in-the-list")
                probs = validate(bad, schema)
                expect(f"{name}: bad enum at {where} is reported there", any(p.startswith(where + ":") and "not one of" in p for p in probs))
            if sub.get("type") == "string" and "enum" not in sub and path:
                bad = json.loads(json.dumps(good))
                _set(bad, path, "<fill in: left as it was>")
                probs = validate(bad, schema)
                expect(f"{name}: placeholder at {where} is reported there", any(p.startswith(where + ":") and "placeholder" in p for p in probs))
        expect(f"{name}: not an object fails", validate([], schema) != [] if schema.get("type") == "object" else True)
    print(f"check_result self-test: {done['ok']} passed, {done['bad']} failed")
    return done["ok"], done["bad"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("result", nargs="?", help="the result JSON to check")
    ap.add_argument("--schema", help="the schema to check it against (schemas/*.json)")
    ap.add_argument("--skeleton", metavar="SCHEMA", help="print a fill-in form made from this schema")
    ap.add_argument("--out", help="with --skeleton: write the form here instead of printing it")
    ap.add_argument("--self-test", action="store_true", help="run the built-in good and bad cases for every schema in schemas/")
    a = ap.parse_args()

    if a.self_test:
        ok, bad = self_test()
        return 0 if bad == 0 else 1
    if a.skeleton:
        text = json.dumps(skeleton(load_json(a.skeleton)), indent=2, ensure_ascii=False) + "\n"
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"wrote {a.out}")
        else:
            sys.stdout.write(text)
        return 0
    if not a.result or not a.schema:
        ap.error("give RESULT.json and --schema SCHEMA.json (or use --self-test or --skeleton)")
    try:
        schema = load_json(a.schema)
    except (OSError, ValueError) as e:
        print(f"check_result: cannot read the schema {a.schema}: {e}")
        return 2
    try:
        value = load_json(a.result)
    except OSError as e:
        print(f"INVALID {a.result}: cannot read it: {e}")
        return 1
    except ValueError as e:
        print(f"INVALID {a.result}: not valid JSON: {e}")
        return 1
    problems = validate(value, schema)
    if problems:
        print(f"INVALID {a.result}: {len(problems)} problem(s)")
        for p in problems:
            print("  " + p)
        return 1
    print(f"valid {a.result}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
