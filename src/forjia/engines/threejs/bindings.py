"""Input bindings: the short names people write, turned into the codes the runtime reads."""

from __future__ import annotations

import re

from forjia.envelope import BadInput

# input.map bindings: friendly names to the canonical ids the runtime reads.
KEY_ALIASES = {"space": "Space", "enter": "Enter", "escape": "Escape", "esc": "Escape",
               "tab": "Tab", "backspace": "Backspace", "shift": "ShiftLeft",
               "ctrl": "ControlLeft", "alt": "AltLeft", "left": "ArrowLeft",
               "right": "ArrowRight", "up": "ArrowUp", "down": "ArrowDown"}
MOUSE = {"left": 0, "middle": 1, "right": 2}
PAD = {"a": 0, "b": 1, "x": 2, "y": 3, "lb": 4, "rb": 5, "lt": 6, "rt": 7, "select": 8,
       "start": 9, "ls": 10, "rs": 11, "up": 12, "down": 13, "left": 14, "right": 15}

# A stick pushed one way reads as a button: axes 0 and 1 are the left stick, 2 and 3 the right.
STICKS = {f"{stick}-{way}": f"axis{first + axis}{sign}"
          for stick, first in (("ls", 0), ("rs", 2))
          for way, axis, sign in (("left", 0, "-"), ("right", 0, "+"), ("up", 1, "-"),
                                  ("down", 1, "+"))}
CODE_RE = re.compile(r"^(Key[A-Z]|Digit[0-9]|Arrow(Left|Right|Up|Down)|F\d{1,2}|Numpad\w+|"
                     r"(Shift|Control|Alt|Meta)(Left|Right)|Space|Enter|Escape|Tab|Backspace)$")


def canonical_binding(binding: str) -> str:
    """`space`, `w`, `KeyW`, `mouse:left`, `joy:a` → the runtime's key:/mouse:/pad: ids."""
    if not isinstance(binding, str) or not binding:
        raise BadInput(f"Bad binding {binding!r}.")
    if binding.startswith(("key:", "mouse:", "pad:")) and _valid_canonical(binding):
        return binding
    low = binding.lower()
    if low.startswith("mouse:") and low[6:] in MOUSE:
        return f"mouse:{MOUSE[low[6:]]}"
    if low.startswith(("joy:", "pad:")) and low[4:] in PAD:
        return f"pad:{PAD[low[4:]]}"
    if low.startswith(("joy:", "pad:")) and low[4:] in STICKS:
        return f"pad:{STICKS[low[4:]]}"
    if low in KEY_ALIASES:
        return "key:" + KEY_ALIASES[low]
    if len(binding) == 1 and binding.isalpha():
        return "key:Key" + binding.upper()
    if len(binding) == 1 and binding.isdigit():
        return "key:Digit" + binding
    if CODE_RE.match(binding):
        return "key:" + binding
    raise BadInput(f"Unknown binding {binding!r}: use a key (space, w, KeyW, left), "
                   f"mouse:left|middle|right or joy:{'|'.join([*PAD, *STICKS])}.")


def _valid_canonical(binding: str) -> bool:
    kind, _, value = binding.partition(":")
    if kind == "key":
        return bool(CODE_RE.match(value))
    if kind == "pad" and value in STICKS.values():
        return True
    return value.isdigit()
