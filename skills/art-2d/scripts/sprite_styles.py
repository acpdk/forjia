"""Art styles for sprite_kit.py, pixel_tiles.py and pixel_fx.py. Not a command.

Smooth styles draw the same parts and poses as pixel art, but at a multiple of its size with
clean edges: vector, cartoon, illustrated, painterly, papercraft, silhouette and noir. Console
styles keep the pixels and reduce their colours to what a machine could show (style_console.py).
"""

from __future__ import annotations

import math

from sprite_sheet import ramp
from style_fields import dots, mix, noise, part_field, rgb

# ink: line width in sprite pixels; line: colour of that line; shadow: offset paper shadow
SMOOTH = {
    "vector": {"ink": 0.0, "shadow": 0.0}, "cartoon": {"ink": 0.55, "shadow": 0.0},
    "illustrated": {"ink": 0.32, "shadow": 0.0}, "painterly": {"ink": 0.0, "shadow": 0.0},
    "papercraft": {"ink": 0.0, "shadow": 0.9}, "silhouette": {"ink": 0.0, "shadow": 0.0},
    "noir": {"ink": 0.4, "shadow": 0.0}}
CONSOLE = ("handheld", "8-bit", "16-bit")
STYLES = ("pixel", *SMOOTH, *CONSOLE)

# families of art-style-profiles that have another name here
FAMILIES = {
    "pixel-art": "pixel", "hd-2d": "pixel", "voxel": "pixel", "retro-3d": "pixel",
    "vector-flat": "vector", "low-poly": "vector", "illustrated-2d": "illustrated",
    "toon": "cartoon", "anime-3d": "cartoon", "hand-painted": "painterly",
    "painterly-3d": "painterly", "stylized-realism": "painterly", "realistic": "painterly",
    "retro-console": "16-bit"}
INK = (24, 20, 30)
NIGHT = (18, 20, 34)


class Painter:
    """The colour of a point of a part in one style."""

    def __init__(self, style: str, palette: dict, light, accent=()) -> None:
        self.style, self.light, self.accent = style, light, set(accent)
        self.ramps = {name: [rgb(c) for c in ramp(value.lower())]
                      for name, value in palette.items()}
        self.grey = {name: (r[3][0] * 0.3 + r[3][1] * 0.59 + r[3][2] * 0.11) / 255
                     for name, r in self.ramps.items()}
        brightest = max(self.grey, key=self.grey.get)
        self.rim = mix(self.ramps[brightest][4], (255, 214, 150), 0.45)

    def tone(self, name: str, level: float) -> tuple:
        """A shade between the five of a ramp, 0 darkest to 4."""
        level = min(4.0, max(0.0, level))
        k = min(3, int(level))
        return mix(self.ramps[name][k], self.ramps[name][k + 1], level - k)

    def fixed(self, name: str, level: int) -> tuple:
        if self.style == "silhouette":
            return self.rim  # eyes and marks are the only light inside the shape
        if self.style == "noir" and name not in self.accent:
            return (244, 241, 232) if self.grey[name] * (0.4 + level * 0.2) > 0.4 else (12, 12, 16)
        return self.ramps[name][level]

    def ink(self, name: str) -> tuple:
        if self.style == "cartoon":
            return mix(self.ramps[name][0], INK, 0.65)
        return (12, 12, 16) if self.style == "noir" else mix(self.ramps[name][0], (60, 40, 40), .3)

    def paint(self, part: dict, d: float, nx: float, ny: float, x: float, y: float) -> tuple:
        name, shade, flat = part["colour"], float(part.get("shade", 0)), part.get("flat")
        style, light = self.style, self.light
        flat_size = nx * nx + ny * ny
        nz = math.sqrt(max(0.0, 1 - flat_size))
        lit = nx * light[0] + ny * light[1] + nz * light[2]
        if style == "vector":
            return self.tone(name, 3 + shade * 0.7 - (0.8 if lit < 0.28 and not flat else 0))
        if style == "cartoon":
            level = 3.0 if flat or lit > 0.3 else 1.9
            if not flat and lit > 0.93 and part["shape"] != "poly":
                level = 3.75
            return self.tone(name, level + shade * 0.6)
        if style == "illustrated":  # washes that pool at the edge, on paper
            level = 2.3 + (0.6 if flat else 1.25 * lit) + shade * 0.5
            level += (noise(x * 0.45, y * 0.45) - 0.5) * 0.9
            colour = mix(self.tone(name, level), (250, 240, 220), 0.10)
            pool = max(0.0, 1 + d / 0.8)
            grain = 0.94 + 0.12 * noise(x * 3.1, y * 3.1)
            return tuple(c * grain for c in mix(colour, self.ramps[name][1], 0.34 * pool))
        if style == "painterly":  # slanted strokes of a few loaded tones
            u, v = x * 0.8 + y * 0.6, y * 0.8 - x * 0.6
            stroke = noise(u * 0.35, v * 1.5) * 0.65 + noise(u * 0.9 + 9, v * 3.4) * 0.35
            level = 1.35 + (1.4 if flat else 2.2 * lit) + shade * 0.6 + (stroke - 0.5) * 1.35
            warm = (255, 196, 130) if lit > 0.6 else (70, 80, 150)
            return mix(self.tone(name, round(level * 3) / 3), warm, 0.08)
        if style == "papercraft":
            colour = self.tone(name, 3 + shade * 0.45)
            fibre = 0.95 + 0.07 * noise(x * 2.2, y * 2.2) + 0.04 * noise(x * 6, y * 1.5)
            if d > -0.32:
                colour = mix(colour, (255, 252, 244), 0.5)
            return tuple(c * fibre for c in colour)
        if style == "silhouette":
            size = math.sqrt(flat_size) or 1.0
            facing = (nx * light[0] + ny * light[1]) / size
            edge = min(1.0, max(0.0, 1 + d / 0.9))
            depth = mix(NIGHT, (52, 58, 88), 0.35 * max(0.0, -shade))
            return mix(depth, self.rim, edge * min(1.0, max(0.0, facing - 0.1) * 2.2))
        value = (0.55 if flat else 0.25 + 0.6 * lit) * (0.35 + 0.9 * self.grey[name]) + shade * .06
        if name in self.accent:
            return self.tone(name, 3 if value > 0.3 else 1.6)
        if value > 0.58:
            return (238, 235, 226)
        if value > 0.27:  # hatching between light and dark
            line = (x + y) * 1.15 % 1.0
            return (22, 22, 28) if line < (0.6 - value) * 1.25 else (176, 174, 168)
        return (22, 22, 28)


def draw_frame(spec: dict, pose, clip: str | None, style: str, scale: int, frame: int,
               light) -> list[list[tuple]]:
    """One frame as rows of RGBA at scale times the sprite's size."""
    look = SMOOTH[style]
    painter = Painter(style, spec["palette"], light, spec.get("accent", ()))
    width, height = spec["size"][0] * scale, spec["size"][1] * scale
    px, py = spec["pivot"][0] * scale, spec["pivot"][1] * scale
    red, green, blue = [0.0] * (width * height), [0.0] * (width * height), [0.0] * (width * height)
    alpha = [0.0] * (width * height)
    order = sorted((i for i, p in enumerate(spec["parts"])
                    if not p.get("only") or clip in p["only"]),
                   key=lambda i: (spec["parts"][i].get("z", 0), i))
    groups: dict[str, list] = {}
    for i in order:
        part = spec["parts"][i]
        groups.setdefault(part.get("group", f"part{i}") + ("*" if part["shape"] == "pixels"
                                                          else ""), []).append(part)

    def over(k, colour, a):
        keep = alpha[k] * (1 - a)
        total = a + keep
        red[k] = (colour[0] * a + red[k] * keep) / total
        green[k] = (colour[1] * a + green[k] * keep) / total
        blue[k] = (colour[2] * a + blue[k] * keep) / total
        alpha[k] = total
    boil = frame % 3 * 17.0  # hand-drawn lines move a little from drawing to drawing
    wobble = {"illustrated": 0.5, "painterly": 0.9}.get(style, 0.0)
    margin = look["ink"] + 1.5 / scale + wobble
    for parts in groups.values():
        if parts[0]["shape"] == "pixels":
            for part in parts:
                if min(pose.scale(part.get("bone"))) < 0.45:
                    continue
                for bounds, field, cell in dots(part, pose):
                    name, _, level = cell.partition(":")
                    colour = painter.fixed(name, int(level or 3))
                    for k, x, y in window(bounds, 1.0 / scale, px, py, scale, width, height):
                        a = 0.5 - field(x, y)[0] * scale
                        if a > 0:
                            over(k, colour, min(1.0, a))
            continue
        near: dict[int, float] = {}
        fill: dict[int, tuple] = {}
        for part in parts:
            bounds, field = part_field(part, pose)
            for k, x, y in window(bounds, margin, px, py, scale, width, height):
                d, nx, ny = field(x, y)
                if wobble:
                    d += (noise(x * 0.55 + boil, y * 0.55) - 0.5) * wobble
                if d < near.get(k, margin):
                    near[k] = d
                a = 0.5 - d * scale
                if a <= 0:
                    continue
                colour = painter.paint(part, d, nx, ny, x, y)
                if a < 1 and k in fill:
                    old, b = fill[k]
                    colour, a = mix(old, colour, a), max(a, b)
                fill[k] = (colour, min(1.0, a))
        if look["shadow"]:
            step = round(look["shadow"] * scale)
            soft = 1.6 * scale
            for k, d in near.items():
                at = k + step + step * width
                if at < width * height and k % width + step < width:
                    a = min(1.0, max(0.0, 0.5 - d * soft)) * 0.42
                    if a > 0 and alpha[at] > 0.02:
                        over(at, (30, 24, 40), a * alpha[at])
        if look["ink"]:
            colour = painter.ink(parts[0]["colour"])
            for k, d in near.items():
                wide = look["ink"]
                if style == "illustrated":  # a pencil presses harder in some places
                    wide *= 0.45 + 1.1 * noise(k % width * 0.6 / scale, k // width * 0.6 / scale)
                a = 0.5 - (d - wide) * scale
                if a > 0:
                    over(k, colour, min(1.0, a) * (0.85 if style == "illustrated" else 1.0))
        for k, (colour, a) in fill.items():
            over(k, colour, a)
    return [[(*(min(255, int(c[k] + .5)) for c in (red, green, blue)), int(alpha[k] * 255 + .5))
             if alpha[k] > 0.004 else (0, 0, 0, 0) for k in range(y * width, (y + 1) * width)]
            for y in range(height)]


def window(bounds, margin, px, py, scale, width, height):
    """(index, x, y) of every output pixel within a margin of a box in sprite units."""
    left = max(0, math.floor(px + (bounds[0] - margin) * scale))
    right = min(width - 1, math.ceil(px + (bounds[2] + margin) * scale))
    top = max(0, math.floor(py - (bounds[3] + margin) * scale))
    bottom = min(height - 1, math.ceil(py - (bounds[1] - margin) * scale))
    for row in range(top, bottom + 1):
        # the pivot pixel's bottom edge is Y 0, as in pixel art
        y = (py - row - 0.5) / scale + 1
        for column in range(left, right + 1):
            yield row * width + column, (column + 0.5 - px) / scale - 0.5, y


def ground(painter: Painter, name: str, level: float, d: float, side: str | None, x: float,
           y: float, size: int, waves) -> tuple:
    """The colour of a point of a tile. d: distance to the terrain's edge in sprite pixels;
    waves(x, y, cells): noise that repeats after one tile, so every style stays seamless."""
    style = painter.style
    if style == "vector":
        return painter.tone(name, 2.5 if side == "S" and d < 1.4 else 2.5 + (level - 2) * 0.35)
    if style == "cartoon":
        if d < 0.6:
            return painter.ink(name)
        return painter.tone(name, 3.7 if side == "N" and d < 1.7 else 1.0 + level * 0.65)
    if style == "illustrated":
        grain = waves(x * 2 + y, y * 2 - x, 8) - 0.5
        colour = mix(painter.tone(name, level * 0.7 + 0.8 + grain), (250, 240, 220), 0.1)
        return mix(colour, painter.ramps[name][0], 0.75 if d < 0.4 else max(0, 1 - d / 2) * 0.35)
    if style == "painterly":
        stroke = waves(x + y, 3 * y - 3 * x, 8) * 0.6 + waves(2 * x + 2 * y, 5 * y - 5 * x, 8) * 0.4
        lift = 0.9 if side == "N" and d < 2.2 else -0.8 if side == "S" and d < 2 else 0
        return painter.tone(name, round((level * 0.8 + 0.6 + (stroke - 0.5) * 2 + lift) * 3) / 3)
    if style == "papercraft":
        colour = painter.tone(name, 3 + (level - 3) * 0.3)
        fibre = 0.95 + 0.1 * waves(3 * x, y + x, 8)
        return tuple(c * fibre for c in (mix(colour, (255, 252, 244), 0.55) if d < 0.45
                                         else colour))
    if style == "silhouette":
        edge = max(0.0, 1 - d / 1.1) if side in ("N", "W") else 0.0
        return mix(mix(NIGHT, (44, 50, 78), max(0, level - 2) * 0.12), painter.rim, edge)
    if d < 0.6 or level < 1.5:
        return (12, 12, 16)
    if (side == "N" and d < 2.4) or level > 3.5:
        return (238, 235, 226)
    line = (x + y) * 16 / size % 1.0
    return (22, 22, 28) if line < 0.28 + (3 - level) * 0.3 else (176, 174, 168)


def shrink(rows: list[list[tuple]]) -> list[list[tuple]]:
    """Half the size: each pixel is the mean of four, weighted by their alpha."""
    out = []
    for one, two in zip(rows[::2], rows[1::2]):
        line = []
        for four in zip(one[::2], one[1::2], two[::2], two[1::2]):
            total = sum(p[3] for p in four)
            line.append((*(min(255, round(sum(p[i] * p[3] for p in four) / total))
                           for i in range(3)), round(total / 4)) if total else (0, 0, 0, 0))
        out.append(line)
    return out


def effect(heat: list[list[float]], shades: list[tuple], style: str, scale: int) -> list:
    """An effect's heat (0-1, drawn at twice the output size) as RGBA rows of one style."""
    def tone(value):
        value = min(3.999, max(0.0, value))
        return mix(shades[int(value)], shades[int(value) + 1], value % 1)

    def colour(h, x, y):
        if style in ("vector", "cartoon", "papercraft"):
            return tone(4.0 if h > 0.78 else 2.7 if h > 0.42 else 1.2)
        if style == "silhouette":
            return tone(4.0) if h > 0.3 else tone(2.5)
        if style == "noir":
            return (240, 237, 228) if h > 0.5 or (x + y) * 0.55 / scale % 1 < 0.4 else (22, 22, 28)
        u, v = x / scale / 2, y / scale / 2
        rough = noise((u + v) * 0.5, (v - u) * 1.7) if style == "painterly" else noise(u * 2, v * 2)
        return tone(h * 4.6 - 0.4 + (rough - 0.5) * (1.5 if style == "painterly" else 0.9))
    rows = [[(*(round(c) for c in colour(h, x, y)), 255) if h > 0.04 else (0, 0, 0, 0)
             for x, h in enumerate(row)] for y, row in enumerate(heat)]
    rows = shrink(rows)
    wide = {"cartoon": 0.55, "noir": 0.4, "papercraft": 0.35, "illustrated": 0.25}.get(style, 0)
    if not wide:
        return rows
    line = {"cartoon": mix(shades[0], INK, 0.6), "noir": (12, 12, 16),
            "papercraft": (255, 252, 244)}.get(style, shades[0])
    reach, size = max(1, round(wide * scale)), len(rows)
    disc = [(dx, dy) for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)
            if dx * dx + dy * dy <= (reach + 0.4) ** 2]
    out = []
    for y in range(size):
        row = []
        for x in range(size):
            r, g, b, a = rows[y][x]
            if a < 255:
                near = max(rows[y + dy][x + dx][3] for dx, dy in disc
                           if 0 <= x + dx < size and 0 <= y + dy < size)
                if near:
                    share = a / 255
                    r, g, b = (round(c) for c in mix(line, (r, g, b), share))
                    a = max(a, near)
            row.append((r, g, b, a))
        out.append(row)
    return out
