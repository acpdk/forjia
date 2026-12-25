#!/usr/bin/env python3
"""Check a settings spec (JSON) for a game's settings menu: tabs, settings, presets, safety rules.

The format is described in references/settings-spec-format.md; a passing example is
assets/settings-spec.example.json. The checker reports:
- `schema_version` missing or not an integer >= 1 (settings files must survive updates);
- a setting without a unique `id`, a declared `tab`, a `type` (toggle, slider, choice, keybind),
  a unique persistence `key` or an `apply` mode (live, on-confirm, restart);
- a default outside its slider range or choice list, or of the wrong kind;
- a display setting (role display_mode, resolution or monitor) without `revert_seconds` > 0
  and `apply: on-confirm`, so a bad mode reverts by itself;
- a preset naming an unknown setting or an invalid value, or presets without a Custom preset;
- a tab without `reset: true` (reset to defaults per tab);
- no audio slider on the master bus;
  a menu of at most 6 settings may instead have one reset for all of it (`reset: true` on the
  spec) and a toggle on the master bus;
- an entry of `motion_effects` without a setting with that role that can be turned off.

Usage: check_settings.py SPEC.json [--json]
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; labels may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

TYPES = ("toggle", "slider", "choice", "keybind")
APPLY_MODES = ("live", "on-confirm", "restart")
DISPLAY_ROLES = ("display_mode", "resolution", "monitor")
SMALL_MENU = 6  # settings a player sees at once; common practice
OFF_WORDS = ("off", "none", "disabled")


class InputError(Exception):
    pass


def is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def value_problem(setting: dict, value: object) -> str | None:
    """Why `value` is not valid for `setting`, or None when it is."""
    kind = setting.get("type")
    if kind == "toggle":
        return None if isinstance(value, bool) else "must be true or false"
    if kind == "slider":
        low, high = setting.get("min"), setting.get("max")
        if not (is_number(low) and is_number(high) and low < high):
            return "slider needs numeric min < max"
        if not is_number(value) or not low <= value <= high:
            return f"must be a number from {low} to {high}"
        return None
    if kind == "choice":
        choices = setting.get("choices")
        if not isinstance(choices, list) or not choices:
            return "choice needs a non-empty 'choices' list"
        return None if value in choices else f"must be one of {choices}"
    if kind == "keybind":
        return None if isinstance(value, str) and value.strip() else "must be a key or button name"
    return None


def can_turn_off(setting: dict) -> bool:
    kind = setting.get("type")
    if kind == "toggle":
        return True
    if kind == "slider":
        return is_number(setting.get("min")) and setting["min"] == 0
    if kind == "choice":
        return any(isinstance(c, str) and c.lower() in OFF_WORDS
                   for c in setting.get("choices") or [])
    return False


def check_settings(spec: dict, problems: list[str], tab_ids: set[str]) -> dict[str, dict]:
    by_id: dict[str, dict] = {}
    keys: dict[str, str] = {}
    for index, setting in enumerate(spec["settings"]):
        if not isinstance(setting, dict):
            problems.append(f"settings[{index}]: not an object")
            continue
        sid = setting.get("id")
        name = sid if isinstance(sid, str) and sid.strip() else f"settings[{index}]"
        if name == f"settings[{index}]":
            problems.append(f"{name}: 'id' must be a non-empty string")
        elif sid in by_id:
            problems.append(f"setting '{sid}': duplicate id")
        else:
            by_id[sid] = setting
        tab = setting.get("tab")
        if not isinstance(tab, str) or tab not in tab_ids:
            problems.append(f"setting '{name}': tab {setting.get('tab')!r} is not declared "
                            "in 'tabs'")
        if setting.get("type") not in TYPES:
            problems.append(f"setting '{name}': type {setting.get('type')!r} is not one of "
                            f"{', '.join(TYPES)}")
        elif "default" not in setting:
            problems.append(f"setting '{name}': no 'default'")
        else:
            why = value_problem(setting, setting["default"])
            if why:
                problems.append(f"setting '{name}': default {setting['default']!r} {why}")
        key = setting.get("key")
        if not isinstance(key, str) or not key.strip():
            problems.append(f"setting '{name}': 'key' (persistence key) must be a non-empty "
                            "string")
        elif key in keys:
            problems.append(f"setting '{name}': persistence key '{key}' is also used by "
                            f"'{keys[key]}'")
        else:
            keys[key] = name
        if setting.get("apply") not in APPLY_MODES:
            problems.append(f"setting '{name}': apply {setting.get('apply')!r} is not one of "
                            f"{', '.join(APPLY_MODES)}")
        if setting.get("role") in DISPLAY_ROLES:
            seconds = setting.get("revert_seconds")
            if not is_number(seconds) or seconds <= 0 or setting.get("apply") != "on-confirm":
                problems.append(f"setting '{name}': display setting needs apply 'on-confirm' "
                                "and 'revert_seconds' > 0 (keep these settings? countdown)")
    return by_id


def check_presets(spec: dict, by_id: dict[str, dict], problems: list[str]) -> list[str]:
    presets = spec.get("presets", [])
    if not isinstance(presets, list):
        problems.append("'presets' must be a list")
        return []
    names = []
    has_custom = False
    for index, preset in enumerate(presets):
        if not isinstance(preset, dict) or not isinstance(preset.get("id"), str):
            problems.append(f"presets[{index}]: needs an object with a string 'id'")
            continue
        if preset["id"] in names:
            problems.append(f"preset '{preset['id']}': duplicate id")
        names.append(preset["id"])
        if preset.get("custom") is True:
            has_custom = True
            continue
        values = preset.get("values")
        if not isinstance(values, dict) or not values:
            problems.append(f"preset '{preset['id']}': 'values' must be a non-empty object")
            continue
        for sid, value in values.items():
            if sid not in by_id:
                problems.append(f"preset '{preset['id']}': unknown setting '{sid}'")
                continue
            why = value_problem(by_id[sid], value)
            if why:
                problems.append(f"preset '{preset['id']}': '{sid}' = {value!r} {why}")
    if presets and not has_custom:
        problems.append("presets exist but none has 'custom': true; a manual change must "
                        "show Custom instead of a wrong preset name")
    return names


def check(spec: object) -> tuple[list[str], list[str], dict]:
    if not isinstance(spec, dict):
        raise InputError("the spec must be a JSON object")
    if not isinstance(spec.get("settings"), list) or not spec["settings"]:
        raise InputError("the spec needs a non-empty 'settings' list")
    if not isinstance(spec.get("tabs"), list) or not spec["tabs"]:
        raise InputError("the spec needs a non-empty 'tabs' list")
    problems: list[str] = []
    warnings: list[str] = []
    version = spec.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        problems.append("'schema_version' must be an integer >= 1 so old settings files can "
                        "be migrated")

    small = len(spec["settings"]) <= SMALL_MENU
    tab_ids: set[str] = set()
    for index, tab in enumerate(spec["tabs"]):
        if not isinstance(tab, dict) or not isinstance(tab.get("id"), str):
            problems.append(f"tabs[{index}]: needs an object with a string 'id'")
            continue
        if tab["id"] in tab_ids:
            problems.append(f"tab '{tab['id']}': duplicate id")
        tab_ids.add(tab["id"])
        if tab.get("reset") is not True and not (small and spec.get("reset") is True):
            problems.append(f"tab '{tab['id']}': no reset to defaults ('reset': true)")

    by_id = check_settings(spec, problems, tab_ids)
    used_tabs = {s.get("tab") for s in by_id.values() if isinstance(s.get("tab"), str)}
    warnings += [f"tab '{t}' has no settings" for t in sorted(tab_ids - used_tabs)]
    preset_names = check_presets(spec, by_id, problems)

    volume = ("slider", "toggle") if small else ("slider",)
    if not any(s.get("type") in volume and str(s.get("bus", "")).lower() == "master"
               for s in by_id.values()):
        problems.append("no audio slider on the master bus ('bus': 'master')")

    effects = spec.get("motion_effects", [])
    if not isinstance(effects, list):
        problems.append("'motion_effects' must be a list")
        effects = []
    for effect in effects:
        if not isinstance(effect, str):
            problems.append(f"motion effect {effect!r} must be a role name (string)")
            continue
        matches = [s for s in by_id.values() if s.get("role") == effect]
        if not matches:
            problems.append(f"motion effect '{effect}' has no setting with role '{effect}'")
        elif not any(can_turn_off(s) for s in matches):
            problems.append(f"motion effect '{effect}' cannot be turned off (toggle, slider "
                            "from 0, or a choice with 'off')")
    if not effects:
        warnings.append("no 'motion_effects' listed; list camera_shake, motion_blur and any "
                        "other motion the game uses")

    data = {"settings": len(by_id), "tabs": sorted(tab_ids), "presets": preset_names,
            "motion_effects": effects}
    return problems, warnings, data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="settings spec (JSON)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        path = Path(args.path)
        try:
            text = path.read_text(encoding="utf-8-sig")  # Notepad adds a BOM
        except (OSError, UnicodeDecodeError) as error:
            raise InputError(f"cannot read {path}: {error}") from error
        try:
            spec = json.loads(text)
        except (ValueError, RecursionError) as error:
            raise InputError(f"{path} is not valid JSON: {error}") from error
        problems, warnings, data = check(spec)
    except InputError as error:
        if args.json:
            print(json.dumps({"ok": False, "summary": str(error), "data": {}, "warnings": []},
                             ensure_ascii=False))
        else:
            print(f"error: {error}", file=sys.stderr)
        return 2
    ok = not problems
    summary = (f"Settings spec passes: {data['settings']} settings in {len(data['tabs'])} tabs."
               if ok else f"{len(problems)} problem(s) in the settings spec.")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2, ensure_ascii=False))
    else:
        print(summary)
        for line in problems:
            print(f"  problem: {line}")
        for line in warnings:
            print(f"  warning: {line}")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
