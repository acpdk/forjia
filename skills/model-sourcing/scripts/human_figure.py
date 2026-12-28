"""A character's body, shaped by its spec."""

from __future__ import annotations

import re

import kit_parts
import model_packs as packs
import model_skin
from human_body import Body, macro, number, share, swap
from model_math import InputError, add, dot, mul, sub
from model_palette import read_palette

SKINS = ("african", "asian", "caucasian")
SHAPE_LIMIT = 2.0      # past 1 a shape is exaggerated: right for a creature, not for a person
SIZES = {"head": ("head",), "arms": ("upperarm_L", "upperarm_R"), "hands": ("hand_L", "hand_R"),
         "legs": ("thigh_L", "thigh_R"), "feet": ("foot_L", "foot_R"), "torso": ("spine",),
         "neck": ("neck",)}


class Figure:
    """The body of a character, shaped by its spec, and the places on it that other things need."""

    def __init__(self, spec: dict, name: str, texture: int = 512) -> None:
        self.spec, self.name = spec, name
        self.body = Body(packs.ensure("humans"))
        self.sheet = model_skin.Sheet(name, "human_model.py")
        self.hidden: set[int] = set()
        self.surfaces: dict[str, dict] = {}
        self.pieces: dict[tuple, list] = {}
        self.texture, self.near = texture, []
        self.palette = kit_parts.Colours({**read_palette(None, None),
                                          **spec.get("palette", {})})
        self.shape_body()

    def face_parts(self) -> tuple:
        """The primitives that carry facial expressions and the names of those."""
        return (), ()

    def shape_body(self) -> None:
        spec, body = self.spec, self.body
        self.male = share(spec, "male", 1.0)
        self.age = number(spec, "age", 28, 10, 90)
        origin = spec.get("origin", "caucasian")
        origin = {origin: 1.0} if isinstance(origin, str) else origin
        if not origin or set(origin) - set(SKINS) or not sum(origin.values()) > 0:
            raise InputError(f"origin is one of {', '.join(SKINS)}, or shares of them")
        self.origin = max(origin, key=origin.get)
        weights = macro({"male": self.male, "age": self.age, "origin": origin,
                         "muscle": share(spec, "muscle", 0.6), "weight": share(spec, "weight", 0.5),
                         "proportions": share(spec, "proportions", 0.75)})
        for name, value in spec.get("shape", {}).items():
            if self.age < 18 and re.match("breast|buttocks|stomach/stomach-pregnant", name):
                raise InputError(f"shape {name} is for adults (age 18 or more)")
            for target, amount in self.slider(name, value):
                weights[target] = weights.get(target, 0) + amount
        for name, value in spec.get("expression", {}).items():
            weights[f"expression/units/{self.origin}/{name}"] = float(value)
        body.morph(weights)
        self.rig = body.rig()
        if spec.get("size"):
            self.resize(spec["size"])
        shown = [body.points[i] for i in range(self.skin_count())]
        floor, top = min(p[1] for p in shown), max(p[1] for p in shown)
        self.height = number(spec, "height", 1.78, 0.2, 12)
        self.scale = self.height / (top - floor)

        def place(p):
            return ((p[0]) * self.scale, (p[1] - floor) * self.scale, p[2] * self.scale)
        body.points = [place(p) for p in body.points]
        self.rig.world = [place(p) for p in self.rig.world]

    def skin_count(self) -> int:
        return max(self.body.data["faceVerts"]) + 1

    def slider(self, name: str, value) -> list[tuple[str, float]]:
        """The body shapes a control moves, on both sides of the body."""
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or not abs(value) <= SHAPE_LIMIT:
            raise InputError(f"shape {name}: a number from -{SHAPE_LIMIT:g} to {SHAPE_LIMIT:g}")
        controls = {s["id"]: s for g in self.body.catalog["sliders"] for s in g["sliders"]}
        if name not in controls:
            near = [c for c in controls if name.split("/")[-1].split("-")[0] in c]
            raise InputError(f"no shape {name!r}; near it: {', '.join(near[:12]) or 'see list'}")
        pairs = list(controls[name]["targets"])
        mirrored = {tuple(swap(t) for t in pair) for pair in pairs}
        for control in controls.values():
            pairs += [p for p in control["targets"] if tuple(p) in mirrored and p not in pairs]
        side = 1 if value > 0 else 0
        return [(pair[side], abs(value)) for pair in pairs if pair[side]]

    def resize(self, sizes: dict) -> None:
        """Bigger or smaller heads, hands, arms...: each group keeps its place on its parent."""
        if set(sizes) - set(SIZES):
            raise InputError(f"size has {', '.join(SIZES)}")
        rig, wanted = self.rig, {}
        for group, value in sizes.items():
            for joint in SIZES[group]:
                wanted[joint] = number(sizes, group, value, 0.3, 3)
        grow, at = [], []
        for j, name in enumerate(rig.names):
            p = rig.parents[j]
            grow.append(wanted.get(name, 1.0 if name in ("neck", "clavicle_L", "clavicle_R")
                                   and "torso" not in sizes else grow[p] if p >= 0 else 1.0))
            at.append(add(at[p], mul(sub(rig.world[j], rig.world[p]), grow[p])) if p >= 0
                      else rig.world[j])
        if "torso" in sizes:  # what hangs on the torso keeps its own size
            for j, name in enumerate(rig.names):
                p = rig.parents[j]
                if name in ("neck", "upperarm_L", "upperarm_R") and name not in wanted:
                    grow[j] = 1.0
                elif p >= 0 and name not in wanted and name != "spine":
                    grow[j] = grow[p]
                if p >= 0:
                    at[j] = add(at[p], mul(sub(rig.world[j], rig.world[p]), grow[p]))
        out = []
        for point, row in zip(self.body.points, self.body.weights):
            new = (0.0, 0.0, 0.0)
            total = sum(row.values())
            for j, w in row.items():
                new = add(new, mul(add(at[j], mul(sub(point, rig.world[j]), grow[j])), w / total))
            out.append(new)
        self.body.points, rig.world = out, at

    def item(self, kind: str, name: str) -> dict:
        found = {i["id"]: i for i in self.body.catalog[kind]}
        if name not in found:
            raise InputError(f"no {kind} {name!r}; there are {', '.join(found)}")
        return found[name]

    def file(self, name: str) -> int:
        path = self.body.folder / "textures" / name
        return self.sheet.picture(path.stem, path.read_bytes())

    def along(self, joint: str, following: str, point) -> float:
        a, b = self.rig.world[self.rig[joint]], self.rig.world[self.rig[following]]
        way = sub(b, a)
        return dot(sub(point, a), way) / dot(way, way)

    def area(self, name: str, low, high):
        """A test for the points an area covers. low and high cut a limb: 0 its start, 1 its end."""
        rig, points = self.rig, self.body.points
        owner = [rig.names[max(row, key=row.get)] for row in self.body.weights]

        def level(i, joint, following, *cuts):
            """How far to move point i along a limb to reach the nearest cut."""
            a, b = (rig.world[rig[f"{j}_{owner[i][-1]}"]] for j in (joint, following))
            t = self.along(f"{joint}_{owner[i][-1]}", f"{following}_{owner[i][-1]}", points[i])
            cut = min(cuts, key=lambda c: abs(c - t))
            return mul(sub(b, a), cut - t) if abs(cut - t) < 0.14 else None

        def limb(joint, following, a, b):
            a, b = low if low is not None else a, high if high is not None else b

            def test(i):
                own = owner[i]
                return own[:-2] == joint and a <= self.along(
                    f"{joint}_{own[-1]}", f"{following}_{own[-1]}", points[i]) <= b
            test.snap = lambda i: level(i, joint, following, a, b) if owner[i][:-2] == joint \
                else None
            return test

        def height(joint):
            return rig.world[rig[joint]][1]
        hips, chest, neck = height("hips"), height("chest"), height("neck")
        torso = ("hips", "spine", "chest", "clavicle_L", "clavicle_R", "neck")

        def trunk(a, b, arms=0.0, legs=0.0):
            def test(i):
                own, y = owner[i], points[i][1]
                if own in torso:
                    return a <= y <= b
                side = own[-1]
                if own.startswith(("upperarm", "forearm")) and arms:
                    t = self.along(f"upperarm_{side}", f"hand_{side}", points[i])
                    return t <= arms
                if own.startswith(("thigh", "shin")) and legs:
                    return self.along(f"thigh_{side}", f"foot_{side}", points[i]) <= legs
                return False

            def snap(i):
                own, y = owner[i], points[i][1]
                if own in torso:
                    near = min((a, b), key=lambda c: abs(c - y))
                    return (0, near - y, 0) if abs(near - y) < 0.02 * self.height else None
                if own.startswith(("upperarm", "forearm")) and arms:
                    return level(i, "upperarm", "hand", arms)
                return level(i, "thigh", "foot", legs) if own.startswith(("thigh", "shin")) \
                    and legs else None
            test.snap = snap
            return test
        waist, collar = hips + (chest - hips) * 0.25, neck + (height("head") - neck) * 0.15
        head = self.head_box()

        def helmet(i):
            if owner[i] not in ("head", "jaw") and not owner[i].startswith("eye"):
                return False
            x, y, z = head(points[i])
            return not (z > 0.35 and y < 0.72 and abs(x) < 0.72) and y > 0.12

        def beard(i):
            if owner[i] not in ("head", "jaw"):
                return False
            x, y, z = head(points[i])
            mouth = abs(x) < 0.34 and y > 0.17
            return y < 0.36 and z > -0.05 and not mouth and (z > 0.15 or y > 0.04)

        makers = {
            "chest": lambda: trunk(waist, collar), "vest": lambda: trunk(waist, collar, 0.06),
            "shirt": lambda: trunk(hips * 0.98, collar, high or 0.9),
            "tee": lambda: trunk(hips * 0.98, collar, high or 0.28),
            "trousers": lambda: trunk(0, waist, legs=high or 0.98),
            "shorts": lambda: trunk(0, waist, legs=high or 0.42),
            "belt": lambda: trunk(waist - 0.02 * self.height, waist + 0.02 * self.height),
            "shoulders": lambda: limb("upperarm", "forearm", -0.6, 0.42),
            "bracers": lambda: limb("forearm", "hand", 0.2, 0.96),
            "thighs": lambda: limb("thigh", "shin", 0.3, 0.9),
            "greaves": lambda: limb("shin", "foot", 0.02, 0.9),
            "helmet": lambda: helmet,
            "beard": lambda: beard,
            "gloves": lambda: lambda i: owner[i].startswith(
                ("hand", "thumb", "index", "middle", "ring", "little")),
            "boots": lambda: limb("shin", "foot", 0.4, 1.0)}
        if name not in makers:
            raise InputError(f"cover area must be one of {', '.join(makers)}")
        return makers[name]()

    def head_box(self):
        """Head coordinates: x and z from -1 to 1 across it, y from 0 at the chin to 1 on top."""
        rows = [p for i, p in enumerate(self.body.points[:self.skin_count()])
                if self.rig.names[max(self.body.weights[i], key=self.body.weights[i].get)]
                in ("head", "jaw")]
        low = [min(p[a] for p in rows) for a in range(3)]
        high = [max(p[a] for p in rows) for a in range(3)]
        return lambda p: ((2 * p[0] - low[0] - high[0]) / (high[0] - low[0]),
                          (p[1] - low[1]) / (high[1] - low[1]),
                          (2 * p[2] - low[2] - high[2]) / (high[2] - low[2]))

    def links(self) -> list[set]:
        """The neighbours of every point of the body, worked out once."""
        if not self.near:
            self.near = self.body.skin_surface(set()).neighbours()
        return self.near
