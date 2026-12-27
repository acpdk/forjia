"""Play routes: what the bot does in a level, as data. `forjia play validate` checks them.

A route names the level, how to start it, the controls it may press, the goal state and the
steps. It can only press the game's own controls and read the state the game reports: there
is no step that sets state, teleports or runs a command, so a route that finishes a level
proves a player can.

{
  "level": "level-01",
  "start": "res://levels/level_01.tscn",
  "policy": "scripted",
  "controls": {"move": ["move_left", "move_right", "move_up", "move_down"],
               "interact": "interact", "jump": "jump"},
  "goal": {"level.complete": true},
  "timeout_s": 300, "stuck_s": 8, "reach": 1.5,
  "steps": [{"go": "npc:keeper"}, {"talk": "npc:keeper"}, {"capture": "after-keeper"},
            {"wait": {"quest.lamp": "lit"}, "timeout_s": 30}, {"go": "exit:door"}]
}

In a browser game a control may also be `touch:<target id>`: a finger (the mouse on a PC) held
at that target's place on the screen. Two of them in a row in a `sequence` are a drag.
`phone:back` is the Back of the phone itself.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from forjia.envelope import BadInput

POLICIES = ("scripted", "explore", "random", "single", "greedy", "rote", "fail-first")
# These press what the game advises (`bot.greedy`, `bot.fail`), so they need no move controls.
ADVISED = ("greedy", "rote", "fail-first")
STEP_OPS = ("go", "talk", "press", "hold", "sequence", "smooth", "response",
            "wait", "expect", "capture", "explore")
TOP_KEYS = {"level", "start", "policy", "controls", "goal", "goal_at", "timeout_s", "stuck_s",
            "reach", "steps", "seed", "action", "frames_per_tick", "fps", "notes", "allow_deaths",
            "sound", "profile", "resolution", "expected_errors", "generated", "opening", "slips"}
# "any": the run wins the first tick the goal holds (levels). "end": the goal is checked only
# after every step passed, so a test case cannot win before its checks ran (feature-qa).
GOAL_AT = ("any", "end")
# Steps that walk the player; a route without them may leave out controls.move (a menu test).
WALK_OPS = ("go", "talk", "explore")
FORBIDDEN = {"set", "teleport", "warp", "cheat", "command", "console", "eval", "exec", "call",
             "spawn", "give", "god", "noclip", "kill", "load_checkpoint"}
TARGET_RE = re.compile(r"^[A-Za-z0-9_.:-]+\*?$")
TOUCH = "touch:"
TOUCH_RE = re.compile(r"^touch:[A-Za-z0-9_.:-]+$")
PHONE = "phone:"
BACK = "phone:back"  # the phone's Back button or gesture
CASE = "qa."  # level of a feature-qa test case
MAX_EXPECTED = 5
MIN_EXPECTED = 8
# An expected error hides every line that holds it, so its text must be this failure's alone. These
# start any error: severities, the source that logged it, the class of the exception, the server.
ERROR_START = re.compile(
    r"^[\W_]*(?:(?:(?:script|user|shader|parse|fatal|uncaught|unhandled|in promise|promise|"
    r"rejection|critical|assertion failed|warning|page|console|https?://[^/\s]*|log\w*:|[\w.]*(?:error|"
    r"exception))(?![\w.]))[\W_]*)*", re.IGNORECASE)
# What a browser or an engine says of any fault of a kind; a part of one of these names no failure.
ANY_ERROR = (
    "error: console: page: uncaught (in promise) typeerror: failed to fetch",
    "failed to load resource: the server responded with a status of 404 (not found) http",
    "failed to load resource: the server responded with a status of 500 (internal server error)",
    "failed to load resource: net::err_file_not_found", "failed to load resource: net::err_failed",
    "failed to load resource: net::err_connection_refused",
    "networkerror when attempting to fetch resource",
    "cannot read properties of undefined (reading '", "cannot read properties of null (reading '",
    "cannot set properties of undefined (setting '", "cannot set properties of null (setting '",
    "undefined is not an object", "undefined is not a function", "assignment to constant variable",
    "object reference not set to an instance of an object",
    "invalid call. nonexistent function '", "invalid access to property or key '",
    "maximum call stack size exceeded")
PROFILES = ("pc", "mobile")
RESOLUTION_RE = r"[1-9][0-9]{2,4}x[1-9][0-9]{2,4}"  # as in game.schema.json
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
DEFAULTS = {"policy": "scripted", "timeout_s": 300.0, "stuck_s": 8.0, "reach": 1.5, "seed": 1,
            "frames_per_tick": 6, "fps": 60, "allow_deaths": 0, "goal_at": "any", "slips": 0.1}
RESPONSE_FRAMES = 3  # frames of the game from a press to its first change (common practice)
MAX_RESPONSE_FRAMES = 60
GAME_LEVEL = "game"  # the title-to-ending route
MAX_TIMEOUT_S = 6 * 3600


def _number(value, low: float, high: float) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and low <= value <= high


def _flat(value) -> bool:
    return isinstance(value, dict) and bool(value) and all(
        isinstance(k, str) and isinstance(v, str | int | float | bool) for k, v in value.items())


def _position(value) -> bool:
    return isinstance(value, list) and len(value) in (2, 3) and \
        all(_number(n, -1e9, 1e9) for n in value)


def _target(value) -> bool:
    return (isinstance(value, str) and bool(TARGET_RE.match(value))) or _position(value)


def control_names(controls: dict) -> set[str]:
    names: set[str] = set()
    for value in controls.values():
        if isinstance(value, str):
            names.add(value)
        elif isinstance(value, list):
            names.update(v for v in value if isinstance(v, str))
        elif isinstance(value, dict) and isinstance(value.get("axis"), str):
            names.add(value["axis"])
    return names


def held_controls(value) -> list[str]:
    """The controls a `hold` step presses together: one name or a list of names."""
    names = value if isinstance(value, list) else [value]
    return names if all(isinstance(n, str) for n in names) else []


def touch_controls(names) -> list[str]:
    return [n for n in names if isinstance(n, str) and n.startswith(TOUCH)]


def _two_touches(op: str, arg) -> bool:
    parts = arg if op == "sequence" else [arg]
    return isinstance(parts, list) and any(
        isinstance(p, list) and p and len(set(touch_controls(held_controls(p[0])))) > 1
        for p in parts)


def _hold_ok(value, names: set[str], *, empty: bool = False) -> bool:
    """[controls, seconds]: the controls are the route's; `empty` lets go of everything."""
    if not (isinstance(value, list) and len(value) == 2 and _number(value[1], 0.01, 600)):
        return False
    held = held_controls(value[0])
    return set(held) <= names and (bool(held) or (empty and value[0] == []))


def _response_ok(arg, names: set[str]) -> bool:
    """[controls, state key] or [controls, state key, most frames]."""
    if not (isinstance(arg, list) and len(arg) in (2, 3) and isinstance(arg[1], str) and arg[1]):
        return False
    held = held_controls(arg[0])
    limit = arg[2] if len(arg) == 3 else RESPONSE_FRAMES
    return bool(held) and set(held) <= names and isinstance(limit, int) \
        and _number(limit, 1, MAX_RESPONSE_FRAMES)


def _controls_problems(controls, walks: bool) -> list[str]:
    if not isinstance(controls, dict) or not controls:
        return ["controls: give at least the move controls, e.g. "
                '{"move": ["move_left", "move_right", "move_up", "move_down"]}']
    problems = []
    move = controls.get("move")
    if move is None:
        if walks:
            problems.append("controls.move is missing: the bot needs to walk")
    elif isinstance(move, list):
        if not 2 <= len(move) <= 6 or not all(isinstance(m, str) and m for m in move):
            problems.append("controls.move: a list of 2 to 6 action names")
    elif not (isinstance(move, dict) and isinstance(move.get("axis"), str)):
        problems.append('controls.move: a list of actions or {"axis": "<2D axis action>"}')
    for key, value in controls.items():
        if key == "move":
            continue
        if not isinstance(value, str) or not value:
            problems.append(f"controls.{key}: one action name")
    for name in sorted(touch_controls(control_names(controls))):
        if not TOUCH_RE.match(name):
            problems.append(f"controls: '{name}' must be touch:<target id>, an id of letters, "
                            "digits and _ . : -")
    problems += [f"controls: '{name}' is not known; the phone has {BACK}"
                 for name in sorted(control_names(controls)) if name.startswith(PHONE)
                 and name != BACK]
    if isinstance(move, dict) and touch_controls([move.get("axis")]):
        problems.append("controls.move: an axis cannot be a touch control; give a list")
    return problems


def _step_problems(index: int, step, controls: dict) -> list[str]:
    where = f"step {index + 1}"
    if not isinstance(step, dict) or not step:
        return [f"{where}: an object with one operation"]
    ops = [k for k in step if k not in ("timeout_s", "reach", "note")]
    if len(ops) != 1:
        return [f"{where}: exactly one operation, got {ops or 'none'}"]
    op, arg = ops[0], step[ops[0]]
    if op.lower() in FORBIDDEN:
        return [f"{where}: '{op}' is not allowed: a route may only press controls and read "
                "state, so a finished route proves a player can finish"]
    if op not in STEP_OPS:
        return [f"{where}: unknown operation '{op}'; use one of {', '.join(STEP_OPS)}"]
    if "timeout_s" in step and not _number(step["timeout_s"], 0.1, MAX_TIMEOUT_S):
        return [f"{where}: timeout_s must be between 0.1 and {MAX_TIMEOUT_S}"]
    if "reach" in step and not _number(step["reach"], 0.01, 1e6):
        return [f"{where}: reach must be a positive distance"]
    names = control_names(controls)
    if op in ("hold", "smooth", "sequence", "response") and _two_touches(op, arg):
        return [f"{where}: {op} holds two touch controls at once and the bot has one finger; "
                "hold one, or one after another in a sequence to drag"]
    if op in ("go", "talk"):
        if not _target(arg):
            return [f"{where}: {op} takes a target id like 'npc:keeper' or a position [x, y(, z)]"]
        if op == "talk" and "interact" not in controls:
            return [f"{where}: talk needs controls.interact"]
    elif op == "press":
        if arg not in names:
            return [f"{where}: '{arg}' is not one of the route's controls"]
    elif op in ("hold", "smooth"):
        if not _hold_ok(arg, names):
            return [f"{where}: {op} takes [control, seconds] or [[control, control], seconds] "
                    "with controls of the route"]
    elif op == "sequence":
        if not (isinstance(arg, list) and arg and all(_hold_ok(p, names, empty=True) for p in arg)):
            return [f"{where}: sequence takes a list of [[control, ...], seconds] with controls of "
                    "the route; [[], seconds] lets go of all of them"]
    elif op == "response":
        if not _response_ok(arg, names):
            return [f"{where}: response takes [control, state key] or [control, state key, most "
                    f"frames (1 to {MAX_RESPONSE_FRAMES})] with a control of the route"]
    elif op in ("wait", "expect"):
        if not _flat(arg):
            return [f"{where}: {op} takes a flat object of state keys and values"]
    elif op == "capture":
        if not isinstance(arg, str) or not NAME_RE.match(arg):
            return [f"{where}: capture takes a file-safe name"]
    elif op == "explore" and not (isinstance(arg, dict) and set(arg) <= {"talk", "skip"}
                                  and all(isinstance(v, list) and all(_target(t) for t in v)
                                          for v in arg.values())):
        return [f"{where}: explore takes {{\"talk\": [patterns], \"skip\": [patterns]}}"]
    return []


def _expected_problems(route: dict) -> list[str]:
    """`expected_errors`: the errors that the failure a test case is about must log."""
    texts = route.get("expected_errors", [])
    if not isinstance(texts, list) or len(texts) > MAX_EXPECTED or \
            not all(isinstance(t, str) and MIN_EXPECTED <= len(t) <= 200 for t in texts):
        return [f"expected_errors: up to {MAX_EXPECTED} texts of {MIN_EXPECTED} to 200 characters"]
    if texts and not str(route.get("level")).startswith(CASE):
        return [f"expected_errors is only for a test case ({CASE}<case id>): a level that can be "
                "finished logs no error"]
    return [f"expected_errors: '{t}' fits any error; name the file or the message of this failure"
            for t in texts if _fits_any(t.strip().lower())]


def _fits_any(text: str) -> bool:
    """Nothing is left of the text without its prefixes, or what is left names no one failure."""
    left = ERROR_START.sub("", text).strip()
    return len(left) < MIN_EXPECTED or any(t in known for t in (text, left) for known in ANY_ERROR)


def problems(route) -> list[str]:
    if not isinstance(route, dict):
        return ["the route must be a JSON object"]
    found = [f"unknown field '{k}'" for k in route if k not in TOP_KEYS]
    for key in ("level", "start"):
        if not isinstance(route.get(key), str) or not route.get(key):
            found.append(f"{key} is required (a level id; the scene, map or URL it starts at)")
    policy = route.get("policy", DEFAULTS["policy"])
    if policy not in POLICIES:
        found.append(f"policy must be one of {', '.join(POLICIES)}")
    controls = route.get("controls")
    raw_steps = route.get("steps", [])
    # A game played by touch may have nothing to walk with, whatever the policy presses.
    touches = isinstance(controls, dict) and bool(touch_controls(control_names(controls)))
    presses = policy in ("scripted", *ADVISED) or (policy in ("random", "single") and touches)
    walks = not presses or not isinstance(raw_steps, list) or any(
        isinstance(step, dict) and any(op in step for op in WALK_OPS) for step in raw_steps)
    found += _controls_problems(controls, walks)
    if not _flat(route.get("goal")):
        found.append('goal is required: the state that means the level is finished, e.g. '
                     '{"level.complete": true}')
    if route.get("goal_at", "any") not in GOAL_AT:
        found.append("goal_at must be 'any' (win when the goal first holds) or 'end' (check the "
                     "goal only after every step passed)")
    if route.get("goal_at") == "end" and policy != "scripted":
        found.append("goal_at 'end' needs a scripted route: it waits for the steps")
    limits = {"timeout_s": (1, MAX_TIMEOUT_S), "stuck_s": (0.5, 600), "reach": (0.01, 1e6),
              "frames_per_tick": (1, 120), "fps": (10, 240), "seed": (0, 2**31),
              "allow_deaths": (0, 1000), "slips": (0, 0.5)}
    for key, (low, high) in limits.items():
        if key in route and not _number(route[key], low, high):
            found.append(f"{key} must be a number from {low} to {high}")
    if not isinstance(route.get("sound", False), bool):
        found.append("sound must be true (play in real time and measure the sound) or false")
    if route.get("profile", "pc") not in PROFILES:
        found.append(f"profile must be one of {', '.join(PROFILES)}: a device of game.yaml")
    if not re.fullmatch(RESOLUTION_RE, str(route.get("resolution", "1280x720"))):
        found.append("resolution must be WIDTHxHEIGHT in the device's pixels, e.g. 1080x2400")
    found += _expected_problems(route)
    steps = route.get("steps", [])
    if not isinstance(steps, list):
        found.append("steps must be a list")
        steps = []
    if policy == "scripted" and not steps:
        found.append("a scripted route needs steps")
    if policy == "single" and route.get("action") not in control_names(controls or {}):
        found.append("a single-action route needs 'action', one of its controls")
    if policy == "rote" and not (isinstance(controls, dict) and route.get("opening")
                                 and _step_problems(0, {"sequence": route["opening"]},
                                                    controls) == []):
        found.append("a rote route needs 'opening': the fixed first moves, written as a sequence "
                     'step, e.g. [[["jump"], 0.1], [[], 0.1]]')
    if policy != "rote" and "opening" in route:
        found.append("only a rote route has an 'opening'")
    if isinstance(controls, dict):
        for index, step in enumerate(steps):
            found += _step_problems(index, step, controls)
    return found


def load(path: str | Path) -> dict:
    file = Path(path)
    if not file.is_file():
        raise BadInput(f"Route not found: {file}.")
    try:
        route = json.loads(file.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise BadInput(f"{file.name} is not valid JSON: {exc}") from exc
    found = problems(route)
    if found:
        raise BadInput(f"{file.name} is not a valid route: {found[0]}", {"problems": found})
    return with_defaults(route)


def with_defaults(route: dict) -> dict:
    """The route with every field set. A browser plays `sound` routes in real time, to measure
    what the player hears; by default that is only the title-to-ending route."""
    return {**DEFAULTS, "sound": route.get("level") == GAME_LEVEL, **route}
