"""The two Rust files that forjia writes: src/controls.rs from bindings.json, and src/scripts.rs
from the scripts of src/scripts/. The engine's games/starter has both, empty."""

from __future__ import annotations

import re

from forjia.engines.forjia.files import RUST_NAME_RE
from forjia.envelope import BadInput

STEP_RE = re.compile(r"^\s*pub fn step\s*\(", re.MULTILINE)
CALL_RE = re.compile(r"^    (\w+)::step\(world, input\);$", re.MULTILINE)
MODULE_RE = re.compile(r"^mod (\w+);$", re.MULTILINE)
KEYS = {"enter": "return", "esc": "escape", "shift": "left shift", "ctrl": "left ctrl",
        "alt": "left alt"}
PAD = {"lb": "leftshoulder", "rb": "rightshoulder", "left_shoulder": "leftshoulder",
       "right_shoulder": "rightshoulder", "ls": "leftstick", "rs": "rightstick",
       "left_stick": "leftstick", "right_stick": "rightstick", "select": "back",
       "lt": "+lefttrigger", "rt": "+righttrigger", "up": "dpup", "down": "dpdown",
       "left": "dpleft", "right": "dpright", "dpad_up": "dpup", "dpad_down": "dpdown",
       "dpad_left": "dpleft", "dpad_right": "dpright", "ls-left": "-leftx", "ls-right": "+leftx",
       "ls-up": "-lefty", "ls-down": "+lefty", "rs-left": "-rightx", "rs-right": "+rightx",
       "rs-up": "-righty", "rs-down": "+righty"}
DEVICES = ("key", "mouse", "gamepad", "wheel", "joystick", "touch")

CONTROLS = """\
//! What the player can do. `forjia engine input.map` writes this file; do not edit it.

/// What the player does or does not do.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Action {actions}

/// What the player does with a strength.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Axis {axes}

/// Every action with its name in `bindings.json` and in input logs.
pub const ACTIONS: &[(&str, Action)] = &[{action_names}];

/// Every axis with its name in `bindings.json` and in input logs.
pub const AXES: &[(&str, Axis)] = &[{axis_names}];
"""
SCRIPTS = """\
//! The parts of the rules, in the order they run. `forjia engine script.add` writes this file; do
//! not edit it.

{modules}use forja_core::{{Input, World}};

use crate::{{Rules, State}};

/// Runs every script once, in each tick.
pub fn step({world}: &mut World<State>, {input}: &Input<Rules>) {{{calls}}}
"""


def control(binding: object) -> str:
    """`space`, `mouse:left` or `joy:a` in the engine's words. What already names one of its
    devices stays as it is: the engine says if it does not exist."""
    if not isinstance(binding, str) or not binding.strip():
        raise BadInput(f"Bad binding {binding!r}.")
    device, colon, name = binding.strip().partition(":")
    if colon and device in DEVICES:
        return f"{device}:{name}"
    if colon and device in ("joy", "pad"):
        return f"gamepad:{PAD.get(name.lower(), name.lower())}"
    if colon:
        raise BadInput(f"Unknown binding {binding!r}: use a key (space, w, left), "
                       f"joy:a or one of the devices {', '.join(DEVICES)}.")
    return f"key:{KEYS.get(device.lower(), device.lower())}"


def axis_binding(binding: object) -> dict:
    """A side of a stick, such as `joy:ls-right`, only means something for an action: an axis
    takes the whole stick."""
    if isinstance(binding, dict):
        return binding
    source = control(binding)
    if source.startswith("gamepad:-"):
        raise BadInput(f"An axis takes the whole stick, not {binding}: use "
                       f"{source.replace(':-', ':')}, which grows to the right and down.")
    return {"source": source.replace("gamepad:+", "gamepad:")}


def merge_controls(bindings: dict, wanted: dict) -> dict:
    """`bindings` with the wanted actions and axes; null takes one away."""
    merged = {**bindings, "actions": dict(bindings.get("actions") or {}),
              "axes": dict(bindings.get("axes") or {})}
    for name, value in wanted.items():
        if not RUST_NAME_RE.match(name) or name == "self":
            raise BadInput(f"Action {name!r}: use lowercase letters, digits and _, "
                           "such as move_left.")
        merged["actions"].pop(name, None)
        merged["axes"].pop(name, None)
        if isinstance(value, dict) and list(value) == ["axis"]:
            merged["axes"][name] = [axis_binding(b) for b in _listed(value["axis"])]
        elif value is not None:
            merged["actions"][name] = [control(b) for b in _listed(value)]
    return merged


def _listed(value: object) -> list:
    if isinstance(value, dict):
        raise BadInput('An action takes a list of controls, and an axis {"axis": [...]}.')
    return value if isinstance(value, list) else [value]


def controls_source(bindings: dict) -> str:
    actions, axes = sorted(bindings.get("actions") or {}), sorted(bindings.get("axes") or {})
    return CONTROLS.format(actions=_variants(actions), axes=_variants(axes),
                           action_names=_pairs("Action", actions), axis_names=_pairs("Axis", axes))


def _variant(name: str) -> str:
    return "".join(part.capitalize() for part in name.split("_"))


def _variants(names: list[str]) -> str:
    found = [_variant(name) for name in names]
    if len(set(found)) != len(found):
        raise BadInput(f"Two of {', '.join(names)} have the same name in Rust; change one.")
    lines = "".join(f"    /// `{name}`\n    {_variant(name)},\n" for name in names)
    return "{\n" + lines + "}" if names else "{}"


def _pairs(kind: str, names: list[str]) -> str:
    lines = "".join(f'    ("{name}", {kind}::{_variant(name)}),\n' for name in names)
    return "\n" + lines if names else ""


def scripts_in(source: str) -> tuple[list[str], list[str]]:
    """The modules of src/scripts.rs, and those that run in each tick, in their order."""
    return MODULE_RE.findall(source), CALL_RE.findall(source)


def with_script(source: str, name: str, code: str) -> str:
    """src/scripts.rs with one more script, last; without a `step` it only helps the others."""
    modules, steps = scripts_in(source)
    if name not in modules:
        modules.append(name)
    runs = bool(STEP_RE.search(code))
    if runs and name not in steps:
        steps.append(name)
    elif not runs:
        steps = [step for step in steps if step != name]
    calls = "".join(f"    {step}::step(world, input);\n" for step in steps)
    unused = "" if steps else "_"
    declared = "".join(f"mod {module};\n" for module in sorted(modules))
    return SCRIPTS.format(modules=f"{declared}\n" if declared else "",
                          world=f"{unused}world", input=f"{unused}input",
                          calls="\n" + calls if steps else "")
