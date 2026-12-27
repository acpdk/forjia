"""One frame of a sprite, drawn pixel by pixel from its posed parts. Not a command."""

from __future__ import annotations

import itertools
import math

from sprite_sheet import LEVELS, InputError
from sprite_spec import numbers, pixel_colour

OUTLINE = 0           # the shade an outline takes from the colour it borders
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


class Pose:
    """Where each bone stands in one frame. Spec units are pixels, Y up, pivot at 0, 0."""

    def __init__(self, bones: dict, frame: dict) -> None:
        self.at: dict[str | None, tuple] = {None: ((0.0, 0.0), 0.0, (1.0, 1.0), (0.0, 0.0))}
        for name, bone in bones.items():
            joint, parent = bone["at"], bone.get("parent")
            here, turn, scale, rest = self.at[parent]
            local = ((joint[0] - rest[0]) * scale[0], (joint[1] - rest[1]) * scale[1])
            x, y = rotate(local, turn)
            shift = frame["move"].get(name, (0, 0))
            size = frame["scale"].get(name, (1, 1))
            self.at[name] = ((here[0] + x + shift[0], here[1] + y + shift[1]),
                             turn + frame["rot"].get(name, 0.0),
                             (scale[0] * size[0], scale[1] * size[1]), tuple(joint))

    def world(self, bone, point) -> tuple[float, float]:
        here, turn, scale, rest = self.at[bone]
        x, y = rotate(((point[0] - rest[0]) * scale[0], (point[1] - rest[1]) * scale[1]), turn)
        return here[0] + x, here[1] + y

    def turn(self, bone) -> float:
        return self.at[bone][1]

    def scale(self, bone) -> tuple[float, float]:
        return self.at[bone][2]


def rotate(point, degrees: float) -> tuple[float, float]:
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return point[0] * c - point[1] * s, point[0] * s + point[1] * c


def read_bones(spec: dict) -> dict:
    out: dict[str, dict] = {}
    for name, value in spec.get("bones", {}).items():
        value = value if isinstance(value, dict) else {"at": value}
        if value.get("parent") is not None and value["parent"] not in out:
            raise InputError(f"bone {name}: its parent must be listed first")
        out[name] = {"at": tuple(numbers(value.get("at"), f"bone {name}", 2)),
                     "parent": value.get("parent")}
    return out


def cover(part: dict, pose: Pose):
    """(bounds, test) of a posed part; test(x, y) gives the surface normal there or None."""
    bone, kind = part.get("bone"), part["shape"]
    if kind == "ellipse":
        cx, cy = pose.world(bone, part["at"])
        sx, sy = pose.scale(bone)
        rx, ry = part["r"][0] * sx, part["r"][1] * sy
        angle = pose.turn(bone) + part.get("rot", 0)
        reach = max(rx, ry)

        def ellipse(x, y):
            u, v = rotate((x - cx, y - cy), -angle)
            u, v = u / rx, v / ry
            d = u * u + v * v
            return (*rotate((u, v), angle), math.sqrt(1 - d)) if d <= 1 else None
        return (cx - reach, cy - reach, cx + reach, cy + reach), ellipse
    if kind == "limb":
        sx = sum(pose.scale(bone)) / 2
        points = [(*pose.world(bone, p[:2]), p[2] * sx) for p in part["path"]]

        def limb(x, y):
            best = None
            for (ax, ay, ar), (bx, by, br) in itertools.pairwise(points):
                dx, dy = bx - ax, by - ay
                t = ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1.0)
                t = min(1.0, max(0.0, t))
                r = ar + (br - ar) * t
                u, v = (x - ax - dx * t) / r, (y - ay - dy * t) / r
                d = u * u + v * v
                if d <= 1 and (best is None or d < best[0]):
                    best = (d, u, v)
            return (best[1], best[2], math.sqrt(1 - best[0])) if best else None
        most = max(p[2] for p in points)
        return (min(p[0] for p in points) - most, min(p[1] for p in points) - most,
                max(p[0] for p in points) + most, max(p[1] for p in points) + most), limb
    points = [pose.world(bone, p) for p in part["points"]]
    bevel = max(0.01, float(part.get("bevel", 2)))

    def poly(x, y):
        inside, near = False, (1e9, 0.0, 0.0)
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                inside = not inside
            dx, dy = bx - ax, by - ay
            t = min(1.0, max(0.0, ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1)))
            ex, ey = ax + dx * t - x, ay + dy * t - y
            d = math.hypot(ex, ey)
            if d < near[0]:
                near = (d, ex, ey)
        if not inside:
            return None
        lean = max(0.0, 1 - near[0] / bevel) * 0.85
        size = near[0] or 1.0
        return near[1] / size * lean, near[2] / size * lean, math.sqrt(1 - lean * lean)
    return (min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)), poly


def shade_level(normal, light, part: dict, x: int, y: int) -> int:
    if part.get("flat"):
        return max(0, min(LEVELS - 1, 3 + int(part.get("shade", 0))))
    lit = normal[0] * light[0] + normal[1] * light[1] + normal[2] * light[2]
    value = 1.6 + lit * 2.1
    if part.get("dither"):
        value += (BAYER[y % 4][x % 4] / 15 - 0.5) * 0.8
    return max(1, min(LEVELS - 1, int(value) + int(part.get("shade", 0))))


def light_of(spec: dict) -> tuple[float, float, float]:
    lx, ly = numbers(spec.get("light", [-1, 1]), "light", 2)
    size = math.sqrt(lx * lx + ly * ly + 1.2)
    return lx / size, ly / size, math.sqrt(1.2) / size


def draw(spec: dict, pose: Pose, clip: str | None) -> list[list]:
    """One frame as rows of (colour name, shade) or None."""
    width, height = spec["size"]
    px, py = spec["pivot"]
    light = light_of(spec)
    cells: list[list] = [[None] * width for _ in range(height)]
    order = sorted(range(len(spec["parts"])), key=lambda i: (spec["parts"][i].get("z", 0), i))
    for i in order:
        part = spec["parts"][i]
        if part.get("only") and clip not in part["only"]:
            continue
        group = part.get("group", f"part{i}")
        if part["shape"] == "pixels":
            if min(pose.scale(part.get("bone"))) < 0.45:
                continue  # a face does not shrink, so it goes when its body flattens
            x0, y0 = pose.world(part.get("bone"), part["at"])
            for dy, row in enumerate(part["rows"]):
                for dx, cell in enumerate(row):
                    x, y = round(px + x0) + dx, round(py - y0) + dy
                    if cell and 0 <= x < width and 0 <= y < height:
                        cells[y][x] = (*pixel_colour(cell, spec, "pixels"), group, True)
            continue
        (left, low, right, high), test = cover(part, pose)
        for y in range(max(0, math.floor(py - high)), min(height, math.ceil(py - low) + 1)):
            for x in range(max(0, math.floor(px + left)), min(width, math.ceil(px + right) + 1)):
                # pixel centres; the pivot pixel's bottom edge is Y 0
                normal = test(x - px, py - y + 0.5)
                if normal:
                    cells[y][x] = (part["colour"], shade_level(normal, light, part, x, y), group,
                                   False)
    return finish(cells, spec)


def finish(cells: list[list], spec: dict) -> list[list]:
    """Drop stray pixels, separate overlapping groups and add the outline."""
    height, width = len(cells), len(cells[0])

    def at(x, y):
        return cells[y][x] if 0 <= x < width and 0 <= y < height else None
    sides = ((1, 0), (-1, 0), (0, 1), (0, -1))
    for y in range(height):
        for x in range(width):
            if cells[y][x] and not cells[y][x][3] and not any(at(x + a, y + b) for a, b in sides):
                cells[y][x] = None
    rank = {}
    for i in sorted(range(len(spec["parts"])), key=lambda i: (spec["parts"][i].get("z", 0), i)):
        rank[spec["parts"][i].get("group", f"part{i}")] = i
    out: list[list] = [[None] * width for _ in range(height)]
    style = spec.get("outline", "colour")
    darkest = min(spec["ramps"], key=lambda n: sum(
        int(spec["ramps"][n][0][i:i + 2], 16) for i in (1, 3, 5)))
    for y in range(height):
        for x in range(width):
            here = cells[y][x]
            if here:
                name, level, group, fixed = here
                if style != "none" and not fixed:
                    # a part behind another one is darker along the edge they share
                    for a, b in sides:
                        other = at(x + a, y + b)
                        if other and not other[3] and other[2] != group \
                                and rank[other[2]] > rank[group]:
                            if style == "ink":
                                name, level = darkest, OUTLINE
                            level = min(level, 1)
                out[y][x] = (name, level)
            elif style != "none":
                near = [at(x + a, y + b) for a, b in sides]
                near = [n for n in near if n]
                if near:
                    out[y][x] = (darkest, OUTLINE) if style in ("dark", "ink") else (
                        max((n[0] for n in near), key=[n[0] for n in near].count), OUTLINE)
    return out
