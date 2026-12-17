"""Write Godot input actions into project.godot's [input] section."""

from __future__ import annotations

from forjia.envelope import BadInput

KEY_SPECIAL = 1 << 22
SPECIAL_KEYS = {"escape": 0x01, "tab": 0x02, "backspace": 0x04, "enter": 0x05, "left": 0x0F,
                "up": 0x10, "right": 0x11, "down": 0x12, "shift": 0x15, "ctrl": 0x16,
                "alt": 0x18}
MOUSE_BUTTONS = {"left": 1, "right": 2, "middle": 3}
JOY_BUTTONS = {"a": 0, "b": 1, "x": 2, "y": 3, "back": 4, "guide": 5, "start": 6,
               "left_stick": 7, "right_stick": 8, "left_shoulder": 9, "right_shoulder": 10,
               "dpad_up": 11, "dpad_down": 12, "dpad_left": 13, "dpad_right": 14}
DEFAULT_DEADZONE = 0.2


def keycode(name: str) -> int:
    lowered = name.lower()
    if lowered == "space":
        return 32
    if lowered in SPECIAL_KEYS:
        return KEY_SPECIAL | SPECIAL_KEYS[lowered]
    if len(name) == 1 and name.isalnum():
        return ord(name.upper())
    raise BadInput(f"Unknown key '{name}'.", {"keys": ["A-Z", "0-9", "space", *SPECIAL_KEYS]})


def event(binding: str) -> str:
    """'W', 'space', 'mouse:left', 'joy:a' -> a Godot Object(...) event literal."""
    kind, _, value = binding.partition(":") if ":" in binding else ("key", "", binding)
    if kind == "key":
        return f'Object(InputEventKey,"physical_keycode":{keycode(value)})'
    if kind == "mouse" and value in MOUSE_BUTTONS:
        return f'Object(InputEventMouseButton,"button_index":{MOUSE_BUTTONS[value]})'
    if kind == "joy" and value in JOY_BUTTONS:
        return f'Object(InputEventJoypadButton,"button_index":{JOY_BUTTONS[value]})'
    raise BadInput(f"Unknown binding '{binding}'.",
                   {"examples": ["W", "space", "mouse:left", "joy:a"]})


def action_value(bindings: list[str], deadzone: float = DEFAULT_DEADZONE) -> str:
    events = ", ".join(event(b) for b in bindings)
    return f'{{\n"deadzone": {deadzone},\n"events": [{events}]\n}}'
