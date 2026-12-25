#!/usr/bin/env python3
"""Check a menu flow spec: reachability, back targets, focus, confirms and presses to play.

Reads the JSON spec described in assets/menu-flow-format.md (blank: assets/menu-flow.json)
and checks that:
- a main menu and a gameplay screen exist, and every target names a real screen;
- every screen is reachable from the boot screen;
- every screen that is not a root (boot, splash, legal, loading, title, main_menu, gameplay)
  has a back target ("previous" pops the screen stack), and no screen is a dead end: the
  main menu can be reached from every screen;
- every screen with items has a default focus that names one of its items, and an item of it is
  shown in every state that shows any (items with `when`); states listed in `never` are left out,
  and an item that only they would show is a problem;
- destructive actions (quit, overwrite or delete a save, discard changes, reset) open a
  confirm screen first, and a confirm screen never focuses its destructive item by default;
- the gameplay screen is reachable within N button presses from boot (auto steps cost 0);
- an online game does not pause the world from its pause menu.

Usage: check_menu_flow.py SPEC.json [--max-presses N] [--json]
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from collections import deque
from itertools import product
from pathlib import Path

# Windows consoles default to a legacy code page; screen labels may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

KINDS = {"boot", "splash", "legal", "loading", "main_menu", "title", "gameplay", "pause",
         "settings", "confirm", "load", "save", "credits", "extras", "game_over", "results",
         "other"}
ROOT_KINDS = {"boot", "splash", "legal", "loading", "gameplay", "main_menu", "title"}
AUTO_KINDS = {"boot", "splash", "legal", "loading"}
DESTRUCTIVE = {"quit", "quit_to_menu", "overwrite_save", "delete_save", "discard_changes",
               "reset_settings", "new_game_overwrite", "abandon_run"}
DEFAULT_MAX_PRESSES = 3
MAX_CONDITIONS = 10  # yes/no state keys on one screen: 1024 combinations are checked at once
PREVIOUS = "previous"  # pop the screen stack: return to whichever screen opened this one


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        spec = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:  # not UTF-8, too deep, huge numbers
        raise InputError(f"Cannot read {path} as UTF-8 JSON: {exc}") from exc
    if not isinstance(spec, dict):
        raise InputError("The spec must be a JSON object with a 'screens' list.")
    screens = spec.get("screens")
    if not isinstance(screens, list) or not screens:
        raise InputError("'screens' must be a non-empty list.")
    never = spec.get("never", [])
    if not isinstance(never, list) or not all(
            isinstance(n, dict) and n and all(isinstance(v, bool) for v in n.values())
            for n in never):
        raise InputError("'never' must be a list of objects of state keys with true or false.")
    seen = set()
    for index, screen in enumerate(screens):
        if not isinstance(screen, dict) or not isinstance(screen.get("id"), str) \
                or not screen["id"]:
            raise InputError(f"screens[{index}] needs a string 'id'.")
        if screen["id"] == PREVIOUS:
            raise InputError(f"screens[{index}]: '{PREVIOUS}' is reserved for popping the stack.")
        if screen["id"] in seen:
            raise InputError(f"Duplicate screen id '{screen['id']}'.")
        seen.add(screen["id"])
        items = screen.get("items", [])
        if not isinstance(items, list) or not all(
                isinstance(i, dict) and isinstance(i.get("id"), str) for i in items):
            raise InputError(f"Screen '{screen['id']}': 'items' must be a list of objects "
                             "with a string 'id'.")
        for item in items:
            when = item.get("when", {"": True})
            if not isinstance(when, dict) or not when or \
                    not all(isinstance(v, bool) for v in when.values()):
                raise InputError(f"Screen '{screen['id']}': item '{item['id']}': 'when' must be an "
                                 "object of state keys with true or false.")
        if len(conditions(items)) > MAX_CONDITIONS:
            raise InputError(f"Screen '{screen['id']}': more than {MAX_CONDITIONS} state keys in "
                             "'when'.")
        if not all(isinstance(i, str) for i in focus_order(screen)):
            raise InputError(f"Screen '{screen['id']}': 'default_focus' must be an item id or a "
                             "list of item ids.")
    if not isinstance(spec.get("platforms", []), list):
        raise InputError("'platforms' must be a list of strings.")
    return spec


def focus_order(screen: dict) -> list:
    """The items that may get the default focus: the first one shown does."""
    focus = screen.get("default_focus")
    return focus if isinstance(focus, list) else [] if focus is None else [focus]


def conditions(items: list[dict]) -> list[str]:
    return sorted({key for item in items for key in item.get("when", {})})


def impossible(state: dict, never: list[dict]) -> bool:
    """The state holds every value of an entry of `never`."""
    return any(entry.items() <= state.items() for entry in never)


def without_focus(items: list[dict], order: list[str], never: list[dict]) -> dict | None:
    """A possible state that shows items and focuses none, or None when there is no such state."""
    keys = conditions(items)
    for values in product((True, False), repeat=len(keys)):
        state = dict(zip(keys, values))
        if impossible(state, never):
            continue
        shown = {i["id"] for i in items
                 if all(state[k] == v for k, v in i.get("when", {}).items())}
        if shown and not shown & set(order):
            return state
    return None


def raw_edges(screen: dict) -> list[tuple[str, int, str]]:
    """Outgoing (target, presses, how) edges of one screen, "previous" not yet resolved."""
    out = []
    if isinstance(screen.get("auto_next"), str):
        out.append((screen["auto_next"], 0, "auto"))
    for item in screen.get("items", []):
        if isinstance(item.get("to"), str):
            out.append((item["to"], 1, item["id"]))
    if isinstance(screen.get("back"), str):
        out.append((screen["back"], 1, "back"))
    return out


def openers(by_id: dict) -> dict[str, set[str]]:
    """For each screen, the screens that open it (forward edges, not Back or "previous")."""
    found: dict[str, set[str]] = {sid: set() for sid in by_id}
    for sid, screen in by_id.items():
        for target, _, how in raw_edges(screen):
            if how != "back" and target in found:
                found[target].add(sid)
    return found


def make_edges(by_id: dict):
    parents = openers(by_id)

    def edges(sid: str, pop: bool = True) -> list[tuple[str, int, str]]:
        """With pop=False, "previous" is left out: a pop only returns to a screen already seen,
        so it never opens a new path from boot."""
        out = []
        for target, cost, how in raw_edges(by_id.get(sid, {})):
            if target == PREVIOUS:
                if pop:
                    out += [(p, cost, how) for p in sorted(parents.get(sid, ()))]
            else:
                out.append((target, cost, how))
        return out
    return edges


def shortest_presses(by_id: dict, edges, start: str, goal: str) -> tuple[int | None, list[str]]:
    """0-1 breadth-first search: automatic steps cost 0 presses, items and Back cost 1."""
    best = {start: 0}
    parent: dict[str, tuple[str, str]] = {}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for target, cost, how in edges(node, False):
            if target not in by_id:
                continue
            new = best[node] + cost
            if new < best.get(target, 1 << 30):
                best[target] = new
                parent[target] = (node, how)
                (queue.appendleft if cost == 0 else queue.append)(target)
    if goal not in best:
        return None, []
    path, node = [goal], goal
    while node in parent:
        node, how = parent[node]
        path.append(f"{node} [{how}]")
    return best[goal], list(reversed(path))


def reachable(by_id: dict, edges, start: str, pop: bool = True) -> set[str]:
    seen, queue = {start}, deque([start])
    while queue:
        for target, _, _ in edges(queue.popleft(), pop):
            if target in by_id and target not in seen:
                seen.add(target)
                queue.append(target)
    return seen


def can_reach(by_id: dict, edges, goals: list[str]) -> set[str]:
    """Screens from which any goal can be reached (one backward search, "previous" included)."""
    incoming: dict[str, set[str]] = {sid: set() for sid in by_id}
    for sid in by_id:
        for target, _, _ in edges(sid):
            if target in incoming:
                incoming[target].add(sid)
    seen, queue = set(goals), deque(goals)
    while queue:
        for source in incoming[queue.popleft()]:
            if source not in seen:
                seen.add(source)
                queue.append(source)
    return seen


def check(spec: dict, max_presses: int | None) -> tuple[list[str], list[str], dict]:
    problems: list[str] = []
    warnings: list[str] = []
    screens = spec["screens"]
    by_id = {s["id"]: s for s in screens}
    kinds = {s["id"]: s.get("kind", "other") for s in screens}
    platforms = {str(p).lower() for p in spec.get("platforms", [])}
    never = spec.get("never", [])
    edges = make_edges(by_id)

    for sid, kind in kinds.items():
        if kind not in KINDS:
            problems.append(f"screen '{sid}': unknown kind '{kind}' "
                            f"(use one of {', '.join(sorted(KINDS))})")
        for target, _, how in raw_edges(by_id[sid]):
            if target != PREVIOUS and target not in by_id:
                problems.append(f"screen '{sid}': '{how}' points to unknown screen '{target}'")

    boot = spec.get("boot")
    if boot not in by_id:
        problems.append(f"'boot' must name a screen; got {boot!r}")
    gameplay = spec.get("gameplay") or next((s for s, k in kinds.items() if k == "gameplay"),
                                            None)
    if gameplay not in by_id:
        problems.append("no gameplay screen: set 'gameplay' or add a screen of kind 'gameplay'")
    menus = [s for s, k in kinds.items() if k == "main_menu"]
    if not menus:
        problems.append("no main menu: add a screen of kind 'main_menu'")

    for sid, screen in by_id.items():
        kind = kinds[sid]
        items = screen.get("items", [])
        item_ids = [i["id"] for i in items]
        for dup in sorted({i for i in item_ids if item_ids.count(i) > 1}):
            problems.append(f"screen '{sid}': item id '{dup}' is used twice")
        if kind not in ROOT_KINDS and not isinstance(screen.get("back"), str):
            problems.append(f"screen '{sid}' ({kind}) has no back target: Back/B/Escape must "
                            "go one level up")
        if kind in AUTO_KINDS and not isinstance(screen.get("auto_next"), str):
            problems.append(f"screen '{sid}' ({kind}) has no 'auto_next': it never ends")
        if not edges(sid):
            problems.append(f"screen '{sid}' is a dead end: no item, back or auto_next leaves it")
        if items and kind != "gameplay":
            order = focus_order(screen)
            unknown = [i for i in order if i not in item_ids]
            if not order:
                problems.append(f"screen '{sid}' has items but no default_focus: a gamepad "
                                "player sees nothing selected")
            elif unknown:
                problems.append(f"screen '{sid}': default_focus '{unknown[0]}' is not one of its "
                                f"items ({', '.join(item_ids)})")
            elif (state := without_focus(items, order, never)) is not None:
                problems.append(f"screen '{sid}': with {json.dumps(state)} no item of "
                                "default_focus is shown; add one that is to the list")
        for item in items:
            if impossible(item.get("when", {}), never):
                problems.append(f"screen '{sid}': item '{item['id']}' is never shown: 'never' "
                                "rules out its 'when'")
            action = item.get("action")
            if action not in DESTRUCTIVE:
                continue
            if kind == "confirm":
                if item["id"] in focus_order(screen):
                    problems.append(f"confirm '{sid}' focuses its destructive item "
                                    f"'{item['id']}' by default; focus the safe choice")
                continue
            if kinds.get(item.get("to")) != "confirm":
                problems.append(f"screen '{sid}': item '{item['id']}' does '{action}' without "
                                "a confirm screen ('to' must name a screen of kind 'confirm')")
        if kind == "confirm" and not any(i.get("action") in DESTRUCTIVE for i in items):
            warnings.append(f"confirm '{sid}' has no item with a destructive action")
        if kind == "pause" and spec.get("online") and screen.get("pauses_world", False):
            problems.append(f"pause '{sid}' pauses the world in an online game; other players "
                            "keep playing, so open the menu over a running game")
        if kind == "main_menu":
            cont = next((i["id"] for i in items if i.get("action") == "continue"), None)
            if cont and focus_order(screen)[:1] != [cont]:
                warnings.append(f"main menu '{sid}': focus '{cont}' by default when a save "
                                "exists")
        for item in items:
            if item.get("action") == "quit" and platforms & {"ios", "ipados"}:
                warnings.append(f"screen '{sid}': a Quit item on iOS; Apple says to let the "
                                "user close the app (QA1561), remove it there")

    data: dict = {"screens": len(screens), "unreachable": [], "presses_to_gameplay": None,
                  "path_to_gameplay": [], "max_presses": None}
    if boot in by_id:
        seen = reachable(by_id, edges, boot, pop=False)
        data["unreachable"] = sorted(set(by_id) - seen)
        for sid in data["unreachable"]:
            problems.append(f"screen '{sid}' is not reachable from boot '{boot}'")
        if menus:
            to_menu = can_reach(by_id, edges, menus)
            for sid in sorted(seen - to_menu):
                problems.append(f"screen '{sid}' cannot lead back to the main menu: the player "
                                "is trapped")
        if gameplay in by_id:
            limit = max_presses if max_presses is not None else int(
                spec.get("max_presses_to_gameplay", DEFAULT_MAX_PRESSES))
            presses, path = shortest_presses(by_id, edges, boot, gameplay)
            data.update(presses_to_gameplay=presses, path_to_gameplay=path, max_presses=limit)
            if presses is None:
                problems.append(f"gameplay '{gameplay}' cannot be reached from boot")
            elif presses > limit:
                problems.append(f"gameplay takes {presses} presses from boot (limit {limit}): "
                                "add Continue or a quick start on the first menu")
    if not any(k == "pause" for k in kinds.values()):
        warnings.append("no pause screen")
    return problems, warnings, data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="menu flow spec (JSON)")
    parser.add_argument("--max-presses", type=int, default=None,
                        help="button presses allowed from boot to gameplay "
                             f"(default: the spec's value, else {DEFAULT_MAX_PRESSES})")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        spec = load(Path(args.path))
        problems, warnings, data = check(spec, args.max_presses)
    except (InputError, ValueError, TypeError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    presses = data["presses_to_gameplay"]
    summary = (f"Menu flow passes: {data['screens']} screens, gameplay in {presses} press(es)."
               if ok else f"{len(problems)} menu-flow problem(s).")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2, ensure_ascii=False))
    else:
        print(summary)
        if data["path_to_gameplay"]:
            print("  path: " + " -> ".join(data["path_to_gameplay"]))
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
