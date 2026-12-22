"""Art styles for sprite_kit.py, pixel_tiles.py and pixel_fx.py. Not a command.

Smooth styles draw the same parts and poses as pixel art, but at a multiple of its size with
clean edges: vector, cartoon, illustrated, painterly, papercraft, silhouette and noir. Console
styles keep the pixels and reduce their colours to what a machine could show.
"""

from __future__ import annotations

import itertools
import math
import random

from sprite_sheet import nearest, ramp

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
HANDHELD = ("#0f380f", "#306230", "#8bac0f", "#9bbc0f")
INK = (24, 20, 30)
NIGHT = (18, 20, 34)
_rng = random.Random(7)
_TABLE = [_rng.random() for _ in range(4096)]


def rgb(value: str) -> tuple[int, int, int]:
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


def mix(a, b, t: float) -> tuple:
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def noise(x: float, y: float) -> float:
    """Smooth value noise, 0 to 1, one bump per unit."""
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = ix * 71 + iy * 1531, ix * 71 + iy * 1531 + 1531
    top = _TABLE[a & 4095] * (1 - fx) + _TABLE[(a + 71) & 4095] * fx
    low = _TABLE[b & 4095] * (1 - fx) + _TABLE[(b + 71) & 4095] * fx
    return top * (1 - fy) + low * fy


# ---------------------------------------------------------------- distances

def curved(points: list, corner: float = 0.45) -> list:
    """An outline whose blunt corners are cut into curves; points and square corners stay."""
    for _ in range(2):
        new = []
        for i, p in enumerate(points):
            a, c = points[i - 1], points[(i + 1) % len(points)]
            u, v = (p[0] - a[0], p[1] - a[1]), (c[0] - p[0], c[1] - p[1])
            size = math.hypot(*u) * math.hypot(*v) or 1.0
            if (u[0] * v[0] + u[1] * v[1]) / size < corner:
                new.append(p)
            else:
                new += [(p[0] - u[0] / 4, p[1] - u[1] / 4), (p[0] + v[0] / 4, p[1] + v[1] / 4)]
        points = new
    return points


def limb_field(points):
    """points: (x, y, radius) in the frame; gives (distance, normal x, normal y)."""
    pairs = list(itertools.pairwise(points)) if len(points) > 1 else [(points[0], points[0])]

    def field(x, y):
        best = (1e9, 0.0, 0.0)
        for (ax, ay, ar), (bx, by, br) in pairs:
            dx, dy = bx - ax, by - ay
            t = ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1.0)
            t = 0.0 if t < 0 else 1.0 if t > 1 else t
            r = ar + (br - ar) * t
            u, v = x - ax - dx * t, y - ay - dy * t
            d = math.hypot(u, v) - r
            if d < best[0]:
                best = (d, u / (r or 1), v / (r or 1))
        return best
    most = max(p[2] for p in points)
    return (min(p[0] for p in points) - most, min(p[1] for p in points) - most,
            max(p[0] for p in points) + most, max(p[1] for p in points) + most), field


def part_field(part: dict, pose):
    """(bounds, field) of a posed ellipse, limb or poly."""
    bone, kind = part.get("bone"), part["shape"]
    if kind == "ellipse":
        cx, cy = pose.world(bone, part["at"])
        sx, sy = pose.scale(bone)
        rx, ry = max(0.05, part["r"][0] * sx), max(0.05, part["r"][1] * sy)
        angle = math.radians(pose.turn(bone) + part.get("rot", 0))
        c, s, reach = math.cos(angle), math.sin(angle), max(rx, ry)

        def ellipse(x, y):
            dx, dy = x - cx, y - cy
            u, v = (dx * c + dy * s) / rx, (dy * c - dx * s) / ry
            k0 = math.hypot(u, v)
            k1 = math.hypot(u / rx, v / ry)
            d = k0 * (k0 - 1) / k1 if k1 > 1e-9 else -min(rx, ry)
            return d, u * c - v * s, u * s + v * c
        return (cx - reach, cy - reach, cx + reach, cy + reach), ellipse
    if kind == "limb":
        size = sum(pose.scale(bone)) / 2
        return limb_field([(*pose.world(bone, p[:2]), p[2] * size) for p in part["path"]])
    points = [pose.world(bone, p) for p in curved([tuple(p) for p in part["points"]])]
    bevel = max(0.3, float(part.get("bevel", 2)) * 1.3)
    sides = [(ax, ay, bx - ax, by - ay) for (ax, ay), (bx, by) in
             zip(points, points[1:] + points[:1])]

    def poly(x, y):
        inside, near, ex, ey = False, 1e18, 0.0, 0.0
        for ax, ay, dx, dy in sides:
            px, py = x - ax, y - ay
            if (py < 0) != (py - dy < 0) and px < dx * py / dy:
                inside = not inside
            t = (px * dx + py * dy) / ((dx * dx + dy * dy) or 1.0)
            t = 0.0 if t < 0 else 1.0 if t > 1 else t
            u, v = dx * t - px, dy * t - py
            d = u * u + v * v
            if d < near:
                near, ex, ey = d, u, v
        size = math.sqrt(near)
        if not inside:
            return size, 0.0, 0.0
        lean = max(0.0, 1 - size / bevel) * 0.85 / (size or 1.0)
        return -size, ex * lean, ey * lean
    return (min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)), poly


def dots(part: dict, pose) -> list[tuple]:
    """A pixels part as smooth marks: neighbours of one colour join. (bounds, field, cell)"""
    x0, y0 = pose.world(part.get("bone"), part["at"])
    cells = {(x, y): c for y, row in enumerate(part["rows"]) for x, c in enumerate(row) if c}
    marks: dict[str, list] = {}
    for (x, y), cell in cells.items():
        joined = False
        for dx, dy in ((1, 0), (0, 1), (1, 1), (-1, 1)):
            if cells.get((x + dx, y + dy)) == cell:
                marks.setdefault(cell, []).append(((x, y), (x + dx, y + dy)))
                joined = True
        if not joined and not any(cells.get((x - dx, y - dy)) == cell for dx, dy in (
                (1, 0), (0, 1), (1, 1), (-1, 1))):
            marks.setdefault(cell, []).append(((x, y), (x, y)))
    out = []
    for cell, lines in marks.items():
        fields = [limb_field([(x0 + x + 0.5, y0 - y - 0.5, 0.56) for x, y in line])
                  for line in lines]

        def field(x, y, fields=fields):
            return min(f(x, y) for _, f in fields)
        boxes = [b for b, _ in fields]
        out.append(((min(b[0] for b in boxes), min(b[1] for b in boxes),
                     max(b[2] for b in boxes), max(b[3] for b in boxes)), field, cell))
    return out


# ---------------------------------------------------------------- paint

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


# ---------------------------------------------------------------- terrain and effects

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


# ---------------------------------------------------------------- old consoles

def console(frames: dict, machine: str) -> dict:
    """frames: rows of '#rrggbb' or None. The same rows with the colours a machine could show."""
    if machine == "handheld":  # three greens and transparent
        used = count(frames)
        order = sorted(used, key=lambda v: (luma(v), v))
        total, seen, tone = sum(used.values()), 0, {}
        for value in order:  # equal shares of dark, middle and light, whatever the palette
            tone[value] = HANDHELD[0 if seen < total * 0.3 else 1 if seen < total * 0.6 else 3]
            seen += used[value]
        return mapped(frames, tone.__getitem__)
    if machine == "16-bit":  # one palette of 15 from 512 colours
        def coarse(value):
            return "#" + "".join(f"{round(c / 255 * 7) * 255 // 7:02x}" for c in rgb(value))
        frames = mapped(frames, coarse)
        return mapped(frames, reduced(count(frames), 15))
    master = eight_bit_colours()
    frames = mapped(frames, lambda v: closest_hue(v, master))
    return tiled(frames)


def luma(value: str) -> float:
    r, g, b = rgb(value)
    return (r * 0.3 + g * 0.59 + b * 0.11) / 255


def mapped(frames: dict, change) -> dict:
    known: dict[str, str] = {}
    for rows in frames.values():
        for row in rows:
            for value in row:
                if value and value not in known:
                    known[value] = change(value)
    return {n: [[known[v] if v else None for v in row] for row in rows]
            for n, rows in frames.items()}


def count(frames: dict) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in (v for rows in frames.values() for row in rows for v in row if v):
        out[value] = out.get(value, 0) + 1
    return out


def reduced(used: dict[str, int], most: int):
    """Merge the colour that is missed least into its nearest one until most are left."""
    used, goes = dict(used), {v: v for v in used}
    while len(used) > most:
        near = {v: nearest(v, sorted(set(used) - {v})) for v in used}
        rare = min(used, key=lambda v: (used[v] * math.dist(rgb(v), rgb(near[v])), v))
        amount, target = used.pop(rare), near[rare]
        used[target] += amount
        goes = {k: target if v == rare else v for k, v in goes.items()}
    return goes.__getitem__


def closest_hue(value: str, master: list[str]) -> str:
    """The nearest console colour; a colour never turns into a grey."""
    parts = rgb(value)
    if max(parts) - min(parts) > 0.3 * max(parts):
        master = [m for m in master if max(rgb(m)) - min(rgb(m)) > 24 or max(rgb(m)) < 8]
    return nearest(value, master)


def eight_bit_colours() -> list[str]:
    """About the 54 colours of an 8-bit home console: 12 hues at 4 levels, and greys."""
    out = ["#000000", "#626262", "#ababab", "#ffffff"]
    for level, depth in ((0.30, 0.32), (0.52, 0.42), (0.76, 0.20), (0.90, 0.12)):
        for hue in range(12):
            a = math.radians(hue * 30 + 15)
            i, q = depth * math.cos(a), depth * math.sin(a)
            channels = (level + 0.956 * i + 0.621 * q, level - 0.272 * i - 0.647 * q,
                        level - 1.106 * i + 1.703 * q)
            out.append("#" + "".join(f"{round(255 * min(1, max(0, c))):02x}" for c in channels))
    return sorted(set(out))


def tiled(frames: dict) -> dict:
    """Four palettes of three colours, one palette for each 8 by 8 tile."""
    tiles = []  # (frame, x, y, {colour: pixels})
    for name, rows in frames.items():
        for y in range(0, len(rows), 8):
            for x in range(0, len(rows[0]), 8):
                used: dict[str, int] = {}
                for v in (v for row in rows[y:y + 8] for v in row[x:x + 8] if v):
                    used[v] = used.get(v, 0) + 1
                if used:
                    tiles.append((name, x, y, used))
    total = count(frames)
    dark = min(total, key=lambda v: sum(rgb(v)))
    main = sorted((v for v in total if v != dark), key=lambda v: (-total[v], v))[:9]
    choices = [(dark, *pair) for pair in itertools.combinations(main, 2)] or [(dark, dark, dark)]
    far: dict[tuple, float] = {}

    def error(used, palette):
        out = 0.0
        for value, amount in used.items():
            key = (value, palette)
            if key not in far:
                far[key] = min(math.dist(rgb(value), rgb(p)) for p in palette)
            out += far[key] * amount
        return out
    sample = tiles[::max(1, len(tiles) // 160)]
    best = [1e18] * len(sample)
    palettes: list[tuple] = []
    for _ in range(4):
        scores = [[min(b, error(t[3], c)) for b, t in zip(best, sample)] for c in choices]
        pick = min(range(len(choices)), key=lambda i: (sum(scores[i]), choices[i]))
        palettes.append(choices[pick])
        best = scores[pick]
    out = {n: [list(row) for row in rows] for n, rows in frames.items()}
    for name, x, y, used in tiles:
        palette = min(palettes, key=lambda p: error(used, p))
        goes = {v: nearest(v, sorted(set(palette))) for v in used}
        for row in out[name][y:y + 8]:
            row[x:x + 8] = [goes[v] if v else None for v in row[x:x + 8]]
    return out
