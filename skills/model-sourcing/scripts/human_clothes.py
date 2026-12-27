"""Skin, eyes, hair and clothes on a shaped body."""

from __future__ import annotations

import model_surface
from human_body import linear, number
from human_figure import Figure
from model_math import InputError, add, cross, dot, mul, sub
from model_skin import Surface

COVER_KEYS = {"area", "colour", "surface", "out", "depth", "smooth", "from", "to", "note", "mirror",
              "rough", "metal", "bump"}

# the usual colour of each kind of skin picture; skin_colour is divided by it
TONES = {"caucasian": "#d3a78a", "asian": "#cd9f7d", "african": "#663d2b"}


class Dressed(Figure):
    """What covers the body: skin, eyes, hair and clothes."""

    def wear(self, kind: str, name: str, colour: str | None = None, **more) -> None:
        item = self.item(kind, name)
        surface, hidden, _ = self.body.fitted(item["file"])
        self.hidden |= hidden
        if kind == "hats":  # hair above the band would come out through the hat
            rows = sorted(p[1] for p in surface.points)
            self.band = rows[len(rows) // 3]
        if kind == "hair" and self.band is not None:
            surface = under(surface, self.band)
        look = item["material"]
        picture = look.get("solid") or look.get("dye") if colour else look.get("diffuse")
        settings = {"mask": 0.4 if look["alpha"] == "mask" else None, "both": look["doubleSided"]}
        if picture or look.get("diffuse"):
            settings["base"] = self.file(picture or look["diffuse"])
        if look.get("normal"):
            settings["normal"] = self.file(look["normal"])
        self.sheet.add(surface, self.sheet.material(
            name, linear(self.palette.hex(colour) if colour else look["color"]),
            look["roughness"], look["metalness"], **{**settings, **more}))

    def eyes(self) -> None:
        surface, _, _ = self.body.fitted(self.body.catalog["eyeMesh"])
        look = self.item("eyes", self.spec.get("eyes", "darkbrown"))["material"]
        more = {}
        if self.spec.get("eye_glow"):
            more["glow"] = linear(self.palette.hex(self.spec["eye_glow"]))
        self.sheet.add(surface, self.sheet.material(
            "eyes", rough=0.12, base=self.file(look["diffuse"]), mask=0.5, **more))

    def skin_look(self) -> tuple:
        """The skin's picture file, its tint and its roughness."""
        spec = self.spec
        age = "young" if self.age < 38 else "middleage" if self.age < 62 else "old"
        name = spec.get("skin") or f"{age}_{self.origin}_{'fe' if self.male < 0.5 else ''}male"
        look = self.item("skins", name)["material"]
        shaved = "bare" if not spec.get("hair") and look.get("bare") else "diffuse"
        colour = spec.get("skin_colour")
        tint = (1.0, 1.0, 1.0)
        if colour:
            tone = next((t for k, t in TONES.items() if k in name), TONES["caucasian"])
            tint = tuple(a / b for a, b in zip(linear(self.palette.hex(colour)), linear(tone)))
            tint = mul(tint, 1 / max(1.0, *tint))
        return look[shaved], tint, number(spec, "skin_rough", 0.52, 0.05, 1)

    def skin(self) -> None:
        picture, tint, rough = self.skin_look()
        self.sheet.add(self.body.skin_surface(self.hidden), self.sheet.material(
            "skin", tint, rough, base=self.file(picture)))

    def cover(self, cover: dict) -> None:
        unknown = set(cover) - COVER_KEYS
        if unknown or "area" not in cover:
            raise InputError(f"a cover has {', '.join(sorted(COVER_KEYS))}")
        area = cover["area"]
        if area in ("trousers", "shorts") and number(cover, "to", 1, 0, 1) < 0.25:
            raise InputError(f"cover {area}: 'to' is at least 0.25 of the leg")
        inside = self.area(area, cover.get("from"), cover.get("to"))
        whole = self.body.skin_surface(set())
        whole.points = list(whole.points)
        good = [inside(i) for i in range(len(whole.points))]
        # clothes may lie where the body is already hidden, so they are cut from the whole body
        faces = [f for f in whole.faces if sum(good[i] for i in f) * 2 > len(f)]
        snap = getattr(inside, "snap", None)
        if snap:  # a cut across a limb follows a straight line, not the edges of the mesh
            for i in {i for e in Surface([], faces, []).border() for i in e}:
                whole.points[i] = add(whole.points[i], snap(i) or (0, 0, 0))
        keep = set(faces)
        surface = whole.part(keep.__contains__)
        if not surface.faces:
            raise InputError(f"cover {area}: nothing left between 'from' and 'to'")
        near = self.links()
        covered = {i for i in range(len(good)) if good[i]}
        for _ in range(2):  # the skin still reaches two rows under the edge
            covered = {i for i in covered if near[i] <= covered}
        helmet = area == "helmet"
        ears: set[int] = set()
        if helmet:  # the face shows the skin beside its edge; only the crown and the ears must go
            head = self.head_box()
            ears = {i for i in covered if abs(head(whole.points[i])[0]) > 0.76
                    and head(whole.points[i])[2] < 0.3}
            covered = ears | {i for i in covered if head(whole.points[i])[1] > 0.8}
        self.hidden |= covered
        cloth = area in ("shirt", "tee", "trousers", "shorts", "gloves")
        size = self.height / 1.8
        rounds = 2 if cloth else 40 if helmet else 8
        body, outward = surface.points, surface.normals()
        surface.smooth(int(number(cover, "smooth", rounds, 0, 60)))
        flat = {whole.points[i] for i in ears}
        surface.points = [
            p if q in flat else sub(p, mul(n, min(0.0, dot(sub(p, q), n))))  # never into the body
            for p, q, n in zip(surface.points, body, outward)]
        ring = surface.neighbours()
        loose = [i for i, q in enumerate(body) if q in flat]
        for _ in range(60 if loose else 0):  # a sheet stretched over the ears
            for i in loose:
                surface.points[i] = mul(tuple(map(sum, zip(*(surface.points[k] for k in ring[i])))),
                                        1 / len(ring[i]))
        surface.thicken(number(cover, "out", 0.007 if cloth else 0.018, 0.001, 0.2) * size,
                        number(cover, "depth", 0.006 if cloth else 0.012, 0.001, 0.2) * size)
        name = cover.get("colour", "main")
        kind = cover.get("surface", "cloth" if cloth else "fur" if area == "beard"
                         else "metal")
        if kind not in model_surface.SURFACES:
            raise InputError(f"cover {area}: surface is one of {', '.join(model_surface.SURFACES)}")
        self.boxed(surface, model_surface.SURFACES[kind][0])
        colour = linear(self.palette.hex(name))
        surface.colours = [colour] * len(surface.points)
        look = (kind, number(cover, "rough", 1.0, 0, 1),
                number(cover, "metal", float(model_surface.SURFACES[kind][1]), 0, 1),
                number(cover, "bump", 1.0, 0, 4))
        self.pieces.setdefault(look, []).append((area, surface))

    def sew(self) -> None:
        """Covers of one surface become one mesh: every material is one more draw call."""
        for (kind, rough, metal, bump), pieces in self.pieces.items():
            whole = Surface([], [], [], [], [], [])
            for _, piece in pieces:
                first, first_uv = len(whole.points), len(whole.uvs)
                whole.points += piece.points
                whole.weights += piece.weights
                whole.colours += piece.colours
                whole.uvs += piece.uvs
                whole.faces += [tuple(i + first for i in f) for f in piece.faces]
                whole.corners += [tuple(i + first_uv for i in f) for f in piece.corners]
            name = "_".join(dict.fromkeys(area for area, _ in pieces))
            self.sheet.add(whole, self.sheet.material(
                f"{name}_{kind}", rough=rough, metal=metal, both=True, bump=bump,
                **self.surface_maps(kind)))

    def surface_maps(self, kind: str) -> dict:
        if kind not in self.surfaces:
            made = {} if kind in ("plain", "glass") else model_surface.maps(kind, self.texture)
            self.surfaces[kind] = {
                {"colour": "base"}.get(k, k): self.sheet.picture(f"{kind}_{k}", data)
                for k, (data, _) in made.items()}
        return self.surfaces[kind]

    @staticmethod
    def boxed(surface: Surface, tile: float) -> None:
        """Texture coordinates from the side each face looks to, in metres over the tile."""
        surface.uvs, surface.corners = [], []
        index: dict[tuple, int] = {}
        for face in surface.faces:
            a, b, c = (surface.points[i] for i in face[:3])
            n = cross(sub(b, a), sub(c, a))
            side = 0 if abs(n[0]) > abs(n[2]) else 2
            row = []
            for i in face:
                p = surface.points[i]
                key = (i, side)
                if key not in index:
                    index[key] = len(surface.uvs)
                    surface.uvs.append((p[2 - side] / tile, -p[1] / tile))
                row.append(index[key])
            surface.corners.append(tuple(row))


def under(surface: Surface, height: float) -> Surface:
    """The faces of a surface with every corner below a height."""
    keep = [i for i, f in enumerate(surface.faces)
            if all(surface.points[p][1] < height for p in f)]
    return Surface(surface.points, [surface.faces[i] for i in keep], surface.weights, surface.uvs,
                   [surface.corners[i] for i in keep])
