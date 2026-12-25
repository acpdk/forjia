"""Bot routes through the menus, worked out from docs/menu-flow.json.

The menu flow already says which screens there are, what each item opens, where the focus starts
and where Back goes. What it cannot say is which controls the game uses and how play reaches a
screen that no button opens (losing, a level end). The game writes that once, in
docs/qa/menu-input.json (feature-qa, references/menu-input.md):

{
  "start": "<main scene or page>",
  "controls": {"pc": {"accept": "...", "back": "...", "next": "...", "previous": "..."}},
  "screens": {"<screen>": {"next": "...", "previous": "...", "presses": {"<item>": ["..."]}}},
  "events": {"<gameplay screen>.<item>": {"start": "...", "steps": [...], "timeout_s": 30}},
  "states": [{"when": {"<key>": true}, "start": "...", "steps": [...], "screen": "..."}],
  "items": {"<screen>.<item>": {"steps": [...], "before": {}, "after": {}, "keep": {}}},
  "captures": {"<screen of docs/platform.json>": {"on": "<screen>", "steps": [...]}}
}

Every expectation comes from the menu flow or from that file, never from what the game does now:
a route that fails has found a button that does not do what the design says. A case this module
cannot derive raises ByHand with what is missing, so it is written by hand and never skipped in
silence.
"""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass, field, replace
from pathlib import Path

from forjia.envelope import BadInput
from forjia.play.route import BACK, TOUCH, control_names, held_controls

MENUS = "docs/menu-flow.json"
INPUT = "docs/qa/menu-input.json"
AUTO_KINDS = {"boot", "splash", "legal", "loading"}
# As DESTRUCTIVE in feature-qa's qa_cases.py: a path to another screen never goes through one.
DESTRUCTIVE = {"quit", "quit_to_menu", "overwrite_save", "delete_save", "discard_changes",
               "reset_settings", "new_game_overwrite", "abandon_run"}
QUIT = "app.quit_requested"
DEVICES = ("pc", "mobile")
INPUT_OPS = ("press", "hold", "sequence", "smooth", "response", "go", "talk")
KEYS = ("accept", "back", "next", "previous")
SECTIONS = {"start", "controls", "screens", "events", "states", "items", "captures"}
OPEN_S = 10       # for a screen to open (common practice)
EVENT_S = 30      # for a gameplay event to open its screen, unless it says otherwise
ROUTE_S = 60      # for the menus of a route, on top of its events
DEATHS = 3        # a route may lose on purpose to see what follows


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


def _objects(value) -> dict[str, dict]:
    return value if isinstance(value, dict) and \
        all(isinstance(v, dict) for v in value.values()) else {}


def input_problems(spec: dict, flow: Flow) -> list[str]:
    """What is wrong in menu-input.json, before any route is made from it."""
    found = [f"unknown key '{k}'; use {', '.join(sorted(SECTIONS))}"
             for k in spec if k not in SECTIONS]
    if not isinstance(spec.get("start"), str) or not spec["start"]:
        found.append("start is required: the main scene, map or page of the game")
    controls = _objects(spec.get("controls"))
    if not controls or set(controls) - set(DEVICES):
        found.append(f"controls: one object per device, of {' and '.join(DEVICES)}")
    for device, names in controls.items():
        lacks = [k for k in KEYS if not isinstance(names.get(k), str)]
        if lacks and not (device == "mobile" and "accept" in lacks):  # a phone taps its items
            found.append(f"controls.{device}: {', '.join(lacks)} missing")
    for name in ("screens", "events", "items", "captures"):
        if name in spec and spec[name] != _objects(spec[name]):
            found.append(f"{name} must be an object of objects")
    known = {f"{sid}.{item['id']}" for sid in flow.screens for item in flow.items(sid)}
    for name in ("events", "items"):
        found += [f"{name}: '{key}' is not an item of the menu flow"
                  for key in _objects(spec.get(name)) if key not in known]
    found += [f"screens: '{sid}' is not a screen of the menu flow"
              for sid in _objects(spec.get("screens")) if sid not in flow.screens]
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


@dataclass
class Trail:
    """A route in the making: the steps so far and where they leave the player."""

    start: str
    state: dict
    screen: str = ""
    focus: str | None = None
    steps: list = field(default_factory=list)
    parents: list = field(default_factory=list)  # (screen, the item that opened the next one)
    timeout: float = ROUTE_S
    last: list = field(default_factory=list)     # the steps that opened the screen on top
    events: bool = False

    def copy(self) -> Trail:
        return replace(self, steps=list(self.steps), parents=list(self.parents))


class Routes:
    """Works out routes for one device from the menu flow and menu-input.json."""

    def __init__(self, flow: Flow, spec: dict, device: str = "pc"):
        self.flow, self.spec, self.device = flow, spec, device
        controls = _objects(spec.get("controls"))
        self.controls = dict(controls.get(device) or {})
        self.touch = device == "mobile" and "accept" not in self.controls
        if not self.controls and not self.touch:
            raise BadInput(f"menu-input.json has no controls for '{device}'.")
        if self.touch:
            self.controls.setdefault("back", BACK)
        self.events = _objects(spec.get("events"))
        self.effects = _objects(spec.get("items"))
        self.states = spec.get("states") or []

    # -- presses ----------------------------------------------------------------------------

    def steps_of(self, entry: dict, where: str) -> list:
        steps = entry.get("steps", [])
        if isinstance(steps, dict):  # one list per device
            if self.device not in steps:
                raise ByHand(f"{where} has no steps for {self.device} in menu-input.json")
            steps = steps[self.device]
        if not isinstance(steps, list) or not all(isinstance(s, dict) for s in steps):
            raise BadInput(f"menu-input.json: the steps of {where} must be a list of route steps.")
        pressed = [i for i, s in enumerate(steps) if any(op in s for op in INPUT_OPS)]
        if entry.get("start") and pressed and not any(
                "wait" in s or "expect" in s for s in steps[:pressed[0]]):
            raise BadInput(f"menu-input.json: {where} has a start of its own, so its steps must "
                           "begin with a 'wait' for what that start shows.")
        return list(steps)

    def _goto(self, trail: Trail, iid: str) -> list:
        """Move the focus to an item, one press per item, and see it get there."""
        if self.touch or trail.focus == iid:
            return []
        own = _objects(self.spec.get("screens")).get(trail.screen, {})
        presses = own.get("presses")
        if isinstance(presses, dict) and iid in presses:
            if trail.focus != self.flow.focus(trail.screen, trail.state):
                raise ByHand(f"the presses to {iid} start at the default focus of {trail.screen}")
            moves = list(presses[iid])
        else:
            order = [i["id"] for i in self.flow.shown(trail.screen, trail.state)]
            if trail.focus not in order or iid not in order:
                raise ByHand(f"{trail.screen}: no focus to move from, or {iid} is not shown "
                             f"with {json.dumps(trail.state)}")
            steps = order.index(iid) - order.index(trail.focus)
            key = "next" if steps > 0 else "previous"
            moves = [own.get(key, self.controls[key])] * abs(steps)
        return [*({"press": m} for m in moves), {"expect": {"ui.focus": iid}}]

    def _accept(self, iid: str) -> list:
        return [{"press": TOUCH + iid if self.touch else self.controls["accept"]}]

    def _arrival(self, sid: str, state: dict, focus: str | None = None) -> dict:
        """What the player sees when a screen opens."""
        seen: dict = {"ui.screen": sid}
        focus = focus or self.flow.focus(sid, state)
        if focus and not self.touch and self.flow.kind(sid) != "gameplay":
            seen["ui.focus"] = focus
        if self.flow.screens[sid].get("pauses_world") is True:
            seen["game.paused"] = True
        return seen

    # -- walking the menus --------------------------------------------------------------------

    def _boot(self) -> Trail:
        sid = self.flow.rest(self.flow.boot)
        return Trail(self.spec["start"], {}, sid, self.flow.focus(sid, {}),
                     [{"wait": self._arrival(sid, {}), "timeout_s": OPEN_S * 2}])

    def _in_state(self, entry: dict) -> Trail:
        """The trail of a `states` entry: played until the game is in that state."""
        state = dict(entry["when"])
        trail = self._boot()
        sid = entry.get("screen") or trail.screen
        limit = entry.get("timeout_s", EVENT_S)
        first = [] if entry.get("start") else trail.steps
        steps = [*first, *self.steps_of(entry, f"the state {json.dumps(state)}"),
                 {"wait": {**self._arrival(sid, state), **state}, "timeout_s": limit}]
        return Trail(entry.get("start") or trail.start, state, sid, self.flow.focus(sid, state),
                     steps, timeout=ROUTE_S + limit, events=True)

    def _edges(self, trail: Trail) -> list[tuple[str, dict]]:
        """The items that open another screen without undoing anything."""
        sid, found = trail.screen, []
        for item in self.flow.shown(sid, trail.state):
            to = item.get("to")
            if to not in self.flow.screens:
                continue
            if self.flow.kind(sid) == "gameplay":
                event = self.events.get(f"{sid}.{item['id']}")
                if event is None or event.get("start"):
                    continue
            elif self.flow.kind(sid) == "confirm" or (item.get("action") in DESTRUCTIVE
                                                      and self.flow.kind(to) != "confirm"):
                continue
            found.append((self.flow.rest(to), item))
        return found

    def open(self, trail: Trail, item: dict) -> Trail:
        """The trail after the item: pressed in a menu, caused by playing in gameplay."""
        sid, new = trail.screen, trail.copy()
        if self.flow.kind(sid) == "gameplay":
            key = f"{sid}.{item['id']}"
            if key not in self.events:
                raise ByHand(f"add how play causes it to 'events' in menu-input.json: {key}")
            limit = self.events[key].get("timeout_s", EVENT_S)
            steps, new.events = self.steps_of(self.events[key], key), True
            new.timeout += limit
        else:
            limit = OPEN_S
            new.steps += self._goto(trail, item["id"])
            steps = self._accept(item["id"])
        to = self.flow.rest(item["to"])
        steps = [*steps, {"wait": self._arrival(to, trail.state), "timeout_s": limit}]
        new.steps += steps
        new.last = steps
        new.parents.append((sid, item["id"]))
        new.screen, new.focus = to, self.flow.focus(to, trail.state)
        return new

    def _seeds(self, state: dict) -> list[Trail]:
        """Where a route may begin: the first screen, then the states and events that need it."""
        seeds = [] if any(state.values()) else [self._boot()]
        for entry in self.states:
            if state.items() <= entry["when"].items():
                seeds.append(self._in_state(entry))
        return seeds

    def _event_starts(self, state: dict) -> list[Trail]:
        """Gameplay events with a start of their own: a page or scene where they come soon."""
        found = []
        for key, event in self.events.items():
            if not event.get("start") or any(state.values()):
                continue
            sid = next(s for s in self.flow.screens
                       if any(key == f"{s}.{i['id']}" for i in self.flow.items(s)))
            iid = key[len(sid) + 1:]
            to = self.flow.rest(self.flow.item(sid, iid)["to"])
            limit = event.get("timeout_s", EVENT_S)
            found.append(Trail(event["start"], {}, to, self.flow.focus(to, {}),
                               [*self.steps_of(event, key),
                                {"wait": self._arrival(to, {}), "timeout_s": limit}],
                               [(sid, iid)], ROUTE_S + limit, events=True))
        return found

    def reach(self, target: str, state: dict | None = None) -> Trail:
        """The shortest trail to a screen with the game in this state."""
        if target not in self.flow.screens:
            raise ByHand(f"{target} is not a screen of the menu flow")
        state = state or {}
        for seeds in (*([s] for s in self._seeds(state)), self._event_starts(state)):
            queue, seen = deque(seeds), {s.screen for s in seeds}
            while queue:
                trail = queue.popleft()
                if trail.screen == target:
                    if state:
                        trail.steps.append({"expect": dict(state)})
                    return trail
                for to, item in self._edges(trail):
                    if to in seen:
                        continue
                    seen.add(to)
                    queue.append(self.open(trail, item))
        raise ByHand(self._missing(target, state))

    def _missing(self, target: str, state: dict) -> str:
        if any(state.values()) and not any(state.items() <= s["when"].items()
                                           for s in self.states):
            return f"add how play reaches {json.dumps(state)} to 'states' in menu-input.json"
        opens = [f"{sid}.{i['id']}" for sid in self.flow.screens for i in self.flow.items(sid)
                 if self.flow.kind(sid) == "gameplay" and i.get("to") in self.flow.screens
                 and f"{sid}.{i['id']}" not in self.events]
        return f"no path of buttons leads to {target}" + (
            f"; add how play causes it to 'events' in menu-input.json: {', '.join(opens)}"
            if opens else "; look for an item that needs a state, and add it to 'states'")

    # -- going back ---------------------------------------------------------------------------

    def _returned(self, trail: Trail) -> tuple[str, str | None]:
        """The screen under the top one and the item that opened it, which has the focus again."""
        if not trail.parents:
            raise ByHand(f"nothing opened {trail.screen} in this route, so 'previous' is unknown")
        sid, iid = trail.parents[-1]
        return sid, None if self.flow.kind(sid) == "gameplay" else iid

    def _leaves_to(self, trail: Trail, target: str) -> tuple[str, dict]:
        """The screen that `target` names from here and what the player sees on it."""
        if target == "previous" or (trail.parents and target == trail.parents[-1][0]):
            sid, focus = self._returned(trail)
            seen = self._arrival(sid, trail.state, focus)
        elif target in self.flow.screens:
            sid = self.flow.rest(target)
            seen = self._arrival(sid, trail.state)
        else:
            raise ByHand(f"{target} is not a screen of the menu flow")
        if self.flow.kind(sid) == "gameplay" and \
                self.flow.screens[trail.screen].get("pauses_world") is True:
            seen["game.paused"] = False
        return sid, seen

    def _finish(self, trail: Trail, sid: str, seen: dict) -> Trail:
        """End on a state that differs from the first one seen: leaving a screen and landing where
        the route began proves little by itself, so the route goes on from there."""
        first = trail.steps[0].get("wait") or trail.steps[0].get("expect") or {}
        if any(first.get(k, v) != v for k, v in seen.items()):
            return trail
        if trail.last and trail.parents and sid == trail.parents[-1][0]:
            trail.steps += trail.last  # back where the screen was opened: open it again
            return trail
        here = replace(trail.copy(), screen=sid, focus=seen.get("ui.focus"), parents=[])
        walk = self._walk(here) if "ui.focus" in first and not self.touch else []
        if walk:
            trail.steps += walk[:2]
            return trail
        for to, item in self._edges(here):
            if to != sid:
                return self.open(here, item)
        raise ByHand("the state at the end is the one at the start: add an 'after' for it to "
                     "'items' in menu-input.json")

    # -- the cases ------------------------------------------------------------------------------

    def screen_case(self, case: dict) -> Trail:
        sid = case["screen"]
        if self.flow.kind(sid) in AUTO_KINDS:
            return self._auto_case(sid)
        trail = self.reach(sid, case.get("state"))
        if not self.touch and case.get("focus") and trail.focus != case["focus"]:
            raise ByHand(f"the state of the case gives the focus to {trail.focus}, not to "
                         f"{case['focus']}")
        walk = [] if self.touch else self._walk(trail)
        trail.steps += walk
        back = self.flow.screens[sid].get("back")
        if back == "previous" or back in self.flow.screens:
            to, seen = self._leaves_to(trail, back)
            trail.steps += [{"press": self.controls["back"]},
                            {"wait": seen, "timeout_s": OPEN_S}]
            return self._finish(trail, to, seen)
        if walk:
            return trail
        for to, item in self._edges(trail):
            if to != sid:
                return self.open(trail, item)
        raise ByHand(f"{sid} has no way back and no second item: nothing to press")

    def _walk(self, trail: Trail) -> list:
        """Every item shown gets the focus, ending on another one than the default."""
        own = _objects(self.spec.get("screens")).get(trail.screen, {})
        order = [i["id"] for i in self.flow.shown(trail.screen, trail.state)]
        if len(order) < 2 or trail.focus not in order or own.get("presses"):
            return []
        at = order.index(trail.focus)
        down = [("next", i) for i in order]
        up = [("previous", i) for i in reversed(order)]
        moves = [*up[len(order) - at:], *down[1:]] if at < len(order) - 1 else up[1:]
        return [step for key, iid in moves for step in
                ({"press": own.get(key, self.controls[key])},
                 {"expect": {"ui.screen": trail.screen, "ui.focus": iid}})]

    def _auto_case(self, sid: str) -> Trail:
        chain, at = [], self.flow.boot
        while at in self.flow.screens and at not in chain and self.flow.kind(at) in AUTO_KINDS:
            chain.append(at)
            at = self.flow.screens[at].get("auto_next")
        if sid not in chain or self.flow.kind(sid) == "loading" or self.touch:
            raise ByHand(f"{sid} may pass before the bot can press anything")
        rest = self.flow.rest(sid)
        seen = self._arrival(rest, {})
        return Trail(self.spec["start"], {}, rest, None, [
            {"wait": {"ui.screen": sid}, "timeout_s": OPEN_S * 2}, *self._accept(sid),
            {"wait": seen, "timeout_s": OPEN_S * 2}])

    def item_case(self, sid: str, iid: str, state: dict | None) -> Trail:
        item, key = self.flow.item(sid, iid), f"{sid}.{iid}"
        effect = self.effects.get(key, {})
        before, after = effect.get("before") or {}, effect.get("after") or {}
        if self.flow.kind(sid) == "gameplay":
            return self._event_case(sid, item, before, after)
        in_confirm = self.flow.kind(sid) == "confirm" and item.get("action") in DESTRUCTIVE
        if in_confirm and item["action"] == "quit":
            before, after = {QUIT: False, **before}, {QUIT: True, **after}
        to = item.get("to")
        if not after and (to is None or item.get("action") == "continue"
                          or (in_confirm and item["action"] != "quit_to_menu")):
            raise ByHand(f"add what it changes to 'items' in menu-input.json: {key}")
        trail = self.reach(sid, state)
        if before:
            trail.steps.append({"expect": before})
        trail.steps += self._goto(trail, iid)
        steps = self.steps_of(effect, key) or self._accept(iid)
        lands, seen = self._leaves_to(trail, to) if to is not None else \
            (sid, self._arrival(sid, trail.state, iid))
        trail.steps += [*steps, {"wait": {**seen, **after}, "timeout_s": OPEN_S}]
        if to is None:
            return trail
        return self._finish(trail, lands, {**seen, **after})

    def _event_case(self, sid: str, item: dict, before: dict, after: dict) -> Trail:
        key = f"{sid}.{item['id']}"
        if key not in self.events:
            raise ByHand(f"add how play causes it to 'events' in menu-input.json: {key}")
        event = self.events[key]
        trail = Trail(event["start"], {}, sid) if event.get("start") else self.reach(sid)
        if before:
            trail.steps.append({"expect": before})
        if item.get("to") in self.flow.screens:
            trail = self.open(trail, item)
        elif after:
            trail.steps += self.steps_of(event, key)
        else:
            raise ByHand(f"add what it changes to 'items' in menu-input.json: {key}")
        if not any(op in s for s in trail.steps for op in INPUT_OPS):
            raise ByHand("it comes by itself after its start and the route would press nothing")
        if after:
            trail.steps.append({"wait": after, "timeout_s": OPEN_S})
        return trail

    def undo_case(self, sid: str, iid: str, state: dict | None) -> Trail:
        """Open the confirm twice, leave it by its cancel item and by Back: nothing changed."""
        item, key = self.flow.item(sid, iid), f"{sid}.{iid}"
        keep = self.effects.get(key, {}).get("keep") or \
            ({QUIT: False} if item.get("action") == "quit" else {})
        if not keep:
            raise ByHand(f"add the state it must leave as it is ('keep') to 'items' in "
                         f"menu-input.json: {key}")
        trail = self.reach(sid, state)
        trail.steps.append({"expect": keep})
        opened = self.open(trail, item)
        cancel = next((i for i in self.flow.shown(opened.screen, trail.state)
                       if i.get("to") in ("previous", sid)
                       and i.get("action") not in DESTRUCTIVE), None)
        _, seen = self._leaves_to(opened, "previous")
        closed = {"wait": {**seen, **keep}, "timeout_s": OPEN_S}
        if cancel:
            opened.steps += [*self._goto(opened, cancel["id"]), *self._accept(cancel["id"]),
                             closed, *opened.last]
        opened.steps += [{"press": self.controls["back"]}, closed]
        return opened

    def case(self, case: dict) -> dict:
        """The route of a case of docs/qa/test-plan.json (kinds screen, item and undo)."""
        kind = case.get("kind")
        if kind == "screen":
            trail = self.screen_case(case)
        else:
            sid, iid = _item_of(case, self.flow)
            make = self.item_case if kind == "item" else self.undo_case
            trail = make(sid, iid, case.get("state"))
        return self.route(f"qa.{case['id']}", trail)

    def route(self, level: str, trail: Trail) -> dict:
        used = [n for step in trail.steps for n in _pressed(step)]
        controls = {k: v for k, v in self.controls.items()
                    if k in ("move", "interact") or control_names({k: v}) & set(used)}
        known = control_names(controls)
        for name in dict.fromkeys(used):
            if name not in known:
                controls[name.replace(":", "_")] = name
        goal = next(s["wait"] for s in reversed(trail.steps) if "wait" in s)
        if "wait" not in trail.steps[-1]:  # a walk over the items ends on an expect
            goal = trail.steps[-1].get("expect", goal)
        return {"level": level, "start": trail.start, "controls": controls, "goal": goal,
                "goal_at": "end", "timeout_s": trail.timeout,
                **({"allow_deaths": DEATHS} if trail.events else {}), "steps": trail.steps}


def _pressed(step: dict) -> list[str]:
    """The controls a step presses."""
    if isinstance(step.get("press"), str):
        return [step["press"]]
    parts = [step[op] for op in ("hold", "smooth", "response") if isinstance(step.get(op), list)]
    parts += step["sequence"] if isinstance(step.get("sequence"), list) else []
    return [n for part in parts if isinstance(part, list) and part
            for n in held_controls(part[0])]


def _item_of(case: dict, flow: Flow) -> tuple[str, str]:
    """The screen and item of an item or undo case, from its `source`."""
    name = str(case.get("source", "")).partition("#")[2]
    for sid in flow.screens:
        for item in flow.items(sid):
            if name == f"{sid}.{item['id']}":
                return sid, item["id"]
    raise ByHand(f"{name or 'its source'} is not in the menu flow: write the plan again")


def load(menus: str = MENUS, spec: str = INPUT) -> tuple[Flow, dict]:
    flow = Flow(read(menus, "Menu flow", "Write it with menu-system"))
    data = read(spec, "Menu input", "Copy menu-input.json from the assets of the feature-qa "
                "skill and fill it in")
    found = input_problems(data, flow)
    if found:
        raise BadInput(f"{spec}: {found[0]}.", {"problems": found})
    return flow, data
