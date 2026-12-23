#!/usr/bin/env python3
"""Check a game's post-processing stack (assets/post-stack.json) before it ships.

The stack file records the project's one tonemapper, its LUT, each post effect with its
strength, and the per-scene grades. The check fails when:
- there is no tonemapper, or a scene overrides it (one tonemapper per project keeps the look
  consistent; the grade changes per scene, the tonemapper does not);
- the LUT size is not one the engines read (16, 32, 33, 64 or 65 per axis);
- an effect that some players cannot tolerate is on without a player toggle: motion blur,
  camera motion blur, chromatic aberration, film grain, depth of field, lens distortion,
  screen flashes and strong vignette (common practice; the same options `accessibility` and
  `settings-and-options` list);
- an effect's strength is outside 0-1 (the file stores normalised strengths so the check is
  engine-neutral; the engine skill converts them);
- a scene has no mood line (a grade without a reason drifts).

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

NEEDS_TOGGLE = {"motion_blur", "camera_motion_blur", "chromatic_aberration", "film_grain",
                "depth_of_field", "lens_distortion", "screen_flash", "vignette"}
KNOWN = NEEDS_TOGGLE | {"bloom", "ambient_occlusion", "exposure", "sharpen", "fog",
                        "lens_flare", "color_grading", "outline", "posterize", "pixelate"}
LUT_SIZES = {16, 32, 33, 64, 65}
VIGNETTE_FREE = 0.25  # a light vignette below this needs no toggle (common practice)


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError("post stack must be a JSON object")
    return data


def check(stack: dict) -> tuple[list[str], list[str]]:
    problems, warnings = [], []
    if not str(stack.get("tonemapper", "")).strip():
        problems.append("no tonemapper set; choose one for the whole project")
    lut = stack.get("lut")
    if lut is not None and (not isinstance(lut, dict) or lut.get("size") not in LUT_SIZES):
        problems.append(f"lut.size must be one of {sorted(LUT_SIZES)}")
    effects = stack.get("effects", {})
    if not isinstance(effects, dict):
        raise InputError("'effects' must be an object of effect name to settings")
    for name, settings in effects.items():
        if not isinstance(settings, dict):
            raise InputError(f"effect {name!r} must be an object")
        if name not in KNOWN:
            warnings.append(f"{name}: unknown effect name, not checked for a toggle")
        enabled = settings.get("enabled", True)
        strength = settings.get("strength")
        if strength is not None and (not isinstance(strength, (int, float))
                                     or not 0 <= strength <= 1):
            problems.append(f"{name}: strength {strength!r} must be a number in 0-1")
            continue
        light_vignette = (name == "vignette" and isinstance(strength, (int, float))
                          and strength < VIGNETTE_FREE)
        if (enabled and name in NEEDS_TOGGLE and not light_vignette
                and not settings.get("player_toggle")):
            problems.append(f"{name}: on without a player toggle; some players get motion "
                            "sickness, eye strain or cannot read through it")
    scenes = stack.get("scenes", {})
    if not isinstance(scenes, dict):
        raise InputError("'scenes' must be an object of scene name to grade")
    for scene, grade in scenes.items():
        if not isinstance(grade, dict):
            raise InputError(f"scene {scene!r} must be an object")
        if "tonemapper" in grade and grade["tonemapper"] != stack.get("tonemapper"):
            problems.append(f"{scene}: overrides the tonemapper; change the grade instead")
        if not str(grade.get("mood", "")).strip():
            problems.append(f"{scene}: no mood line; say what the grade is for")
        for name, value in (grade.get("effects") or {}).items():
            base = effects.get(name, {})
            if (name in NEEDS_TOGGLE and not base.get("player_toggle")
                    and not (name == "vignette" and isinstance(value, (int, float))
                             and value < VIGNETTE_FREE)):
                problems.append(f"{scene}: turns on {name} with no player toggle in the "
                                "project stack")
    return problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a post-processing stack JSON.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("stack", help="post-stack.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings = check(load(Path(args.stack)))
    except InputError as exc:
        problems, warnings, code, summary = [], [], 2, str(exc)
        ok = False
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = "Post stack is consistent and every risky effect has a toggle." if ok \
            else f"{len(problems)} post-processing problem(s)."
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
