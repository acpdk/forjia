"""The MakeHuman base mesh, its shape controls and the joints of a game."""

from __future__ import annotations

import json
from pathlib import Path

import model_packs as packs
import model_real
from model_math import InputError, mul
from model_mesh import Rig
from model_skin import Surface

# game joint: (parent, source joint whose head places it)
JOINTS = [("hips", None, "root"), ("spine", "hips", "spine04"), ("chest", "spine", "spine02"),
          ("neck", "chest", "neck01"), ("head", "neck", "head"), ("jaw", "head", "jaw")]
for _s in "LR":
    JOINTS += [(f"eye_{_s}", "head", f"eye.{_s}"), (f"clavicle_{_s}", "chest", f"clavicle.{_s}"),
               (f"upperarm_{_s}", f"clavicle_{_s}", f"upperarm01.{_s}"),
               (f"forearm_{_s}", f"upperarm_{_s}", f"lowerarm01.{_s}"),
               (f"hand_{_s}", f"forearm_{_s}", f"wrist.{_s}")]
    for _n, _f in enumerate(("thumb", "index", "middle", "ring", "little"), 1):
        for _k in (1, 2, 3):
            JOINTS.append((f"{_f}{_k}_{_s}", f"{_f}{_k - 1}_{_s}" if _k > 1 else f"hand_{_s}",
                           f"finger{_n}-{_k}.{_s}"))
    JOINTS += [(f"thigh_{_s}", "hips", f"upperleg01.{_s}"),
               (f"shin_{_s}", f"thigh_{_s}", f"lowerleg01.{_s}"),
               (f"foot_{_s}", f"shin_{_s}", f"foot.{_s}"),
               (f"toe_{_s}", f"foot_{_s}", f"toe2-1.{_s}")]

# two points of the body and their distance when a garment was made, for each axis: how much a
# garment that names none of its own grows with the body
FIT = ((5399, 11998, 1.434), (791, 881, 2.4098), (962, 5320, 2.0001))
TAKES = {"spine05": "spine", "spine04": "spine", "spine03": "spine", "spine02": "chest",
         "spine01": "chest"}


class Body:
    """The MakeHuman base mesh, shaped, with the joints of a game."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder / "assets"
        self.meta, self.data = packs.read_pack(self.folder / "base.pack")
        self.catalog = json.loads((self.folder / "catalog.json").read_text(encoding="utf-8"))
        flat = self.data["positions"]
        self.points = [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]
        self.targets = None

    def morph(self, weights: dict[str, float]) -> None:
        if self.targets is None:
            self.targets = packs.read_pack(self.folder / "targets.pack")
        meta, data = self.targets
        moved = [list(p) for p in self.points]
        for name, weight in weights.items():
            if name not in meta["targets"]:
                raise InputError(f"no body shape {name!r}")
            first, count, size = meta["targets"][name]
            size *= weight
            stop = first + count
            place = x = y = z = 0
            for di, xl, xh, yl, yh, zl, zh in zip(*(data[k][first:stop] for k in (
                    "idx", "xlo", "xhi", "ylo", "yhi", "zlo", "zhi"))):
                place += di
                x, y, z = x + xl + (xh << 8) & 65535, y + yl + (yh << 8) & 65535, \
                    z + zl + (zh << 8) & 65535
                p = moved[place]
                p[0] += (x - 65536 if x > 32767 else x) * size
                p[1] += (y - 65536 if y > 32767 else y) * size
                p[2] += (z - 65536 if z > 32767 else z) * size
        self.points = [tuple(p) for p in moved]

    def spot(self, joint: str) -> tuple:
        bone = self.bones[joint]
        verts = self.meta["joints"][bone["head"]]
        return mul(tuple(map(sum, zip(*(self.points[v] for v in verts)))), 1 / len(verts))

    def rig(self) -> Rig:
        """The game's joints, and every point's weights on them."""
        self.bones = {b["name"]: b for b in self.meta["bones"]}
        rig = Rig()
        for name, parent, source in JOINTS:
            rig.joint(name, self.spot(source), parent)
        owner = {source: rig[name] for name, _, source in JOINTS}
        owner.update({s: rig[n] for s, n in TAKES.items()})

        def find(bone):
            while bone not in owner:
                bone = self.bones[bone]["parent"]
            return owner[bone]
        table = [find(b["name"]) for b in self.meta["bones"]]
        starts, which, values = self.data["wOff"], self.data["wBone"], self.data["wVal"]
        self.weights = []
        for v in range(len(self.points)):
            row: dict[int, float] = {}
            for k in range(starts[v], starts[v + 1]):
                j = table[which[k]]
                row[j] = row.get(j, 0) + values[k]
            self.weights.append(row or {0: 1.0})
        return rig

    def skin_surface(self, hidden: set) -> Surface:
        fv, ft, uv = self.data["faceVerts"], self.data["faceUVs"], self.data["uvs"]
        faces, corners = [], []
        for i in range(0, len(fv), 4):
            face = tuple(fv[i:i + 4])
            if not hidden.intersection(face):
                faces.append(face)
                corners.append(tuple(ft[i:i + 4]))
        return Surface(self.points, faces, self.weights,
                       [(uv[i], 1 - uv[i + 1]) for i in range(0, len(uv), 2)], corners)

    def fitted(self, file: str) -> tuple[Surface, set, dict]:
        """A garment, hair or eye mesh wrapped on this body."""
        meta, d = packs.read_pack(self.folder / file)
        grow = []
        for axis, (own, usual) in enumerate(zip(meta["scale"], FIT)):
            first, second, size = own or usual
            grow.append(abs(self.points[first][axis] - self.points[second][axis]) / size)
        points, weights = [], []
        refs, shares, offs = d["refs"], d["weights"], d["offsets"]
        for i in range(0, len(refs), 3):
            at, row = [0.0, 0.0, 0.0], {}
            for k in range(3):
                share = shares[i + k]
                if share:
                    p = self.points[refs[i + k]]
                    for a in range(3):
                        at[a] += p[a] * share
                    for j, w in self.weights[refs[i + k]].items():
                        row[j] = row.get(j, 0) + w * max(share, 0)
            points.append(tuple(at[a] + offs[i + a] * grow[a] for a in range(3)))
            weights.append(row)
        faces, corners, at = [], [], 0
        for size in d["faceSizes"]:
            faces.append(tuple(d["faceVerts"][at:at + size]))
            corners.append(tuple(d["faceUVs"][at:at + size]))
            at += size
        uv = d["uvs"]
        faces, corners = zip(*((f[:3], c[:3]) if len(set(f)) == 3 else (f, c)
                               for f, c in zip(faces, corners)))
        surface = Surface(points, list(faces), weights,
                          [(uv[i], 1 - uv[i + 1]) for i in range(0, len(uv), 2)], list(corners))
        return surface, set(d["deleteVerts"]), meta


def thirds(value: float, low: str, mid: str, high: str) -> list[tuple[str, float]]:
    return [(low, 1 - 2 * value), (mid, 2 * value)] if value < 0.5 else \
        [(mid, 2 - 2 * value), (high, 2 * value - 1)]


def macro(look: dict) -> dict[str, float]:
    """MakeHuman's main shape: every mix of sex, age, build and origin, by its share."""
    years, male = look["age"], look["male"]
    if years < 25:
        young = max(0.0, (years - 10) / 15)
        ages = [("child", 1 - young), ("young", young)]
    else:
        old = min(1.0, (years - 25) / 65)
        ages = [("young", 1 - old), ("old", old)]
    out: dict[str, float] = {}
    total = sum(look["origin"].values())
    for sex, s in (("female", 1 - male), ("male", male)):
        for age, a in ages:
            for origin, o in look["origin"].items():
                out[f"macrodetails/{origin}-{sex}-{age}"] = s * a * o / total
            for muscle, m in thirds(look["muscle"], "minmuscle", "averagemuscle", "maxmuscle"):
                for weight, w in thirds(look["weight"], "minweight", "averageweight", "maxweight"):
                    share, build = s * a * m * w, f"{sex}-{age}-{muscle}-{weight}"
                    out[f"macrodetails/universal-{build}"] = share
                    ideal = look["proportions"] * 2 - 1
                    kind = "idealproportions" if ideal > 0 else "uncommonproportions"
                    out[f"macrodetails/proportions/{build}-{kind}"] = share * abs(ideal)
    return {k: v for k, v in out.items() if v > 1e-4}


def swap(target: str | None) -> str | None:
    if not target:
        return target
    folder, name = target.rsplit("/", 1)
    return f"{folder}/{ {'l-': 'r-', 'r-': 'l-'}.get(name[:2], name[:2])}{name[2:]}"


def linear(value: str) -> tuple:
    return model_real.linear(value)


def number(spec: dict, key: str, default: float, low: float, high: float) -> float:
    value = spec.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise InputError(f"{key} must be a number from {low:g} to {high:g}")
    return float(value)


def share(spec: dict, key: str, default: float) -> float:
    return number(spec, key, default, 0, 1)
