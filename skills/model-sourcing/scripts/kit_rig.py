"""The rig and the clips of a spec, and the parts that touch nothing."""

from __future__ import annotations

import argparse
import math
import random

import model_mesh
from kit_spec import finish_of, number, vector
from model_bodies import CHARACTERS, TOPS, humanoid, quadruped
from model_math import InputError, add
from model_mesh import Mesh, Rig
from model_palette import ROLES

FLOAT_GAP = 0.015      # share of the model's size two parts may be apart and still touch


def make_rig(spec: dict, args) -> tuple[Rig, Mesh | None, str, dict]:
    """The rig, a make_model.py body when the spec has a base, and the clip preset."""
    rig, body, kind, roles = Rig(), None, spec.get("rig", "none"), {}
    if spec.get("base"):
        options = {"kind": "humanoid", "height": 1.0, "build": 1.0, "head": 1.0, "top": "none",
                   "seed": 1, **spec["base"]}
        if options["kind"] not in CHARACTERS or set(options) - {
                "kind", "height", "build", "head", "top", "seed"} or \
                options["top"] not in TOPS:
            raise InputError("base: kind humanoid or quadruped, with height, build, head, top "
                             "and seed as in make_model.py")
        made = argparse.Namespace(**options)
        roles = {r: r for r in ROLES}
        maker = humanoid if options["kind"] == "humanoid" else quadruped
        sides = model_mesh.RING_SIDES
        model_mesh.RING_SIDES = 24 if finish_of(spec, args) == "realistic" else sides
        try:
            body, rig = maker(made, roles, random.Random(options["seed"]))
        finally:
            model_mesh.RING_SIDES = sides
        kind = "biped" if options["kind"] == "humanoid" else "quadruped"
        lift = (0, -min(p[1] for tri in body.tris for p in tri[:3]), 0)
        body.tris = [(*(add(p, lift) for p in tri[:3]), *tri[3:]) for tri in body.tris]
        rig.world = [add(p, lift) for p in rig.world]
    for name, value in spec.get("joints", {}).items():
        value = value if isinstance(value, dict) else {"at": value}
        parent = value.get("parent")
        if name in rig.names or (parent is not None and parent not in rig.names):
            raise InputError(f"joint {name}: names are unique and a parent is listed first")
        if parent is None and rig.names:
            raise InputError(f"joint {name}: only the first joint has no parent")
        rig.joint(name, vector(value.get("at"), f"joint {name}"), parent)
    if not rig.names:
        rig.joint("root", (0.0, 0.0, 0.0))
    return rig, body, kind, roles


def floating_parts(solids: list[dict], size: float) -> list[str]:
    """Parts whose bounding box touches nothing connected to the biggest one."""
    gap = size * FLOAT_GAP

    def touch(a, b) -> bool:
        return all(a["low"][i] - gap <= b["high"][i] and b["low"][i] - gap <= a["high"][i]
                   for i in range(3))
    left = [s for s in solids if not s["floats"]]
    if len(left) < 2:
        return []
    start = max(left, key=lambda s: math.dist(s["low"], s["high"]))
    left.remove(start)
    queue = [start]
    while queue:
        here = queue.pop()
        joined = [s for s in left if touch(here, s)]
        left = [s for s in left if s not in joined]
        queue += joined
    return sorted({s["label"] for s in left})


def custom_clips(clips: dict) -> dict:
    """The spec's own clips; null removes a preset (see model_clips.py for the track format)."""
    out = {}
    for name, value in clips.items():
        if value is None:
            continue
        if not isinstance(value, dict) or set(value) - {"length", "loop", "rot", "move", "scale",
                                                        "lift", "ground"}:
            raise InputError(f"clip {name}: length, loop, rot, move, scale, lift, ground")
        for part, width in (("rot", 4), ("move", 4), ("scale", 4)):
            for joint, track in value.get(part, {}).items():
                for row in track:
                    vector(row, f"clip {name}, {part} of {joint}: a key [t, x, y, z]", width)
        for row in value.get("lift", []):
            vector(row, f"clip {name}: a lift key [t, height]", 2)
        out[name] = {"length": number(value, "length", 1.0), "loop": bool(value.get("loop")),
                     **{k: value[k] for k in ("rot", "move", "scale", "lift", "ground")
                        if k in value}}
    return out
