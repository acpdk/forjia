#!/usr/bin/env python3
"""Check an Unreal material list (CSV) against per-device instruction and sampler budgets.

    material_budget.py materials.csv [--budgets material-budgets.json] [--json]

The CSV has one row per material or material instance, read from the material editor's Stats
panel or the Platform Stats window (`references/` explains how):
    material,parent,blend,device,ps_instructions,vs_instructions,samplers,shared_samplers,static_switches
`parent` is empty for a master (parent) material. `blend` is opaque, masked, translucent or
additive. `device` matches a key of the budgets file (pc, mobile). `shared_samplers` is yes
when the material's textures use a shared sampler source.

A row fails when:
- `samplers` exceeds 16 and `shared_samplers` is not yes (Shader Model 5 allows 16 sampler
  states per shader; a shared sampler source lifts the limit to the texture count);
- `ps_instructions` (base pass pixel shader) exceeds the budget for its device and blend mode;
- a master material has more than `max_static_switches` static switches (each switch can
  double the shader permutations that compile and ship, common practice);
- an instance names a parent that is not in the list.

Warnings: a master material used directly by a placed object (`placed` column yes) instead
of an instance.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SAMPLER_LIMIT = 16
DEFAULT_BUDGETS = Path(__file__).resolve().parents[1] / "assets" / "material-budgets.json"
REQUIRED = ("material", "parent", "blend", "device", "ps_instructions", "samplers")


class InputError(Exception):
    pass


def load_json(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data.get("devices"), dict):
        raise InputError("budgets file needs a 'devices' object")
    return data


def load_rows(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
        if missing:
            raise InputError(f"CSV is missing columns: {', '.join(missing)}")
        rows = list(reader)
    if not rows:
        raise InputError("CSV has no materials")
    return rows


def _int(row: dict, key: str) -> int:
    value = (row.get(key) or "0").strip()
    try:
        return int(value)
    except ValueError as exc:
        raise InputError(f"{row['material']}: {key} must be a whole number") from exc


def _yes(row: dict, key: str) -> bool:
    return (row.get(key) or "").strip().lower() in ("yes", "true", "1")


def check(rows: list[dict], budgets: dict) -> tuple[list[str], list[str]]:
    problems, warnings = [], []
    names = {r["material"] for r in rows}
    max_switches = int(budgets.get("max_static_switches", 4))
    for row in rows:
        name = row["material"]
        device = row["device"].strip()
        blend = row["blend"].strip().lower()
        limits = budgets["devices"].get(device)
        if limits is None:
            raise InputError(f"{name}: device {device!r} is not in the budgets file")
        if blend not in limits:
            raise InputError(f"{name}: blend {blend!r} has no budget for {device}")
        ps = _int(row, "ps_instructions")
        if ps > limits[blend]:
            problems.append(f"{name} ({device}, {blend}): {ps} pixel instructions, budget "
                            f"{limits[blend]}")
        samplers = _int(row, "samplers")
        if samplers > SAMPLER_LIMIT and not _yes(row, "shared_samplers"):
            problems.append(f"{name}: {samplers} samplers exceeds {SAMPLER_LIMIT}; set the "
                            "textures' Sampler Source to a shared sampler")
        parent = (row.get("parent") or "").strip()
        if parent and parent not in names:
            problems.append(f"{name}: parent {parent!r} is not in the list")
        if not parent:
            switches = _int(row, "static_switches")
            if switches > max_switches:
                problems.append(f"{name}: {switches} static switches (max {max_switches}); "
                                "up to 2^n permutations compile; split the master or use "
                                "dynamic parameters")
            if _yes(row, "placed"):
                warnings.append(f"{name}: a master material placed directly; place an "
                                "instance so artists tune it without recompiling shaders")
    return problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Unreal material stats against budgets.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("materials", help="materials.csv")
    parser.add_argument("--budgets", default=str(DEFAULT_BUDGETS))
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        rows = load_rows(Path(args.materials))
        problems, warnings = check(rows, load_json(Path(args.budgets)))
    except (InputError, OSError, csv.Error, ValueError) as exc:
        ok, code, summary, problems, warnings = False, 2, str(exc), [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"{len(rows)} materials inside budget." if ok
                   else f"{len(problems)} material problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {"problems": problems},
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
