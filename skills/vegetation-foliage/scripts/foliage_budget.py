#!/usr/bin/env python3
"""Estimate visible vegetation instances and triangles per layer against a device budget.

    foliage_budget.py foliage.json [--device pc] [--json]

The file (see assets/foliage.json) gives `fov_deg` (horizontal field of view), `devices`
(per device: `max_instances`, `max_tris`, optional `distance_scale` to shorten every distance
on that device) and `layers`, each with `name`, `density_per_m2`, `max_distance_m`, `shadows`
and `lods`: rings with `until_m` (outer distance) and `tris` per instance.

Instances in a ring = density x (fov / 360) x pi x (outer^2 - inner^2): a flat field seen from
the ground, the worst case for a wide open view. The check fails when:
- total visible instances or triangles exceed the device's budget;
- a layer's LOD rings are not in increasing distance, or the last ring stops short of
  max_distance_m;
- a later LOD has as many or more triangles than the one before.

Warning: small plants (under 50 triangles at LOD 0) casting shadows.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


class InputError(Exception):
    pass


def positive(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise InputError(f"{name} must be a number above 0")
    return float(value)


def load(path: Path, device: str) -> tuple[dict, dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError("the file must be a JSON object")
    fov = positive(data.get("fov_deg"), "fov_deg")
    if fov > 360:
        raise InputError("fov_deg must be 360 or less")
    budget = (data.get("devices") or {}).get(device)
    if not isinstance(budget, dict):
        raise InputError(f"no device {device!r} in devices")
    positive(budget.get("max_instances"), "max_instances")
    positive(budget.get("max_tris"), "max_tris")
    layers = data.get("layers")
    if not isinstance(layers, list) or not layers:
        raise InputError("layers must be a non-empty list")
    for layer in layers:
        if not isinstance(layer, dict) or not layer.get("name"):
            raise InputError("each layer needs a name")
        positive(layer.get("density_per_m2"), f"{layer['name']}.density_per_m2")
        positive(layer.get("max_distance_m"), f"{layer['name']}.max_distance_m")
        lods = layer.get("lods")
        if not isinstance(lods, list) or not lods:
            raise InputError(f"{layer['name']}: lods must be a non-empty list")
        for ring in lods:
            if not isinstance(ring, dict):
                raise InputError(f"{layer['name']}: each LOD ring needs until_m and tris")
            positive(ring.get("until_m"), f"{layer['name']}.until_m")
            positive(ring.get("tris"), f"{layer['name']}.tris")
    return data, budget


def check(data: dict, budget: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings, rows = [], [], []
    sector = data["fov_deg"] / 360
    scale = budget.get("distance_scale", 1.0)
    total_instances = total_tris = 0.0
    for layer in data["layers"]:
        name = layer["name"]
        inner = 0.0
        instances = tris = 0.0
        last_tris = math.inf
        for ring in layer["lods"]:
            outer = min(ring["until_m"], layer["max_distance_m"]) * scale
            if outer <= inner:
                problems.append(f"{name}: LOD rings must increase in distance")
                break
            count = layer["density_per_m2"] * sector * math.pi * (outer ** 2 - inner ** 2)
            instances += count
            tris += count * ring["tris"]
            if ring["tris"] >= last_tris:
                problems.append(f"{name}: a later LOD has as many or more triangles")
            last_tris = ring["tris"]
            inner = outer
        if layer["lods"][-1]["until_m"] < layer["max_distance_m"]:
            problems.append(f"{name}: last LOD ring ends before max_distance_m")
        if layer.get("shadows") and layer["lods"][0]["tris"] < 50:
            warnings.append(f"{name}: small plants casting shadows")
        rows.append({"name": name, "instances": round(instances), "tris": round(tris)})
        total_instances += instances
        total_tris += tris
    if total_instances > budget["max_instances"]:
        problems.append(f"{round(total_instances)} visible instances exceed "
                        f"{int(budget['max_instances'])}")
    if total_tris > budget["max_tris"]:
        problems.append(f"{round(total_tris)} visible triangles exceed {int(budget['max_tris'])}")
    return {"instances": round(total_instances), "tris": round(total_tris),
            "layers": rows}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check vegetation against a device budget.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("table", help="foliage.json")
    parser.add_argument("--device", default="pc")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(*load(Path(args.table), args.device))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"{data['instances']} instances, {data['tris']} triangles fit {args.device}."
                   if ok else f"{len(problems)} foliage budget problem(s) on {args.device}.")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for row in data.get("layers", []):
            print(f"  {row['name']}: {row['instances']} instances, {row['tris']} tris")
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
