#!/usr/bin/env python3
"""Check a motion-matching database plan: coverage, root motion, size, memory, search cost.

    mm_database_check.py motion-matching.json [--json]

The file (see assets/motion-matching.json) gives `sample_rate_hz`, `features` (`bones` with
position and velocity, `trajectory_points` with position and facing on the ground plane),
`mirror` (true doubles the poses), `required_tags`, the search budget (`search_budget_ms`,
`ns_per_float` measured or estimated on the weakest device) and `clips`, each with `name`,
`duration_s`, `tags` and `root_motion`.

Floats per pose = bones x 6 + trajectory_points x 4. Poses = sum of durations x sample rate
(x 2 when mirrored). The check fails when:
- a required tag has no clip (the matcher cannot produce that movement);
- a locomotion clip has no root motion (it cannot be matched on trajectory);
- one brute-force search (poses x floats x ns_per_float) exceeds the search budget; use a
  KD-tree or PCA-reduced search, fewer features, or a smaller database.

Warning: memory above 64 MB, a clip shorter than 1 s (little to match against).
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

MEMORY_WARN_MB = 64


class InputError(Exception):
    pass


def positive(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise InputError(f"{name} must be a number above 0")
    return float(value)


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError("the file must be a JSON object")
    positive(data.get("sample_rate_hz"), "sample_rate_hz")
    positive(data.get("search_budget_ms"), "search_budget_ms")
    positive(data.get("ns_per_float"), "ns_per_float")
    features = data.get("features")
    if not isinstance(features, dict):
        raise InputError("features needs bones and trajectory_points")
    for key in ("bones", "trajectory_points"):
        value = features.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise InputError(f"features.{key} must be a whole number >= 0")
    clips = data.get("clips")
    if not isinstance(clips, list) or not clips:
        raise InputError("clips must be a non-empty list")
    for clip in clips:
        if not isinstance(clip, dict) or not clip.get("name"):
            raise InputError("each clip needs a name")
        positive(clip.get("duration_s"), f"{clip['name']}.duration_s")
        if not isinstance(clip.get("tags", []), list):
            raise InputError(f"{clip['name']}.tags must be a list")
    return data


def check(data: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    features = data["features"]
    floats = features["bones"] * 6 + features["trajectory_points"] * 4
    mirror = 2 if data.get("mirror") else 1
    seconds = sum(c["duration_s"] for c in data["clips"])
    poses = int(seconds * data["sample_rate_hz"]) * mirror
    tags = {t for c in data["clips"] for t in c.get("tags", [])}
    missing = [t for t in data.get("required_tags", []) if t not in tags]
    if missing:
        problems.append(f"no clip covers: {', '.join(missing)}")
    for clip in data["clips"]:
        if not clip.get("root_motion", False):
            problems.append(f"{clip['name']}: no root motion; it cannot match trajectories")
        if clip["duration_s"] < 1:
            warnings.append(f"{clip['name']}: shorter than 1 s")
    search_ms = poses * floats * data["ns_per_float"] / 1e6
    if search_ms > data["search_budget_ms"]:
        problems.append(f"brute-force search costs {search_ms:.2f} ms, over the "
                        f"{data['search_budget_ms']} ms budget: use a KD-tree or PCA search")
    memory_mb = poses * floats * 4 / 1e6
    if memory_mb > MEMORY_WARN_MB:
        warnings.append(f"feature database is {memory_mb:.0f} MB")
    return {"poses": poses, "floats_per_pose": floats, "minutes": round(seconds / 60, 2),
            "memory_mb": round(memory_mb, 2), "search_ms": round(search_ms, 3),
            "tags": sorted(tags)}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a motion-matching database plan.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("database", help="motion-matching.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.database)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"{data['poses']} poses cover every tag within the search budget." if ok
                   else f"{len(problems)} motion-matching problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for key in ("poses", "floats_per_pose", "memory_mb", "search_ms"):
            if key in data:
                print(f"  {key}: {data[key]}")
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
