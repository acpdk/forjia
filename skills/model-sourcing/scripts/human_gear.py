"""The things a character carries."""

from __future__ import annotations

import json

import kit_parts
import model_real
import model_skin
import model_surface
from human_body import linear
from human_clothes import Dressed
from model_math import InputError, add, cross, dot, mul, norm, sub


class Equipped(Dressed):
    """What the character carries, held or fixed to a joint."""

    def grip(self, side: str):
        """Puts a model that stands on its grip along Y into a closed hand."""
        rig = self.rig
        wrist, middle, first, last = (rig.world[rig[f"{j}_{side}"]] for j in (
            "hand", "middle1", "index1", "little1"))
        up = norm(sub(first, last))
        out = sub(middle, wrist)
        ahead = norm(sub(out, mul(up, dot(out, up))))
        across = cross(up, ahead)
        palm = mul(across, (-1 if side == "L" else 1) * 0.02 * self.height)
        if palm[1] > 0:
            palm = mul(palm, -1)
        centre = add(add(wrist, mul(out, 0.95)), palm)
        return lambda p: add(centre, add(add(mul(across, p[0]), mul(up, p[1])), mul(ahead, p[2])))

    def gear(self, parts: list) -> None:
        """model_kit.py parts on the character's joints, with that tool's PBR surfaces."""
        colours = self.palette
        colours.materials = model_real.Materials(self.spec.get("materials", {}), None,
                                                 self.texture, 1)
        kit = kit_parts.Assembly(colours, self.rig)
        kit.shading = "smooth"
        for i, part in enumerate(parts):
            part = dict(part)
            held, joint = part.pop("hold", None), None
            if held not in (None, "L", "R"):
                raise InputError(f"gear {i}: hold is L or R")
            outer = self.grip(held) if held else None
            if held:
                joint = f"hand_{held}"
            kit.add_part(part, f"gear {i} ({part.get('note', part.get('shape'))})", colours,
                         outer, joint)
        groups: dict[str, list] = {}
        for tri in kit.mesh.tris:
            groups.setdefault(colours.surfaces[tri[3]][0], []).append(tri)
        merged: dict[tuple, tuple] = {}
        for key, tris in groups.items():
            surface, stem, glow = key.split("|")
            alike = (surface, json.dumps(colours.materials.entries[key], sort_keys=True),
                     stem if glow or surface == "gem" else "")
            merged.setdefault(alike, (key, []))[1].extend(tris)
        pictures: dict = {}
        for key, tris in merged.values():
            self.gear_material(key, tris, pictures)

    def gear_material(self, key: str, tris: list, pictures: dict) -> None:
        colours, sheet = self.palette, self.sheet
        surface, stem, glow = key.split("|")
        entry = colours.materials.entries[key]
        metal = entry.get("metal", model_surface.SURFACES.get(surface, (1, 0, 0))[1])
        shades = {t[3]: linear(colours.surfaces[t[3]][1]) for t in tris}
        factor = tuple(max(1e-3, *(s[a] for s in shades.values())) for a in range(3))
        tile = float(entry.get("tile", model_surface.SURFACES.get(surface, (1.0,))[0]))
        sheet.doc["materials"].append(model_real.material(
            f"M_{self.name}_gear_{stem.strip('#')}", surface, entry, factor, glow, metal,
            colours.materials, sheet.doc, sheet.out, pictures))
        index, order, store = {}, [], [[], [], [], [], [], []]
        for a, b, c, shade, weights, normals, uvs, _ in tris:
            tint = tuple(min(65535, round(s / f * 65535)) for s, f in zip(shades[shade], factor))
            for p, row, n, (u, v, around) in zip((a, b, c), weights, normals, uvs):
                u = u * max(1, round(around / tile)) if around else u / tile
                joints, shares = model_skin.four({j: w for j, w in row if w > 0})
                vertex = (p, n, (u, -v / tile), (*tint, 65535), joints, shares)
                if vertex not in index:
                    index[vertex] = len(store[0])
                    for column, value in zip(store, vertex):
                        column.append(value)
                order.append(index[vertex])
        sheet.triangle_count += len(tris)
        sheet.write(len(sheet.doc["materials"]) - 1, order, *store)
