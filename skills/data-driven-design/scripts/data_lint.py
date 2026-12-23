#!/usr/bin/env python3
"""Lint game data tables against a schema: types, required fields, ranges, ids, references.

    data_lint.py schema.json --data DATA_DIR [--json]

The schema (see assets/schema.json) has `tables`: name -> {`file` (JSON list of rows under
DATA_DIR), `key` (id field), `fields`: name -> {`type`, `required`, `min`, `max`, `enum`,
`table` (for refs), `items` (element type for lists)}}. Types: string, number, integer, bool,
list, ref (an id in another table) and list with items "ref" (`table` names the target).

The lint fails on: a missing data file or a file that is not a list of objects; a missing
required field; a wrong type; a number outside min and max; a value outside enum; a missing or
duplicate id; a reference to an id that does not exist in its table.
Warning: fields present in data but not in the schema (typos such as "damgae").
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TYPES = ("string", "number", "integer", "bool", "list", "ref")


class InputError(Exception):
    pass


def read_json(path: Path, what: str):
    if not path.is_file():
        raise InputError(f"{what} not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc


def load_schema(path: Path) -> dict:
    schema = read_json(path, "schema")
    tables = schema.get("tables") if isinstance(schema, dict) else None
    if not isinstance(tables, dict) or not tables:
        raise InputError("the schema needs a tables object")
    for name, table in tables.items():
        if not isinstance(table, dict) or not table.get("file") or not table.get("key") \
                or not isinstance(table.get("fields"), dict):
            raise InputError(f"table {name} needs file, key and fields")
        for field, rule in table["fields"].items():
            if not isinstance(rule, dict) or rule.get("type") not in TYPES:
                raise InputError(f"{name}.{field}: type must be one of {', '.join(TYPES)}")
            target = rule.get("table")
            refs = rule["type"] == "ref" or rule.get("items") == "ref"
            if refs and target not in tables:
                raise InputError(f"{name}.{field}: ref needs a table from the schema")
    return tables


def type_ok(value, kind: str) -> bool:
    if kind in ("string", "ref"):
        return isinstance(value, str)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "bool":
        return isinstance(value, bool)
    return isinstance(value, list)


def lint(tables: dict, data_dir: Path) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    rows: dict[str, list[dict]] = {}
    ids: dict[str, set] = {}
    for name, table in tables.items():
        path = data_dir / table["file"]
        if not path.is_file():
            problems.append(f"{name}: data file {table['file']} not found")
            rows[name], ids[name] = [], set()
            continue
        try:
            content = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{name}: {table['file']} is not valid JSON ({exc.msg})")
            rows[name], ids[name] = [], set()
            continue
        if not isinstance(content, list) or not all(isinstance(r, dict) for r in content):
            problems.append(f"{name}: {table['file']} must be a list of objects")
            content = []
        rows[name] = content
        seen: set = set()
        for i, row in enumerate(content):
            key = row.get(table["key"])
            if not isinstance(key, str) or not key:
                problems.append(f"{name}[{i}]: missing id {table['key']!r}")
            elif key in seen:
                problems.append(f"{name}: duplicate id {key!r}")
            else:
                seen.add(key)
        ids[name] = seen
    for name, table in tables.items():
        for i, row in enumerate(rows[name]):
            label = f"{name}.{row.get(table['key'], f'[{i}]')}"
            for field in row:
                if field not in table["fields"] and field != table["key"]:
                    warnings.append(f"{label}: field {field!r} is not in the schema")
            for field, rule in table["fields"].items():
                problems += field_problems(label, field, rule, row, ids)
    counts = {name: len(r) for name, r in rows.items()}
    return {"rows": counts}, problems, warnings


def field_problems(label: str, field: str, rule: dict, row: dict, ids: dict) -> list[str]:
    if field not in row:
        return [f"{label}: missing required {field!r}"] if rule.get("required") else []
    value, kind = row[field], rule["type"]
    if not type_ok(value, kind):
        return [f"{label}: {field} should be {kind}"]
    found = []
    if kind in ("number", "integer"):
        if "min" in rule and value < rule["min"]:
            found.append(f"{label}: {field} {value} is under {rule['min']}")
        if "max" in rule and value > rule["max"]:
            found.append(f"{label}: {field} {value} is over {rule['max']}")
    if "enum" in rule and value not in rule["enum"]:
        found.append(f"{label}: {field} {value!r} is not one of {rule['enum']}")
    targets = [value] if kind == "ref" else (value if kind == "list"
                                             and rule.get("items") == "ref" else [])
    for target in targets:
        if target not in ids.get(rule.get("table"), set()):
            found.append(f"{label}: {field} points to missing {rule['table']} {target!r}")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lint game data against a schema.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("schema", help="schema.json")
    parser.add_argument("--data", required=True, help="folder holding the data files")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data_dir = Path(args.data)
        if not data_dir.is_dir():
            raise InputError(f"Data folder not found: {data_dir}")
        data, problems, warnings = lint(load_schema(Path(args.schema)), data_dir)
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"{sum(data['rows'].values())} rows pass the schema." if ok
                   else f"{len(problems)} data problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in problems + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
