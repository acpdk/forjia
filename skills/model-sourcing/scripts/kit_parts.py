"""The colours and the triangles of every part, collected on the rig they hang on."""

from __future__ import annotations

import math
import re
import zlib
from pathlib import Path

import model_real
import model_shapes as shapes
from kit_spec import (
    make_shape,
    painted,
    placements,
    read_spec,
    recipe_path,
    swap_side,
    vector,
)
from model_math import InputError, add, cross, dot, mul, norm, sub
from model_mesh import Mesh, Rig, one, pair
from model_palette import ROLES

SHAPES = ("tube", "lathe", "box", "extrude", "blob", "torus", "leaves", "blend", "use")
COMMON_KEYS = {"shape", "note", "colour", "glow", "joint", "anchor", "at", "rot", "scale",
               "mirror", "repeat", "ring", "paint", "shading", "floats", "bump"}
SHAPE_KEYS = {"tube": {"path", "sides", "caps", "joints", "spin"}, "lathe": {"profile", "sides"},
              "box": {"size", "bevel", "taper"}, "extrude": {"points", "depth", "bevel"},
              "blob": {"radii", "detail", "rough", "seed"},
              "torus": {"radius", "thickness", "sides", "tube_sides", "arc"},
              "leaves": {"radii", "count", "leaf", "hollow", "seed"},
              "blend": {"items", "smooth", "detail"}, "use": {"model", "colours"}}
MAX_USE_DEPTH = 4


class Colours:
    """Named palette colours, their + and - shades, and the cells the model really uses."""

    def __init__(self, named: dict[str, str]) -> None:
        self.named = named
        self.cells: dict[str, str] = {}
        self.glow: set[str] = set()
        self.materials: model_real.Materials | None = None  # set for the realistic finish
        self.surfaces: dict[str, tuple] = {}  # colour key -> (material key, shaded colour)
        self.alias: dict[str, str] = {}       # renamed colours keep the outer model's material

    def child(self, own: dict, renamed: dict, materials: dict) -> Colours:
        """The colours of a used model: roles follow this palette, its other names keep theirs."""
        named = {**{k: v for k, v in own.items() if k not in ROLES}, **self.named}
        for name, target in renamed.items():
            named[name] = self.hex(target)
        inner = Colours(named)
        inner.cells, inner.glow, inner.surfaces = self.cells, self.glow, self.surfaces
        if self.materials:
            inner.materials = self.materials.child(materials)
            inner.alias = {k: self.material(v.rstrip("+-")) for k, v in renamed.items()}
        return inner

    def hex(self, name: str) -> str:
        stem = str(name).rstrip("+-")
        steps = str(name)[len(stem):]
        value = stem if re.fullmatch(r"#[0-9a-fA-F]{6}", stem) else self.named.get(stem)
        if value is None:
            raise InputError(f"no colour {stem!r}; use {', '.join(self.named)} or #rrggbb")
        for step in steps:
            rgb = [int(value[i:i + 2], 16) for i in (1, 3, 5)]
            rgb = [c + (255 - c) * 0.22 for c in rgb] if step == "+" else [c * 0.72 for c in rgb]
            value = "#" + "".join(f"{round(c):02x}" for c in rgb)
        return value.lower()

    def material(self, stem: str, glow: bool = False) -> str:
        if stem in self.alias and not glow:
            return self.alias[stem]
        return self.materials.key(stem, glow)

    def use(self, name: str, glow: bool = False) -> str:
        value = self.hex(name)
        key = value + ("*" if glow else "")
        if self.materials:
            material = self.material(str(name).rstrip("+-"), glow)
            key += f"|{material}"
            self.surfaces[key] = (material, value)
        self.cells[key] = value
        if glow:
            self.glow.add(key)
        return key


class Assembly:
    """Collects the triangles of every part and the rig they hang on."""

    def __init__(self, colours: Colours, rig: Rig) -> None:
        self.colours, self.rig = colours, rig
        self.mesh = Mesh()
        self.solids: list[dict] = []  # one per connected part, for the floating check

    def joint(self, name) -> int:
        if name is None:
            return self.rig.parents.index(-1)
        if name not in self.rig.names:
            raise InputError(f"no joint {name!r}; the rig has {', '.join(self.rig.names)}")
        return self.rig[name]

    def bones(self) -> list[tuple]:
        rig = self.rig
        out = [(rig.world[p], rig.world[j], p) for j, p in enumerate(rig.parents) if p >= 0]
        return out + [(at, at, j) for j, at in enumerate(rig.world) if j not in rig.parents]

    def auto_weights(self, point) -> tuple:
        near: dict[int, float] = {}
        for a, b, joint in self.bones():
            ab = sub(b, a)
            t = min(1.0, max(0.0, dot(sub(point, a), ab) / (dot(ab, ab) or 1.0)))
            d = math.dist(point, add(a, mul(ab, t)))
            near[joint] = min(near.get(joint, 1e9), d)
        best = sorted(near.items(), key=lambda kv: kv[1])[:2]
        return pair([(j, 1 / (d + 1e-3) ** 4) for j, d in best])

    def add_part(self, part: dict, label: str, colours: Colours, outer=None, joint=None,
                 near: Path | None = None, depth: int = 0) -> None:
        kind = part.get("shape")
        if kind not in SHAPES:
            raise InputError(f"{label}: shape must be one of {', '.join(SHAPES)}")
        unknown = sorted(set(part) - COMMON_KEYS - SHAPE_KEYS[kind])
        if unknown:
            raise InputError(f"{label}: unknown keys {', '.join(unknown)}")
        joint = joint or part.get("joint") or part.get("anchor")
        offset = self.rig.world[self.joint(part["anchor"])] if part.get("anchor") else (0, 0, 0)
        spots = [lambda p, f=f: add(f(p), offset) for f in placements(part)]
        flips = (False, True) if part.get("mirror") else (False,)
        if kind == "use":
            if depth >= MAX_USE_DEPTH:
                raise InputError(f"{label}: models used inside models go {MAX_USE_DEPTH} deep")
            path = recipe_path(str(part.get("model")), near)
            inner = read_spec(path)
            if inner.get("base"):
                raise InputError(f"{label}: a model with a 'base' cannot be used as a part")
            child = colours.child(inner.get("palette", {}), part.get("colours", {}),
                                  inner.get("materials", {}))
            for place in spots:
                for flip in flips:
                    def change(p, place=place, flip=flip):
                        p = place(p)
                        p = (-p[0], p[1], p[2]) if flip else p
                        return outer(p) if outer else p
                    for i, sub_part in enumerate(inner.get("parts", [])):
                        plain = {k: v for k, v in sub_part.items()
                                 if k not in ("joint", "joints", "anchor")}
                        self.add_part(plain, f"{label} > {i}", child, change,
                                      swap_side(joint) if flip else joint, path.parent, depth + 1)
            return
        real = colours.materials is not None
        try:
            shape, owners = make_shape(model_real.denser(part, self.own_finish) if real else part)
        except InputError as exc:
            raise InputError(f"{label}: {exc}") from exc
        style = part.get("shading", "smooth" if real or kind == "blend" else None) or self.shading
        for place in spots:
            for flip in flips:
                def change(p, place=place, flip=flip):
                    p = place(p)
                    p = (-p[0], p[1], p[2]) if flip else p
                    return outer(p) if outer else p
                self.emit(part, label, shape, owners, change, style,
                          swap_side(joint) if flip else joint, flip, colours)

    shading = "flat"
    own_finish = False  # the spec itself asks for the realistic finish

    def add_body(self, body: Mesh) -> None:
        """The triangles of a make_model.py body, smooth and with textures when realistic."""
        if self.colours.materials is None:
            for a, b, c, role, weights in body.tris:
                self.mesh.tris.append((a, b, c, self.colours.use(role), weights))
            return
        index: dict[tuple, int] = {}
        verts, faces = [], []
        for tri in body.tris:
            face = []
            for p in tri[:3]:
                key = tuple(round(c, 6) for c in p)
                if key not in index:
                    index[key] = len(verts)
                    verts.append(p)
                face.append(index[key])
            faces.append(tuple(face))
        shape = shapes.Shape(verts, faces)
        uvs = model_real.face_uvs("base", verts, faces)
        for tri, normals, uv in zip(body.tris, shapes.smooth_normals(shape), uvs):
            self.mesh.tris.append((*tri[:3], self.colours.use(tri[3]), tri[4], normals, uv, "base"))

    def emit(self, part, label, shape, owners, change, style, joint, flip, colours) -> None:
        moved = shape.moved(change)
        real = colours.materials is not None
        moved.local = shape.verts if real else None
        # a mirrored or negatively scaled copy is inside out: turn it back
        volume = sum(dot(moved.verts[a], cross(moved.verts[b], moved.verts[c]))
                     for a, b, c in moved.faces)
        middle = mul(tuple(map(sum, zip(*moved.verts))), 1 / len(moved.verts))
        volume -= sum(dot(middle, cross(sub(moved.verts[b], moved.verts[a]),
                                         sub(moved.verts[c], moved.verts[a])))
                      for a, b, c in moved.faces)
        if volume < 0 and part["shape"] != "leaves":
            moved.faces = [(a, c, b) for a, b, c in moved.faces]
        for rule in part.get("paint", []):
            for level in {rule.get("above"), rule.get("below")} - {None}:
                moved, owners = shapes.split(moved, owners, "xyz".index(rule.get("axis", "y")),
                                             float(level))
        if joint == "auto":
            weights = [self.auto_weights(v) for v in moved.verts]
        elif moved.weights:
            weights = [pair([(self.joint(swap_side(j) if flip else j), w) for j, w in row])
                       for row in moved.weights]
        else:
            weights = [one(self.joint(joint))] * len(moved.verts)
        normals = shapes.smooth_normals(moved) if style == "smooth" or part.get("bump") else None
        if part.get("bump"):
            amount, size = vector(part["bump"], "bump", 2)
            if size <= 0:
                raise InputError(f"{label}: bump is [height, size of a bump], both in metres")
            model_real.bump(moved, normals, amount, size, zlib.crc32(label.encode()))
            normals = shapes.smooth_normals(moved) if style == "smooth" else None
        if real:
            grown = math.dist(change((0, 0, 0)), change((1, 1, 1))) / math.sqrt(3)
            uvs = model_real.face_uvs(part["shape"], [mul(p, grown) for p in moved.local],
                                      moved.faces)
        if part["shape"] == "leaves" and style == "smooth":  # a crown is lit as one round mass
            normals = [tuple(norm(sub(moved.verts[i], middle)) for i in face)
                       for face in moved.faces]
        glow, main = bool(part.get("glow")), part.get("colour", "main")
        for f, (a, b, c) in enumerate(moved.faces):
            points = (moved.verts[a], moved.verts[b], moved.verts[c])
            name = painted(part, points, owners[f] if owners else main)
            tri = (*points, colours.use(name, glow), (weights[a], weights[b], weights[c]))
            if real:
                flat = (norm(cross(sub(points[1], points[0]),
                                   sub(points[2], points[0]))),) * 3
                tri = (*tri, normals[f] if normals else flat, uvs[f], label)
            elif normals:
                tri = (*tri, normals[f])
            self.mesh.tris.append(tri)
        self.solids.append({"label": label, "floats": bool(part.get("floats")),
                            "low": tuple(map(min, zip(*moved.verts))),
                            "high": tuple(map(max, zip(*moved.verts)))})
