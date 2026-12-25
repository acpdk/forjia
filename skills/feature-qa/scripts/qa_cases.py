#!/usr/bin/env python3
"""Test plan of every mechanic, menu screen, button and game flow, and proof each one works.

`plan` turns the mechanics sheet (docs/mechanics.json) and the menu flow (docs/menu-flow.json)
into docs/qa/test-plan.json: one case per mechanic (and its limits when core), per mechanic
interaction, per menu screen, per menu item, per destructive item (cancel changes nothing) and
per game flow the menus imply (pause, game over and retry, results, settings that persist,
save and continue, new game, rapid input). An item shown only in some states (`when` in the menu
flow) and a default focus that depends on it give cases with that `state`, except the states the
flow lists in `never`. A case is proven only
by a bot route that presses the game's own controls (playthrough-bot) and a passing run of that
exact route.

`check` reads the plan, each case's route (docs/qa/cases/<id>.json) and the bot runs, and
fails a case when:
- its route is missing, is not a scripted route with goal_at "end", or its level is not
  "qa.<case id>";
- the route checks nothing before the first input or nothing after the last one, or no state
  key checked before differs after (the input changed nothing the test can see); steady cases
  (cancel, rapid input) need the same key equal before and after instead;
- a screen case never checks ui.screen and, where there is a focus (never on a phone), ui.focus,
  an item case that opens a screen never
  checks that ui.screen after an input, a mechanic case checks only ui.* keys;
- a case with a `state` never checks it before its last input;
- no run played it, the newest run played an older version of the route, or that run did not
  win, used cheats or logged engine errors. A case about a failure (a load that breaks) names the
  errors it must log in its route's `expected_errors`, and `check` lists them as warnings.

`--delivery playable` is the first delivery: cases of mechanic limits, combinations and rapid
input that are not proven get the status `later` instead of failing, and wait for the polish
round. Everything else (each mechanic, screen, button, cancel and flow) must pass in every
delivery. The default, `polished`, needs every case.

Usage:
  qa_cases.py plan [--mechanics M.json] [--menus F.json] [--out PLAN] [--check] [--json]
  qa_cases.py check PLAN [--runs DIR ...] [--only KINDS] [--routes-only]
                    [--delivery playable|polished] [--report MD] [--json]
Exit codes: 0 pass, 1 problems (or a stale plan with --check), 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from itertools import product
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

MAX_CONDITIONS = 10  # as check_menu_flow.py
PREFIX = "qa."  # route level of a case; `forjia play check` leaves these out of the levels
CASES_DIR = "docs/qa/cases"
DEFAULT_PLAN = "docs/qa/test-plan.json"
PLATFORM = "docs/platform.json"
KINDS = ("mechanic", "limit", "interaction", "screen", "item", "undo", "flow", "extra")
INPUT_OPS = ("press", "hold", "sequence", "smooth", "go", "talk")
CHECK_OPS = ("expect", "wait")
AUTO_KINDS = {"boot", "splash", "legal", "loading"}
DESTRUCTIVE = {"quit", "quit_to_menu", "overwrite_save", "delete_save", "discard_changes",
               "reset_settings", "new_game_overwrite", "abandon_run"}
DELIVERIES = ("polished", "playable")
# Case ids the first delivery may leave for the polish round: the game is complete without them.
LATER = ("limit.", "combo.", "flow.rapid-input")
SAFE_ID = re.compile(r"[^a-z0-9_.-]+")
# Flows the menu kinds imply: (case id, screen kind that implies it or None for always, check).
FLOWS = (
    ("flow.boot-to-play", None,
     "From launch, gameplay is reached through the menus within the spec's press budget and the "
     "player can act at once: expect ui.screen gameplay, then use one verb and expect its "
     "effect."),
    ("flow.rapid-input", None,
     "Press accept and back alternately 20 times, one tick apart, on the title, main menu and "
     "pause screens: exactly one screen stays open (ui.screen is a screen of the spec), focus "
     "is never empty, no engine error."),
    ("flow.pause", "pause",
     "Pausing stops everything that moves or counts and resuming goes on from the same state; "
     "pause also opens in each other state of play this game has (whatever its rules call them)."),
    ("flow.game-over-retry", "game_over",
     "Losing opens game over; starting again from it gives the state an attempt begins with, for "
     "every key the lost attempt changed, and no input held at the end leaks into the new one."),
    ("flow.results-next", "results",
     "Finishing opens results that say what really happened in the run (its outcome, and its "
     "numbers when the game keeps any); the item that goes on leads where the flow says."),
    ("flow.settings-persist", "settings",
     "Change one setting of each tab, leave the menu and start the game again: every value is "
     "kept and applied (volume heard, resolution set, binding used)."),
    ("flow.save-continue", "load",
     "Save in play, go to the main menu and continue (or load the slot): every key the save holds "
     "has the value it had."),
    ("flow.new-game-resets", "main_menu",
     "After playing, a new game starts with nothing of the last one, except what the rules say "
     "it keeps."),
)


class InputError(Exception):
    pass


def safe(text: str) -> str:
    return SAFE_ID.sub("-", str(text).strip().lower()).strip("-.") or "x"


def read_json(path: Path, what: str):
    if not path.is_file():
        raise InputError(f"{what} not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:
        raise InputError(f"Cannot read {path} as UTF-8 JSON: {exc}") from exc


def as_list(value, where: str) -> list:
    if value is None:
        return []
    if not isinstance(value, list):
        raise InputError(f"{where} must be a list")
    return [v for v in value if isinstance(v, dict)]


# ------------------------------------------------------------------ plan


def mechanic_cases(sheet: dict) -> list[dict]:
    cases = []
    for mech in as_list(sheet.get("mechanics"), "mechanics.json: mechanics"):
        mid = safe(mech.get("id", ""))
        rule = str(mech.get("rule", "")).strip()
        feedback = str(mech.get("feedback", "")).strip()
        source = f"docs/mechanics.json#{mech.get('id')}"
        cases.append({"id": f"mech.{mid}", "kind": "mechanic", "source": source,
                      "core": bool(mech.get("core")),
                      "check": f"{rule} Feedback: {feedback}".strip(),
                      "how": "Expect the game state the rule changes, use the verb with the "
                             "game's own controls, expect the rule's numbers after it."})
        if mech.get("core"):
            cases.append({"id": f"limit.{mid}", "kind": "limit", "source": source,
                          "check": f"{rule} At its limits: at the lowest and highest value of what "
                                   "it uses, at the borders of where it works, and in each state "
                                   "of the game that blocks it (paused, ended), the verb does "
                                   "what the rule says and nothing else.",
                          "how": "One route per limit is fine; each expects the state before "
                                 "and after the verb."})
    for pair in as_list(sheet.get("interactions"), "mechanics.json: interactions"):
        a, b = safe(pair.get("a", "")), safe(pair.get("b", ""))
        cases.append({"id": f"combo.{a}.{b}", "kind": "interaction",
                      "source": f"docs/mechanics.json#interactions:{a}+{b}",
                      "check": str(pair.get("result", "")).strip(),
                      "how": "Use both verbs in the route and expect the combined result."})
    return cases


def opened_by(screens: list[dict]) -> dict[str, list[str]]:
    parents: dict[str, list[str]] = {}
    for scr in screens:
        if scr.get("auto_next"):
            parents.setdefault(scr["auto_next"], []).append(scr["id"])
        for item in as_list(scr.get("items"), f"screen {scr.get('id')}: items"):
            if item.get("to"):
                parents.setdefault(item["to"], []).append(f"{scr['id']}.{item.get('id')}")
    return parents


def item_check(scr: dict, item: dict, kinds: dict[str, str]) -> str:
    label, to, action = item.get("label") or item.get("id"), item.get("to"), item.get("action")
    if scr.get("kind") == "gameplay":
        return f"The gameplay event '{label}' opens {to or 'its effect'}: cause it by playing."
    if action in DESTRUCTIVE and kinds.get(scr["id"]) == "confirm":
        if action == "quit":
            return (f"Confirming '{label}' quits: the game sets app.quit_requested true and, in "
                    "a bot run, waits instead of closing.")
        then = f", then {to} opens" if to and to != "previous" else ""
        return (f"Confirming '{label}' performs {action}: expect its effect on the save, the "
                f"settings or the run{then}.")
    if action == "continue":
        return f"'{label}' loads the newest save: expect its level and position, then {to}."
    if to == "previous":
        return f"'{label}' returns to the screen that opened {scr['id']}."
    if to:
        return f"Moving focus to '{label}' and pressing accept opens {to}."
    return (f"'{label}' acts in place: write the state it changes (a setting value, a tab, a "
            "toggle) and expect that change.")


def condition(scr: dict, item: dict) -> dict:
    """The yes/no state an item needs to be shown, {} when it always is."""
    when = item.get("when", {})
    if not isinstance(when, dict) or not all(isinstance(v, bool) for v in when.values()):
        raise InputError(f"screen {scr['id']}: item {item.get('id')}: 'when' must be an object of "
                         "state keys with true or false")
    return when


def impossible_states(flow: dict) -> list[dict]:
    never = flow.get("never", [])
    if not isinstance(never, list) or not all(
            isinstance(n, dict) and n and all(isinstance(v, bool) for v in n.values())
            for n in never):
        raise InputError("menu-flow.json: 'never' must be a list of objects of state keys with "
                         "true or false")
    return never


def impossible(state: dict, never: list[dict]) -> bool:
    """The state holds every value of an entry of `never`."""
    return any(entry.items() <= state.items() for entry in never)


def focus_cases(scr: dict, items: list[dict], never: list[dict]) -> list[tuple[str | None, dict]]:
    """Each item that may get the default focus, with the state that gives it: the first one shown
    of `default_focus`. None is the focus when no item of it is shown."""
    order = scr.get("default_focus")
    order = order if isinstance(order, list) else [] if order is None else [order]
    needs = {item.get("id"): condition(scr, item) for item in items}
    keys = sorted({k for name in order for k in needs.get(name, {})})
    if len(keys) > MAX_CONDITIONS:
        raise InputError(f"screen {scr['id']}: more than {MAX_CONDITIONS} state keys in 'when'")
    found: dict[str | None, dict] = {}
    for values in product((True, False), repeat=len(keys)):
        state, asked = dict(zip(keys, values)), {}
        if impossible(state, never):
            continue
        for name in order:
            wrong = [k for k, v in needs.get(name, {}).items() if state[k] != v]
            if not wrong:
                found.setdefault(name, {**asked, **needs.get(name, {})})
                break
            asked[wrong[0]] = state[wrong[0]]
        else:
            found.setdefault(None, asked)
    return list(found.items())


def in_state(state: dict) -> str:
    return "With " + ", ".join(f"{k} {json.dumps(v)}" for k, v in state.items()) + ": " \
        if state else ""


def screen_cases(scr: dict, kind: str, opened: list[str], never: list[dict]) -> list[dict]:
    sid, items = scr["id"], as_list(scr.get("items"), f"screen {scr['id']}: items")
    base = {"id": f"screen.{safe(sid)}", "kind": "screen", "source": f"docs/menu-flow.json#{sid}",
            "screen": sid}
    focuses, cases = focus_cases(scr, items, never), []
    if kind in AUTO_KINDS:
        cases.append({**base, "check": f"{sid} goes to {scr.get('auto_next')} by itself, and "
                                       "accept on it does not skip into a broken state."})
        focuses = [(name, state) for name, state in focuses if name]
    several = kind in AUTO_KINDS or len(focuses) > 1
    for focus, state in focuses:
        how = [f"opened from {', '.join(opened) or 'boot'}"]
        if focus:
            how.append(f"focus starts on {focus}")
        if scr.get("back"):
            how.append(f"back goes to {scr['back']}")
        if scr.get("pauses_world"):
            how.append("the world is paused while it is open")
        cases.append({**base, "id": base["id"] + (f".{safe(focus)}" if several and focus else ""),
                      "focus": focus, **({"state": state} if state else {}),
                      "check": f"{in_state(state)}{sid} opens: " + "; ".join(how) + "; every item "
                               "shown can get focus with the profile's input (keys, pad, touch)."})
    return cases


def menu_cases(flow: dict) -> list[dict]:
    screens = [s for s in as_list(flow.get("screens"), "menu-flow.json: screens")
               if isinstance(s.get("id"), str)]
    kinds = {s["id"]: s.get("kind", "other") for s in screens}
    auto = {s["id"]: s.get("auto_next") for s in screens if kinds[s["id"]] in AUTO_KINDS}
    parents, never = opened_by(screens), impossible_states(flow)
    cases = []
    for scr in screens:
        sid, kind = scr["id"], kinds[scr["id"]]
        source = f"docs/menu-flow.json#{sid}"
        if kind != "gameplay":
            cases += screen_cases(scr, kind, parents.get(sid, []), never)
        for item in as_list(scr.get("items"), f"screen {sid}: items"):
            iid = item.get("id")
            to = item.get("to")
            state = condition(scr, item)
            if impossible(state, never):
                raise InputError(f"screen {sid}: item {iid} is never shown: 'never' rules out its "
                                 "'when'")
            asked = {"state": state} if state else {}
            case = {"id": f"item.{safe(sid)}.{safe(iid)}", "kind": "item",
                    "source": f"{source}.{iid}", "screen": sid, **asked,
                    "check": in_state(state) + item_check(scr, item, kinds)}
            if to and to != "previous" and to in kinds:
                # a loading screen may pass in less than a tick: its next screen counts too
                chain = [to]
                while chain[-1] in auto and auto[chain[-1]] and auto[chain[-1]] not in chain:
                    chain.append(auto[chain[-1]])
                case["opens"] = chain
            cases.append(case)
            if item.get("action") in DESTRUCTIVE and kinds.get(to) == "confirm":
                cases.append({"id": f"undo.{safe(sid)}.{safe(iid)}", "kind": "undo",
                              "source": f"{source}.{iid}", "steady": True, **asked,
                              "check": f"{in_state(state)}Opening '{item.get('label') or iid}' and "
                                       f"backing out of {to} (cancel and back) changes nothing: "
                                       "the save, the settings and the run are as before."})
    present = set(kinds.values())
    if any(i.get("action") == "continue" for s in screens for i in as_list(s.get("items"), "")):
        present.add("load")
    for cid, needs, text in FLOWS:
        if needs is None or needs in present:
            cases.append({"id": cid, "kind": "flow", "source": "docs/menu-flow.json",
                          "check": text, **({"steady": True} if cid == "flow.rapid-input"
                                            else {})})
    return cases


def build_plan(mechanics: Path | None, menus: Path | None, old: dict | None) -> tuple[dict, dict]:
    if not mechanics and not menus:
        raise InputError("Give --mechanics, --menus or both.")
    cases: list[dict] = []
    sources = {}
    if mechanics:
        sheet = read_json(mechanics, "Mechanics sheet")
        if not isinstance(sheet, dict):
            raise InputError(f"{mechanics} must be a JSON object")
        cases += mechanic_cases(sheet)
        sources["mechanics"] = str(mechanics)
    if menus:
        flow = read_json(menus, "Menu flow")
        if not isinstance(flow, dict):
            raise InputError(f"{menus} must be a JSON object")
        cases += menu_cases(flow)
        sources["menus"] = str(menus)
    old_cases = {c.get("id"): c for c in as_list((old or {}).get("cases"), "plan cases")}
    seen, merged = set(), []
    for case in cases:
        if case["id"] in seen:
            raise InputError(f"two cases share the id {case['id']}: make the ids in the source "
                             "unique after lower-casing")
        seen.add(case["id"])
        kept = old_cases.get(case["id"], {})
        # the worker's route path and notes survive a regeneration; the source fields win
        merged.append({**{k: v for k, v in kept.items() if k in ("route", "notes")}, **case})
    merged += [c for cid, c in old_cases.items() if c.get("kind") == "extra" and cid not in seen]
    for case in merged:
        case.setdefault("route", f"{CASES_DIR}/{case['id']}.json")
    diff = {"added": sorted(seen - set(old_cases)),
            "changed": sorted(c["id"] for c in cases if c["id"] in old_cases and any(
                c.get(k) != old_cases[c["id"]].get(k) for k in ("state", "focus"))),
            "removed": sorted(cid for cid, c in old_cases.items()
                              if cid not in seen and c.get("kind") != "extra")}
    return {"sources": sources, "cases": merged}, diff


# ------------------------------------------------------------------ check


def checks(steps: list, ops) -> list[tuple[int, dict]]:
    found = []
    for index, step in enumerate(steps):
        if isinstance(step, dict):
            for op in ops:
                if isinstance(step.get(op), dict):
                    found.append((index, step[op]))
    return found


def on_phone(route: dict) -> bool:
    """The route plays on a phone, where nothing has focus: its profile, else the game's first one,
    else a route that only touches."""
    device = route.get("profile")
    if device is None and Path(PLATFORM).is_file():
        profiles = read_json(Path(PLATFORM), "Platform plan").get("profiles")
        first = profiles[0] if isinstance(profiles, list) and profiles else None
        device = first.get("device") if isinstance(first, dict) else None
    if device is not None:
        return device == "mobile"
    controls = route.get("controls")
    names = [n for v in controls.values() for n in (v if isinstance(v, list) else [v])] \
        if isinstance(controls, dict) else []
    return bool(names) and all(str(n).startswith(("touch:", "phone:")) for n in names)


def route_problems(case: dict, route) -> list[str]:
    if not isinstance(route, dict):
        return ["the route is not a JSON object"]
    found = []
    if route.get("level") != PREFIX + case["id"]:
        found.append(f"level must be '{PREFIX}{case['id']}', got {route.get('level')!r}")
    if route.get("policy", "scripted") != "scripted":
        found.append("policy must be scripted")
    if route.get("goal_at") != "end":
        found.append('goal_at must be "end", so the run cannot win before its checks ran')
    steps = route.get("steps")
    if not isinstance(steps, list) or not steps:
        return [*found, "steps are missing"]
    inputs = [i for i, s in enumerate(steps) if isinstance(s, dict)
              and any(op in s for op in INPUT_OPS)]
    if not inputs:
        return [*found, "no step presses, holds, walks or talks: the case tests nothing"]
    before = [c for i, c in checks(steps, CHECK_OPS) if i < inputs[0]]
    after = [c for i, c in checks(steps, CHECK_OPS) if i > inputs[-1]]
    goal = route.get("goal") if isinstance(route.get("goal"), dict) else {}
    after_all = [*after, goal]
    if not before:
        found.append("no expect or wait before the first input: the state it changes is "
                     "never seen first")
    if not after:
        found.append("no expect or wait after the last input: the result is never checked")
    first = {k: v for c in before for k, v in c.items()}
    last = {k: v for c in after_all for k, v in c.items()}
    shared = set(first) & set(last)
    if before and after:
        if case.get("steady"):
            # What play brought about first counts too, when the route then opens and backs out.
            early = [c for i, c in checks(steps, CHECK_OPS) if i < inputs[max(len(inputs) - 2, 0)]]
            if not any(k in last and last[k] == v for c in [*before, *early]
                       for k, v in c.items()):
                found.append("a steady case must check one key before and after with the same "
                             "value: nothing may change")
        elif not any(first[k] != last[k] for k in shared):
            found.append("no key checked before the input has a different value after it: the "
                         "route does not prove the input did anything")
    reached = [c for i, c in checks(steps, CHECK_OPS) if i < inputs[-1] or case["kind"] == "screen"]
    lacks = {k: v for k, v in (case.get("state") or {}).items()
             if not any(k in c and c[k] is v for c in reached)}
    if lacks:
        found.append(f"never checks the state the case is about, {json.dumps(lacks)}, before its "
                     "last input: play until the game is in it, then expect it")
    seen = {k for _, c in checks(steps, CHECK_OPS) for k in c} | set(goal)
    all_checks = [*(c for _, c in checks(steps, CHECK_OPS)), goal]
    if case["kind"] == "screen":
        if not any(c.get("ui.screen") == case.get("screen") for c in all_checks):
            found.append(f"never checks ui.screen == {case.get('screen')!r}")
        if case.get("focus") and not on_phone(route) and \
                not any(c.get("ui.focus") == case["focus"] for c in all_checks):
            found.append(f"never checks the default focus ui.focus == {case['focus']!r}")
    opens = case.get("opens") or []
    opens = [opens] if isinstance(opens, str) else opens
    after_first = [*(c for i, c in checks(steps, CHECK_OPS) if i > inputs[0]), goal]
    if opens and not any(c.get("ui.screen") in opens for c in after_first):
        found.append(f"never checks that ui.screen becomes {' or '.join(opens)} after the input")
    if case["kind"] in ("mechanic", "limit", "interaction") and \
            not any(not k.startswith("ui.") for k in seen):
        found.append("checks only ui.* keys: a mechanic case must check the game state the "
                     "rule changes")
    return found


def find_runs(folders: list[str]) -> dict[str, list[dict]]:
    runs: dict[str, list[dict]] = {}
    for raw in folders:
        base = Path(raw)
        if not base.exists():
            raise InputError(f"Runs folder not found: {raw}")
        files = [base] if base.is_file() else sorted(base.rglob("result.json"))
        for file in files:
            try:
                result = json.loads(file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(result, dict) or not str(result.get("level", "")).startswith(PREFIX):
                continue
            route_file = file.with_name("route.json")
            try:
                played = json.loads(route_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                played = None
            runs.setdefault(result["level"][len(PREFIX):], []).append(
                {**result, "_file": str(file), "_route": played, "_mtime": file.stat().st_mtime})
    for found in runs.values():
        found.sort(key=lambda r: r["_mtime"])
    return runs


def same_route(played, route: dict) -> bool:
    if not isinstance(played, dict):
        return False
    return all(played.get(k) == route.get(k) for k in
            ("start", "goal", "steps", "controls", "profile", "resolution", "expected_errors"))


def run_problem(runs: list[dict], route: dict) -> tuple[str | None, str | None]:
    if not runs:
        return "never run: forjia play run the route", None
    last = runs[-1]
    if not same_route(last.get("_route"), route):
        return "the newest run played an older version of the route: run it again", last["_file"]
    if last.get("cheats"):
        return "the game reported debug.cheats during the run", last["_file"]
    if last.get("log_errors"):
        return f"engine errors: {last['log_errors'][0]}", last["_file"]
    if not (last.get("passed") and last.get("outcome") == "win"):
        step = last.get("failed_step") or {}
        where = f" at step {step.get('index')} ({step.get('op')} " \
                f"{json.dumps(step.get('arg'))})" if step else ""
        return f"{last.get('outcome')}{where}: {last.get('reason')}", last["_file"]
    return None, last["_file"]


def check_plan(plan: dict, runs: dict | None, only: set[str] | None,
               delivery: str = "polished") -> tuple[list, list, list]:
    rows, problems, warnings = [], [], []
    for case in as_list(plan.get("cases"), "test plan: cases"):
        if not isinstance(case.get("id"), str) or case.get("kind") not in KINDS:
            raise InputError(f"every case needs an id and a kind from {', '.join(KINDS)}")
        if only and case["kind"] not in only:
            continue
        row = {"id": case["id"], "kind": case["kind"], "check": case.get("check", "")}
        if case.get("not_applicable"):
            if case["kind"] != "flow":
                row.update(status="fail", reason="only a flow case may be not_applicable; "
                           "remove the mechanic or menu item from its source instead")
            else:
                row.update(status="n/a", reason=str(case["not_applicable"]))
                warnings.append(f"{case['id']}: not applicable: {case['not_applicable']}")
                rows.append(row)
                continue
        else:
            path = Path(case.get("route") or f"{CASES_DIR}/{case['id']}.json")
            row["route"] = str(path)
            try:
                route = read_json(path, "Route")
                found = route_problems(case, route)
            except InputError as exc:
                route, found = None, [str(exc)]
            if route and route.get("expected_errors"):
                warnings.append(f"{case['id']}: passes with these errors in its log, right only "
                                "for a case about a failure: "
                                + "; ".join(map(str, route["expected_errors"])))
            if found:
                row.update(status="fail", reason="; ".join(found))
            elif runs is None:
                row.update(status="route ok")
            else:
                reason, result = run_problem(runs.get(case["id"], []), route)
                row.update(status="fail" if reason else "pass", run=result)
                if reason:
                    row["reason"] = reason
        if row["status"] == "fail" and delivery == "playable" and case["id"].startswith(LATER):
            row["status"] = "later"
        if row["status"] == "fail":
            problems.append(f"{case['id']}: {row['reason']}")
        rows.append(row)
    if not rows:
        raise InputError("the plan has no cases to check")
    return rows, problems, warnings


def report_markdown(rows: list[dict]) -> str:
    lines = ["# Feature QA coverage", "",
             "Written by `qa_cases.py check --report`. A case passes only with a winning bot run "
             "of its current route; `later` waits for the polish round.", "",
             "| Case | Kind | Status | What it proves | Run or reason |", "|---|---|---|---|---|"]
    for row in rows:
        detail = row.get("reason") or row.get("run") or ""
        text = row["check"].replace("|", "/")
        lines.append(f"| {row['id']} | {row['kind']} | {row['status']} | {text} | "
                     f"{str(detail).replace('|', '/')} |")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ main


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list, next_step) -> None:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": next_step}, indent=2, ensure_ascii=False))
        return
    print(summary)
    for line in data.get("problems", []):
        print(f"  problem: {line}")
    for line in warnings:
        print(f"  warning: {line}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    plan_p = sub.add_parser("plan", help="write the test plan from the design files")
    plan_p.add_argument("--mechanics", help="docs/mechanics.json")
    plan_p.add_argument("--menus", help="docs/menu-flow.json")
    plan_p.add_argument("--out", default=DEFAULT_PLAN)
    plan_p.add_argument("--check", action="store_true",
                        help="write nothing; exit 1 when a case would be added, changed or removed")
    plan_p.add_argument("--json", action="store_true")
    check_p = sub.add_parser("check", help="prove every case with its route and bot run")
    check_p.add_argument("plan")
    check_p.add_argument("--runs", nargs="*", default=[".forjia/bot-runs"])
    check_p.add_argument("--only", help="comma-separated kinds: " + ",".join(KINDS))
    check_p.add_argument("--routes-only", action="store_true",
                         help="check the routes only, before any run")
    check_p.add_argument("--delivery", choices=DELIVERIES, default="polished",
                         help="playable: limits, combinations and rapid input may wait")
    check_p.add_argument("--report", help="write a Markdown table of every case")
    check_p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            return plan_command(args)
        return check_command(args)
    except (InputError, ValueError, TypeError) as exc:
        emit(args.json, False, str(exc), {}, [], None)
        return 2


def plan_command(args) -> int:
    out = Path(args.out)
    old = read_json(out, "Test plan") if out.is_file() else None
    plan, diff = build_plan(Path(args.mechanics) if args.mechanics else None,
                            Path(args.menus) if args.menus else None, old)
    counts = {k: sum(c["kind"] == k for c in plan["cases"]) for k in KINDS}
    data = {"cases": len(plan["cases"]), "by_kind": {k: n for k, n in counts.items() if n},
            **diff, "plan": str(out)}
    if args.check:
        stale = bool(diff["added"] or diff["changed"] or diff["removed"]) or old is None
        data["problems"] = ([f"case to add: {c}" for c in diff["added"]]
                            + [f"case whose state or focus changed: {c}" for c in diff["changed"]]
                            + [f"case to remove: {c}" for c in diff["removed"]])
        emit(args.json, not stale, "The test plan is out of date with the design files."
             if stale else "The test plan covers every mechanic, screen, item and flow.",
             data, [], "Run qa_cases.py plan without --check, then write the new routes."
             if stale else None)
        return 1 if stale else 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    emit(args.json, True, f"Wrote {len(plan['cases'])} cases to {out}.", data, [],
         f"Write one route per case in {CASES_DIR}/ (feature-qa, step 3).")
    return 0


def check_command(args) -> int:
    plan = read_json(Path(args.plan), "Test plan")
    if not isinstance(plan, dict):
        raise InputError("the test plan must be a JSON object with a 'cases' list")
    only = {k.strip() for k in args.only.split(",")} if args.only else None
    if only and only - set(KINDS):
        raise InputError(f"--only: unknown kind(s) {', '.join(sorted(only - set(KINDS)))}")
    runs = None if args.routes_only else find_runs(args.runs)
    rows, problems, warnings = check_plan(plan, runs, only, args.delivery)
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(report_markdown(rows), encoding="utf-8")
    done = sum(r["status"] in ("pass", "route ok", "n/a") for r in rows)
    what = "routes are valid" if args.routes_only else "cases are proven by a bot run"
    later = [r["id"] for r in rows if r["status"] == "later"]
    ok = not problems
    summary = (f"All {len(rows) - len(later)} {what}."
               + (f" {len(later)} wait for the polish round." if later else "") if ok
               else f"{len(problems)} of {len(rows)} cases fail; {done} pass.")
    emit(args.json, ok, summary,
         {"cases": rows, "passed": done, "total": len(rows), "problems": problems,
          "later": later}, warnings,
         None if ok else "File each failing case as an issue with its failed step and capture; "
         "fix the game, not the expectation, unless the case's check shows the route was wrong; "
         "then run the route again.")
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
