"""An indexed pixel canvas for pixel_scene.py. Not a command.

A pixel is (ramp name, shade number), never a colour. Light, mist and depth move a pixel along its
ramp, so a scene keeps its palette whatever is laid over it.
"""

from __future__ import annotations

import math
from pathlib import Path

from pixel_sprite import png_bytes, rgba
from sprite_sheet import InputError

BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))


def dither(x: int, y: int, share: float) -> bool:
    """True on this share (0 to 1) of the pixels, in an ordered pattern."""
    return share * 16 > BAYER[y % 4][x % 4]


def shade_of(value: str) -> tuple[str, int]:
    """'moss:3' as ('moss', 3)."""
    name, _, level = str(value).partition(":")
    if not level.isdigit():
        raise InputError(f"{value!r} is not RAMP:SHADE, such as moss:3")
    return name, int(level)


class Canvas:
    def __init__(self, width: int, height: int, ramps: dict[str, list[str]]) -> None:
        self.width, self.height, self.ramps = width, height, ramps
        self.rows: list[list] = [[None] * width for _ in range(height)]

    def new(self, width: int | None = None, height: int | None = None) -> Canvas:
        return Canvas(width or self.width, height or self.height, self.ramps)

    def get(self, x, y):
        x, y = int(x), int(y)
        return self.rows[y][x] if 0 <= x < self.width and 0 <= y < self.height else None

    def set(self, x, y, ramp: str, shade) -> None:
        x, y = math.floor(x), math.floor(y)
        if 0 <= x < self.width and 0 <= y < self.height:
            if ramp not in self.ramps:
                raise InputError(f"no ramp {ramp!r}; there are {', '.join(self.ramps)}")
            self.rows[y][x] = (ramp, max(0, min(len(self.ramps[ramp]) - 1, int(shade))))

    def shift(self, x, y, by: int) -> None:
        here = self.get(x, y)
        if here:
            self.set(x, y, here[0], here[1] + by)

    def rect(self, x, y, width, height, ramp, shade) -> None:
        for j in range(math.floor(y), math.floor(y + height)):
            for i in range(math.floor(x), math.floor(x + width)):
                self.set(i, j, ramp, shade)

    def poly(self, points, ramp, shade) -> None:
        rows = [p[1] for p in points]
        for y in range(math.floor(min(rows)), math.ceil(max(rows)) + 1):
            cuts = []
            for i, (x1, y1) in enumerate(points):
                x0, y0 = points[i - 1]
                if (y0 <= y + 0.5) != (y1 <= y + 0.5):
                    cuts.append(x0 + (y + 0.5 - y0) * (x1 - x0) / (y1 - y0))
            cuts.sort()
            for left, right in zip(cuts[::2], cuts[1::2]):
                for x in range(math.ceil(left - 0.5), math.ceil(right - 0.5)):
                    self.set(x, y, ramp, shade)

    def line(self, x0, y0, x1, y1, ramp, shade) -> None:
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) or 1
        for i in range(steps + 1):
            self.set(round(x0 + (x1 - x0) * i / steps), round(y0 + (y1 - y0) * i / steps),
                     ramp, shade)

    def ball(self, cx, cy, rx, ry, ramp, shades, light=(-0.6, -0.7)) -> None:
        """An ellipse in hard-edged bands of the given shades, dark to light."""
        cuts = [-0.3 + 0.85 * i / max(1, len(shades) - 2) for i in range(len(shades) - 1)]
        for y in range(math.floor(cy - ry), math.ceil(cy + ry) + 1):
            for x in range(math.floor(cx - rx), math.ceil(cx + rx) + 1):
                u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if u * u + v * v <= 1:
                    lit = u * light[0] + v * light[1]
                    self.set(x, y, ramp, shades[sum(lit > c for c in cuts)])

    def blit(self, other: Canvas, x=0, y=0, flip: bool = False) -> None:
        for j, row in enumerate(other.rows):
            for i, cell in enumerate(reversed(row) if flip else row):
                if cell:
                    self.set(x + i, y + j, *cell)

    def outline(self, ramp: str, shade: int = 0) -> None:
        edge = [(x, y) for y in range(self.height) for x in range(self.width)
                if self.rows[y][x] is None and any(self.get(x + a, y + b) for a, b in SIDES)]
        for x, y in edge:
            self.set(x, y, ramp, shade)

    def colours(self) -> set[str]:
        return {self.ramps[c[0]][c[1]] for row in self.rows for c in row if c}

    def png(self, scale: int = 1) -> bytes:
        clear, known = (0, 0, 0, 0), {}
        out = []
        for row in self.rows:
            line = []
            for cell in row:
                if cell and cell not in known:
                    known[cell] = rgba(self.ramps[cell[0]][cell[1]])
                line += [known[cell] if cell else clear] * scale
            out += [line] * scale
        return png_bytes(out)


def write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
