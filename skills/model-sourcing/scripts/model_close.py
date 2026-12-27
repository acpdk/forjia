"""The close finish of human_model.py: skin, clothes and hair that hold up near the camera.

Every garment and the head get their own baked pictures, painted on the character's real shape:
- skin: pores and wrinkles as relief, oily and dry zones, tired eyes, veins, grime, wounds;
- clothes: the photographed fabric in the wanted colour, folds at the joints, dark seams, worn
  edges, dirt from the ground up, torn hems;
- hair: cards of strands that grow from the scalp over a photographed base;
- shade: how much sky every point sees, stored in the vertex colours, so it costs no texture.
This module holds the picture maths and the canvas they are painted on. close_skin.py,
close_cloth.py, close_hair.py and close_shade.py make each one; human_close.py puts them on
the person.
Needs Pillow and numpy. Not a command.
"""

from __future__ import annotations

import io

from model_math import InputError
from model_skin import Surface

try:
    import numpy as np
    from PIL import Image, ImageFilter
except ImportError:  # human_model.py says what to do before it calls anything here
    np = Image = ImageFilter = None

HINT = (
    "the close finish needs Pillow and numpy: run the command with "
    "`uv run --with pillow --with numpy python ...`, or pass --finish plain for a model that "
    "is only right far from the camera"
)
HEAD = (0.63, 0.17, 1.0, 0.86)  # where the head lies in MakeHuman's skin pictures (u, v)
MARKS = ("sockets", "veins", "grime", "blood", "pallor")
CLOTH = {"folds": 1.0, "wear": 0.35, "dirt": 0.25, "torn": 0.0, "stains": 0.0, "loose": 0.0}


def ready() -> None:
    if np is None:
        raise InputError(HINT)


def srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 1e-6, None) ** (1 / 2.4) - 0.055)


def linear(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def bright(x):
    return x @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def blur(x, radius: float):
    """A gaussian blur of a 2D array of floats."""
    img = Image.fromarray(np.asarray(x, np.float32))
    small = max(1, int(radius // 4))
    if small > 1:
        size = (max(1, img.width // small), max(1, img.height // small))
        img = img.resize(size, Image.Resampling.BOX)
    steps = max(1, round(radius / small))
    a = np.asarray(img, np.float32)
    kernel = np.exp(-0.5 * (np.arange(-2 * steps, 2 * steps + 1) / steps) ** 2)
    kernel = (kernel / kernel.sum()).astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (2 * steps, 2 * steps)
        wide = np.pad(a, pad, mode="edge")
        a = sum(k * np.take(wide, range(i, i + a.shape[axis]), axis) for i, k in enumerate(kernel))
    if small > 1:
        a = np.asarray(
            Image.fromarray(a).resize((x.shape[1], x.shape[0]), Image.Resampling.BICUBIC),
            np.float32,
        )
    return a


def noise(p, seed: int = 0):
    """Smooth noise from -1 to 1 at points (..., 3)."""
    table = np.random.default_rng(seed).random(4096, np.float32) * 2 - 1
    cell = np.floor(p).astype(np.int32)
    f = (p - cell).astype(np.float32)
    f = f * f * (3 - 2 * f)
    out = 0
    for corner in range(8):
        d = (corner & 1, corner >> 1 & 1, corner >> 2)
        x, y, z = (cell[..., axis] + d[axis] for axis in range(3))
        spot = x * 73 + y * 1543 + z * 3001
        share = 1
        for axis in range(3):
            share = share * (f[..., axis] if d[axis] else 1 - f[..., axis])
        out = out + share * table[(spot ^ spot >> 7) & 4095]
    return out


def cloudy(p, seed: int = 0, octaves: int = 3):
    return sum(noise(p * 2**k, seed + k) / 2**k for k in range(octaves)) / 1.6


def step(low: float, high: float, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def picture(rgb, quality: int = 90, alpha=None) -> bytes:
    """rgb (and alpha) from 0 to 1 as a JPEG, or a PNG with alpha."""
    data = np.clip(np.asarray(rgb) * 255 + 0.5, 0, 255).astype(np.uint8)
    out = io.BytesIO()
    if alpha is None:
        Image.fromarray(data).save(out, "JPEG", quality=quality, subsampling=0)
    else:
        alpha = np.clip(np.asarray(alpha) * 255 + 0.5, 0, 255).astype(np.uint8)
        Image.fromarray(np.dstack([data, alpha])).save(out, "PNG")
    return out.getvalue()


def load(path, size, box=None, alpha=False):
    """A picture file as floats from 0 to 1, cut to box (shares of it) and resized to (w, h)."""
    with Image.open(path) as img:
        img = img.convert("RGBA" if alpha else "RGB")
        if box:
            img = img.crop(
                (
                    round(box[0] * img.width),
                    round(box[1] * img.height),
                    round(box[2] * img.width),
                    round(box[3] * img.height),
                )
            )
        if img.size != tuple(size):
            img = img.resize(size, Image.Resampling.LANCZOS)
        return np.asarray(img, np.float32) / 255


class Canvas:
    """For every pixel of a texture, the place on the body it covers."""

    def __init__(self, surface: Surface, size: tuple, extra=None) -> None:
        w, h = size
        points = np.asarray(surface.points, np.float32)
        normals = np.asarray(surface.normals(), np.float32)
        rows = [points, normals]
        if extra is not None:
            rows.append(np.asarray(extra, np.float32).reshape(len(points), -1))
        values = np.concatenate(rows, 1)
        self.size, self.cover = size, np.zeros((h, w), bool)
        self.data = np.zeros((h, w, values.shape[1]), np.float32)
        uvs = np.asarray(surface.uvs, np.float32) * (w, h) - 0.5
        for tri in surface.triangles():
            self.triangle(uvs[[t for _, t in tri]], values[[p for p, _ in tri]])
        self.spread()
        self.place, self.normal = self.data[..., :3], self.data[..., 3:6]
        self.extra = self.data[..., 6:]
        # metres covered by one pixel, across and down
        self.across = self.metres(1)
        self.down = self.metres(0)

    def triangle(self, uv, values) -> None:
        w, h = self.size
        low, high = np.floor(uv.min(0)).astype(int), np.ceil(uv.max(0)).astype(int)
        x0, y0, x1, y1 = max(low[0], 0), max(low[1], 0), min(high[0], w - 1), min(high[1], h - 1)
        if x1 < x0 or y1 < y0:
            return
        (ax, ay), (bx, by), (cx, cy) = uv
        area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(area) < 1e-9:
            return
        x, y = np.arange(x0, x1 + 1)[None, :], np.arange(y0, y1 + 1)[:, None]
        b = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / area
        c = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / area
        a = 1 - b - c
        inside = (a > -0.02) & (b > -0.02) & (c > -0.02)
        if inside.any():
            mixed = a[..., None] * values[0] + b[..., None] * values[1] + c[..., None] * values[2]
            self.data[y0 : y1 + 1, x0 : x1 + 1][inside] = mixed[inside]
            self.cover[y0 : y1 + 1, x0 : x1 + 1] |= inside

    def spread(self, rounds: int = 6) -> None:
        """Carry the edge of every island outwards, so that filtering never reads a gap."""
        known = self.cover.copy()
        for _ in range(rounds):
            for way in ((0, 1), (0, -1), (1, 1), (1, -1)):
                near = np.roll(known, way[1], way[0]) & ~known
                self.data[near] = np.roll(self.data, way[1], way[0])[near]
                known |= near
        self.known = known

    def metres(self, axis: int):
        d = np.linalg.norm(np.roll(self.place, -1, axis) - self.place, axis=-1)
        good = self.cover & np.roll(self.cover, -1, axis) & (d < 0.02)
        usual = float(np.median(d[good])) if good.any() else 0.001
        return np.clip(np.where(good, d, usual), usual * 0.3, usual * 4)

    def slopes(self, height):
        """The slope of a relief given in metres, across and down the texture."""
        sx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * self.across)
        sy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * self.down)
        inner = (
            self.known
            & np.roll(self.known, 1, 0)
            & np.roll(self.known, -1, 0)
            & np.roll(self.known, 1, 1)
            & np.roll(self.known, -1, 1)
        )
        return sx * inner, sy * inner


def bend(sx, sy):
    """A normal map from slopes: X along U, Y up the picture, as glTF wants it."""
    n = np.dstack([-sx, sy, np.ones_like(sx)])
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5


def unbend(normal):
    n = normal * 2 - 1
    z = np.clip(n[..., 2], 0.2, 1)
    return -n[..., 0] / z, n[..., 1] / z


def halve(x):
    return (
        x[: x.shape[0] // 2 * 2, : x.shape[1] // 2 * 2]
        .reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, -1)
        .mean((1, 3))
    )
