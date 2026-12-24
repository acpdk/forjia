#!/usr/bin/env python3
"""Check a mechanics sheet: verbs, mechanics, choices, randomness, progression, rewards, difficulty.

Reads the JSON sheet described in assets/mechanics-sheet-format.md (example:
assets/mechanics-sheet.json) and checks that:
- the game's pillars are listed with unique ids;
- 1-3 verbs are marked core and the total verb count stays within the scope's cap
  (common practice: jam 5, indie 7, aa 10, aaa 12);
- every mechanic has a unique id, a listed verb, a rule, feedback, pillar ids that exist and a
  test status (untested, paper, greybox, playtested);
- at least one mechanic is marked core, and before status "production" every core mechanic is
  tested beyond "untested";
- interactions name mechanics that exist;
- every options table has 2-100 choices, every option states a trade-off and no option is
  strictly dominated (as good or better on every listed stat and better on at least one);
- randomness entries say "input" or "output", and output randomness has a mitigation;
- progression entries say "skill" or "power";
- no reward is pay-to-win or fake urgency, and monetised random rewards (loot boxes) need an
  explicit "allowed_by_owner" record;
- per_device entries name a device, the change of the platform plan they carry out and its values;
  with --platform docs/platform.json, every change the plan lists for a device has one;
- at indie scope or larger, difficulty lists at least one assist or difficulty option.

Usage: check_mechanics.py SHEET.json [--platform docs/platform.json] [--json]
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; names may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

MAX_BYTES = 2_000_000  # a mechanics sheet is a few kilobytes; refuse anything absurd
MAX_CHOICES = 100  # per option table; keeps the pairwise dominance check fast
SCOPES = ("jam", "indie", "aa", "aaa")
VERB_CAP = {"jam": 5, "indie": 7, "aa": 10, "aaa": 12}  # common practice, not a published rule
CORE_VERBS = (1, 3)
STATUSES = {"concept", "prototype", "production"}
TESTS = {"untested", "paper", "greybox", "playtested"}
RANDOM_KINDS = {"input", "output"}
PROGRESSION_KINDS = {"skill", "power"}
DIRECTIONS = {"higher", "lower"}
LISTS = ("pillars", "verbs", "mechanics", "interactions", "options", "randomness",
         "progression", "rewards", "per_device")
DEVICES = ("pc", "mobile")


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path} is larger than {MAX_BYTES} bytes; a mechanics sheet is small")
    try:
        sheet = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:  # not UTF-8, too deep, huge numbers
        raise InputError(f"Cannot read {path} as UTF-8 JSON: {exc}") from exc
    if not isinstance(sheet, dict):
        raise InputError("The sheet must be a JSON object with a 'mechanics' list.")
    if not isinstance(sheet.get("mechanics"), list) or not sheet["mechanics"]:
        raise InputError("'mechanics' must be a non-empty list.")
    for key in LISTS:
        if key in sheet and not isinstance(sheet[key], list):
            raise InputError(f"'{key}' must be a JSON list.")
    if "difficulty" in sheet and not isinstance(sheet["difficulty"], dict):
        raise InputError("'difficulty' must be a JSON object.")
    for index, mech in enumerate(sheet["mechanics"]):
        if not isinstance(mech, dict):
            raise InputError(f"mechanics[{index}] must be a JSON object.")
    return sheet


def text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def number(value) -> float | None:
    """A finite real number, or None (booleans, strings, NaN and infinity are not numbers)."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        result = float(value)
    except OverflowError:
        return None
    return result if math.isfinite(result) else None


def label(entry, index: int, what: str) -> str:
    if isinstance(entry, dict) and text(entry.get("id")):
        return f"{what} '{entry['id']}'"
    return f"{what}[{index}]"


def check_pillars(sheet: dict, problems: list[str]) -> set[str]:
    ids: set[str] = set()
    pillars = sheet.get("pillars", [])
    if not pillars:
        problems.append("pillars: none listed; copy them from docs/design.md (design-pillars) "
                        "so every mechanic can name the pillar it serves")
    for index, pillar in enumerate(pillars):
        if not isinstance(pillar, dict) or not text(pillar.get("id")):
            problems.append(f"pillars[{index}] needs a string 'id'")
            continue
        if pillar["id"] in ids:
            problems.append(f"pillars: id '{pillar['id']}' is used twice")
        ids.add(pillar["id"])
    return ids


def check_verbs(sheet: dict, scope: str | None, problems: list[str], data: dict) -> set[str]:
    names: set[str] = set()
    core = 0
    for index, verb in enumerate(sheet.get("verbs", [])):
        if not isinstance(verb, dict) or not text(verb.get("verb")):
            problems.append(f"verbs[{index}] needs a string 'verb'")
            continue
        if verb["verb"] in names:
            problems.append(f"verbs: '{verb['verb']}' is listed twice")
        names.add(verb["verb"])
        if verb.get("core") is True:
            core += 1
    data["verbs"], data["core_verbs"] = len(names), core
    low, high = CORE_VERBS
    if not low <= core <= high:
        problems.append(f"verbs: {core} marked core; mark {low}-{high} (\"core\": true) so the "
                        "game has a small set of strong verbs")
    cap = VERB_CAP.get(scope or "")
    if cap is not None and len(names) > cap:
        problems.append(f"verbs: {len(names)} verbs for scope '{scope}' (cap {cap}, common "
                        "practice); merge or cut verbs before adding content")
    return names


def check_mechanics(sheet: dict, verbs: set[str], pillars: set[str], problems: list[str],
                    warnings: list[str], data: dict) -> set[str]:
    ids: set[str] = set()
    core: list[dict] = []
    used_verbs: set[str] = set()
    for index, mech in enumerate(sheet["mechanics"]):
        name = label(mech, index, "mechanic")
        if not text(mech.get("id")):
            problems.append(f"{name}: needs a string 'id'")
        elif mech["id"] in ids:
            problems.append(f"{name}: id is used twice")
        else:
            ids.add(mech["id"])
        verb = mech.get("verb")
        if not text(verb):
            problems.append(f"{name}: needs the player 'verb' it uses")
        elif verb not in verbs:
            problems.append(f"{name}: verb '{verb}' is not in the verbs list")
        else:
            used_verbs.add(verb)
        for key, why in (("rule", "what the game does when the player acts"),
                         ("feedback", "what the player sees, hears or feels right away")):
            if not text(mech.get(key)):
                problems.append(f"{name}: needs a '{key}' ({why})")
        refs = mech.get("pillars")
        if not isinstance(refs, list) or not refs:
            problems.append(f"{name}: needs a non-empty 'pillars' list; a mechanic that serves "
                            "no pillar is building for the sake of building")
        else:
            for ref in refs:
                if not isinstance(ref, str) or ref not in pillars:
                    problems.append(f"{name}: pillar {ref!r} does not exist")
        test = mech.get("test")
        if not isinstance(test, str) or test not in TESTS:
            problems.append(f"{name}: 'test' must be one of {', '.join(sorted(TESTS))}; "
                            f"got {test!r}")
        if mech.get("core") is True:
            core.append(mech)
    data["mechanics"] = len(sheet["mechanics"])
    data["core_mechanics"] = sorted(str(m.get("id")) for m in core)
    if not core:
        problems.append("mechanics: no mechanic is marked \"core\": true; name the one the "
                        "whole game is built around")
    if sheet.get("status") == "production":
        for mech in core:
            if mech.get("test") == "untested":
                problems.append(f"mechanic '{mech.get('id')}' is core but untested and status "
                                "is 'production'; paper or greybox test it first")
    for verb in sorted(verbs - used_verbs):
        warnings.append(f"verb '{verb}' has no mechanic; cut it or write its rule")
    return ids


def check_interactions(sheet: dict, mech_ids: set[str], problems: list[str],
                       warnings: list[str]) -> None:
    rows = sheet.get("interactions", [])
    if len(mech_ids) > 1 and not rows:
        warnings.append("no interactions table: list how mechanics combine, or say they do "
                        "not; depth comes from interactions")
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            problems.append(f"interactions[{index}] must be an object")
            continue
        for key in ("a", "b"):
            ref = row.get(key)
            if not isinstance(ref, str) or ref not in mech_ids:
                problems.append(f"interactions[{index}]: '{key}' {ref!r} is not a mechanic id")
        if not text(row.get("result")):
            problems.append(f"interactions[{index}]: needs a 'result' (what happens when they "
                            "combine)")


def dominates(a: dict, b: dict, stats: dict) -> bool:
    better = False
    for stat, direction in stats.items():
        x, y = a[stat], b[stat]
        if direction == "lower":
            x, y = -x, -y
        if x < y:
            return False
        if x > y:
            better = True
    return better


def check_options(sheet: dict, problems: list[str], warnings: list[str], data: dict) -> None:
    data["option_tables"] = 0
    for t_index, table in enumerate(sheet.get("options", [])):
        name = label(table, t_index, "options table")
        if not isinstance(table, dict):
            problems.append(f"{name} must be an object")
            continue
        data["option_tables"] += 1
        stats = table.get("stats")
        if not isinstance(stats, dict) or not stats or \
                not all(isinstance(v, str) and v in DIRECTIONS for v in stats.values()):
            problems.append(f"{name}: 'stats' must map each stat to \"higher\" or \"lower\" "
                            "(which way is better for the player)")
            stats = None
        choices = table.get("choices")
        if not isinstance(choices, list) or len(choices) < 2:
            problems.append(f"{name}: needs at least two 'choices'; one option is not a choice")
            continue
        if len(choices) > MAX_CHOICES:
            problems.append(f"{name}: {len(choices)} choices; split it into tables of at most "
                            f"{MAX_CHOICES} (one table per decision the player makes)")
            continue
        valid: list[tuple[str, dict]] = []
        for c_index, choice in enumerate(choices):
            cname = label(choice, c_index, "choice")
            if not isinstance(choice, dict):
                problems.append(f"{name}: {cname} must be an object")
                continue
            if not text(choice.get("trade_off")):
                problems.append(f"{name}: {cname} has no 'trade_off'; every option must cost "
                                "something or it is not a real choice")
            if stats is None:
                continue
            values = choice.get("values")
            if not isinstance(values, dict):
                problems.append(f"{name}: {cname} needs 'values' for every stat")
                continue
            nums = {s: number(values.get(s)) for s in stats}
            missing = sorted(s for s, v in nums.items() if v is None)
            if missing:
                problems.append(f"{name}: {cname} needs a finite number for "
                                f"{', '.join(missing)}")
                continue
            valid.append((cname, nums))
        for a_name, a in valid:
            for b_name, b in valid:
                if a is not b and dominates(a, b, stats or {}):
                    problems.append(f"{name}: {a_name} strictly dominates {b_name} (as good or "
                                    "better on every stat); give the weaker one an edge or "
                                    "cut it")
        for i, (a_name, a) in enumerate(valid):
            for b_name, b in valid[i + 1:]:
                if a == b:
                    warnings.append(f"{name}: {a_name} and {b_name} have identical stats; "
                                    "make sure they differ in some way the player feels")


def check_randomness(sheet: dict, problems: list[str], data: dict) -> None:
    kinds = {"input": 0, "output": 0}
    for index, entry in enumerate(sheet.get("randomness", [])):
        name = label(entry, index, "randomness")
        if not isinstance(entry, dict):
            problems.append(f"{name} must be an object")
            continue
        kind = entry.get("kind")
        if not isinstance(kind, str) or kind not in RANDOM_KINDS:
            problems.append(f"{name}: 'kind' must be \"input\" (before the decision) or "
                            f"\"output\" (after it); got {kind!r}")
            continue
        kinds[kind] += 1
        if kind == "output" and not text(entry.get("mitigation")):
            problems.append(f"{name}: output randomness needs a 'mitigation' (bad-luck "
                            "protection, shown odds, small swings or a way to recover)")
    data["randomness"] = kinds


def check_progression(sheet: dict, problems: list[str], warnings: list[str],
                      data: dict) -> None:
    kinds = {"skill": 0, "power": 0}
    for index, entry in enumerate(sheet.get("progression", [])):
        name = label(entry, index, "progression")
        if not isinstance(entry, dict):
            problems.append(f"{name} must be an object")
            continue
        kind = entry.get("kind")
        if not isinstance(kind, str) or kind not in PROGRESSION_KINDS:
            problems.append(f"{name}: 'kind' must be \"skill\" (the player gets better) or "
                            f"\"power\" (the character gets stronger); got {kind!r}")
            continue
        kinds[kind] += 1
    data["progression"] = kinds
    if kinds["power"] and not kinds["skill"]:
        warnings.append("progression is power only: numbers grow but the player does not; "
                        "add at least one skill track (new techniques, harder challenges)")


def check_rewards(sheet: dict, problems: list[str], data: dict) -> None:
    monetised = 0
    for index, entry in enumerate(sheet.get("rewards", [])):
        name = label(entry, index, "reward")
        if not isinstance(entry, dict):
            problems.append(f"{name} must be an object")
            continue
        if entry.get("pay_to_win") is True:
            problems.append(f"{name}: pay_to_win is true; never sell power over other players "
                            "or over the game's challenge")
        if entry.get("fake_urgency") is True:
            problems.append(f"{name}: fake_urgency is true; no fake timers or scarcity to "
                            "push a purchase or a login")
        if entry.get("monetised") is True:
            monetised += 1
            if entry.get("random") is True and not text(entry.get("allowed_by_owner")):
                problems.append(f"{name}: a paid random reward (loot box); remove it, or record "
                                "the owner's explicit decision in 'allowed_by_owner'")
    data["monetised_rewards"] = monetised


def check_difficulty(sheet: dict, scope: str | None, problems: list[str], data: dict) -> None:
    difficulty = sheet.get("difficulty", {})
    found = []
    for key in ("assists", "options"):
        items = difficulty.get(key, [])
        if isinstance(items, list):
            found += [item for item in items if text(item)]
        else:
            problems.append(f"difficulty: '{key}' must be a list of strings")
    data["difficulty_options"] = len(found)
    if scope in SCOPES[1:] and not found:
        problems.append(f"difficulty: scope '{scope}' needs at least one assist or difficulty "
                        "option (accessibility); list it in 'assists' or 'options'")


def planned_changes(path: Path) -> list[tuple[str, str]]:
    """(device, sentence) of every rule the platform plan changes on a device."""
    try:
        plan = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError) as exc:
        raise InputError(f"Cannot read the platform plan {path}: {exc}") from exc
    profiles = plan.get("profiles") if isinstance(plan, dict) else None
    if not isinstance(profiles, list) or not all(isinstance(p, dict) for p in profiles):
        raise InputError(f"{path} has no 'profiles' list; it is not a platform plan")
    return [(str(p.get("device")), change) for p in profiles
            if isinstance(p.get("mechanics"), list) for change in p["mechanics"] if text(change)]


def check_per_device(sheet: dict, mech_ids: set[str], changes: list[tuple[str, str]],
                     problems: list[str]) -> None:
    carried = set()
    for index, row in enumerate(sheet.get("per_device", [])):
        name = f"per_device[{index}]"
        if not isinstance(row, dict) or row.get("device") not in DEVICES:
            problems.append(f"{name}: 'device' must be pc or mobile")
            continue
        for key, why in (("change", "the sentence of docs/platform.json it carries out"),
                         ("values", "the numbers of the rule on this device")):
            if not text(row.get(key)):
                problems.append(f"{name}: needs '{key}' ({why})")
        if "mechanic" in row and row["mechanic"] not in mech_ids:
            problems.append(f"{name}: mechanic {row['mechanic']!r} is not a mechanic id")
        carried.add((row["device"], str(row.get("change")).strip()))
    problems += [f"per_device: no entry gives the values of the {device} change '{change}' "
                 "(copy the sentence into 'change')" for device, change in changes
                 if (device, change.strip()) not in carried]


def check(sheet: dict, changes: list[tuple[str, str]] = ()) -> tuple[list[str], list[str], dict]:
    problems: list[str] = []
    warnings: list[str] = []
    data: dict = {}
    scope = sheet.get("scope")
    if not isinstance(scope, str) or scope not in SCOPES:
        problems.append(f"scope must be one of {', '.join(SCOPES)}; got {scope!r}")
        scope = None
    status = sheet.get("status")
    if not isinstance(status, str) or status not in STATUSES:
        problems.append(f"status must be one of {', '.join(sorted(STATUSES))}; got {status!r}")
    data["scope"], data["status"] = scope, status if isinstance(status, str) else None
    pillars = check_pillars(sheet, problems)
    data["pillars"] = len(pillars)
    verbs = check_verbs(sheet, scope, problems, data)
    mech_ids = check_mechanics(sheet, verbs, pillars, problems, warnings, data)
    check_per_device(sheet, mech_ids, changes, problems)
    check_interactions(sheet, mech_ids, problems, warnings)
    check_options(sheet, problems, warnings, data)
    check_randomness(sheet, problems, data)
    check_progression(sheet, problems, warnings, data)
    check_rewards(sheet, problems, data)
    check_difficulty(sheet, scope, problems, data)
    return problems, warnings, data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="mechanics sheet (JSON)")
    parser.add_argument("--platform", help="platform plan (docs/platform.json): every rule it "
                        "changes on a device needs its values in per_device")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        sheet = load(Path(args.path))
        problems, warnings, data = check(
            sheet, planned_changes(Path(args.platform)) if args.platform else [])
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}) if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = (f"Mechanics sheet passes: {data['mechanics']} mechanics, {data['verbs']} verbs "
               f"({data['core_verbs']} core), {data['pillars']} pillars." if ok
               else f"{len(problems)} mechanics-sheet problem(s).")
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
