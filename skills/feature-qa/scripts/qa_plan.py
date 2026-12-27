"""The cases a game owes: one per mechanic, limit, screen, item and flow of its design files."""

from __future__ import annotations

import json
from itertools import product
from pathlib import Path

from qa_files import InputError, as_list, read_json, safe

MAX_CONDITIONS = 10  # as check_menu_flow.py
CASES_DIR = "docs/qa/cases"
AUTO_KINDS = {"boot", "splash", "legal", "loading"}
DESTRUCTIVE = {"quit", "quit_to_menu", "overwrite_save", "delete_save", "discard_changes",
               "reset_settings", "new_game_overwrite", "abandon_run"}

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
