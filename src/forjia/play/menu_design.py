"""The menu flow and the menu input files, read and checked: screens, items, focus and states."""

from __future__ import annotations

import json
from pathlib import Path

from forjia.envelope import BadInput

MENUS = "docs/menu-flow.json"
INPUT = "docs/qa/menu-input.json"
AUTO_KINDS = {"boot", "splash", "legal", "loading"}
DEVICES = ("pc", "mobile")
KEYS = ("accept", "back", "next", "previous")
SECTIONS = {"start", "controls", "screens", "events", "states", "items", "captures"}


class ByHand(Exception):
    """The route cannot be worked out; the message says what is missing."""


def read(path: str | Path, what: str, hint: str) -> dict:
    file = Path(path)
    if not file.is_file():
        raise BadInput(f"{what} not found: {file}.", next=hint)
    try:
        value = json.loads(file.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError) as exc:
        raise BadInput(f"{file} is not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise BadInput(f"{file} must be a JSON object.")
    return value


def objects_in(value) -> dict[str, dict]:
    return value if isinstance(value, dict) and \
        all(isinstance(v, dict) for v in value.values()) else {}


def input_problems(spec: dict, flow: Flow) -> list[str]:
    """What is wrong in menu-input.json, before any route is made from it."""
    found = [f"unknown key '{k}'; use {', '.join(sorted(SECTIONS))}"
             for k in spec if k not in SECTIONS]
    if not isinstance(spec.get("start"), str) or not spec["start"]:
        found.append("start is required: the main scene, map or page of the game")
    controls = objects_in(spec.get("controls"))
    if not controls or set(controls) - set(DEVICES):
        found.append(f"controls: one object per device, of {' and '.join(DEVICES)}")
    for device, names in controls.items():
        lacks = [k for k in KEYS if not isinstance(names.get(k), str)]
        if lacks and not (device == "mobile" and "accept" in lacks):  # a phone taps its items
            found.append(f"controls.{device}: {', '.join(lacks)} missing")
    for name in ("screens", "events", "items", "captures"):
        if name in spec and spec[name] != objects_in(spec[name]):
            found.append(f"{name} must be an object of objects")
    known = {f"{sid}.{item['id']}" for sid in flow.screens for item in flow.items(sid)}
    for name in ("events", "items"):
        found += [f"{name}: '{key}' is not an item of the menu flow"
                  for key in objects_in(spec.get(name)) if key not in known]
    found += [f"screens: '{sid}' is not a screen of the menu flow"
              for sid in objects_in(spec.get("screens")) if sid not in flow.screens]
    states = spec.get("states", [])
    if not isinstance(states, list) or not all(
            isinstance(s, dict) and isinstance(s.get("when"), dict) and s["when"]
            for s in states):
        found.append('states must be a list of {"when": {"<state key>": true}, "steps": [...]}')
    elif any(s.get("screen") not in (None, *flow.screens) for s in states):
        found.append("states: 'screen' must be a screen of the menu flow")
    return found


class Flow:
    """docs/menu-flow.json, read the way a player goes through it."""

    def __init__(self, spec: dict):
        screens = spec.get("screens")
        if not isinstance(screens, list) or not screens or not all(
                isinstance(s, dict) and isinstance(s.get("id"), str) for s in screens):
            raise BadInput(f"{MENUS} has no valid 'screens' list.",
                           next="check_menu_flow.py docs/menu-flow.json (menu-system)")
        self.screens: dict[str, dict] = {s["id"]: s for s in screens}
        boot = spec.get("boot")
        self.boot = boot if boot in self.screens else screens[0]["id"]

    def kind(self, sid: str) -> str:
        return str(self.screens[sid].get("kind", "other"))

    def items(self, sid: str) -> list[dict]:
        items = self.screens[sid].get("items")
        return [i for i in items if isinstance(i, dict) and isinstance(i.get("id"), str)] \
            if isinstance(items, list) else []

    def item(self, sid: str, iid: str) -> dict:
        for item in self.items(sid):
            if item["id"] == iid:
                return item
        raise ByHand(f"{sid} has no item {iid} in the menu flow")

    def shown(self, sid: str, state: dict) -> list[dict]:
        """The items on the screen in this state; a key the state does not name is false."""
        return [i for i in self.items(sid)
                if all(state.get(k, False) == v for k, v in (i.get("when") or {}).items())]

    def focus(self, sid: str, state: dict) -> str | None:
        order = self.screens[sid].get("default_focus")
        shown = {i["id"] for i in self.shown(sid, state)}
        for name in order if isinstance(order, list) else [order]:
            if name in shown:
                return name
        return None

    def rest(self, sid: str) -> str:
        """Where the player ends up: past the screens that go on by themselves."""
        seen = set()
        while self.kind(sid) in AUTO_KINDS and self.screens[sid].get("auto_next") in self.screens:
            if sid in seen:
                raise ByHand(f"{sid} goes on to itself")
            seen.add(sid)
            sid = self.screens[sid]["auto_next"]
        return sid


def load(menus: str = MENUS, spec: str = INPUT) -> tuple[Flow, dict]:
    flow = Flow(read(menus, "Menu flow", "Write it with menu-system"))
    data = read(spec, "Menu input", "Copy menu-input.json from the assets of the feature-qa "
                "skill and fill it in")
    found = input_problems(data, flow)
    if found:
        raise BadInput(f"{spec}: {found[0]}.", {"problems": found})
    return flow, data
