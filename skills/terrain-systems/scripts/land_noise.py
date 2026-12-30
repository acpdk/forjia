"""Noise, smoothing and the first shape of a land. Imported by shape_land.py, never run.

Grids are [row, column]: rows go south (+z) and columns go east (+x), like a map with north up.
"""

from __future__ import annotations

from statistics import NormalDist

import numpy as np

TABLE = 256


def ramp(low, high, value):
    """0 at `low`, 1 at `high`, smooth between; `low` may be the bigger one."""
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def grid(count: int, size: float):
    """x and z in metres of the middle of each cell, with the origin in the middle of the land."""
    line = (np.arange(count) + 0.5) / count * size - size / 2
    return np.meshgrid(line, line)


class Noise:
    """Smooth random numbers from 0 to 1 that depend only on the place and the seed."""

    def __init__(self, seed: int):
        angle = np.random.default_rng(seed).random((TABLE, TABLE)) * 2 * np.pi
        self.east, self.south = np.cos(angle), np.sin(angle)

    def one(self, x, z):
        x, z = 0.79 * x - 0.61 * z, 0.61 * x + 0.79 * z   # turned, or the grid shows
        column, row = np.floor(x).astype(np.int64), np.floor(z).astype(np.int64)
        u, v = x - column, z - row
        ease_u, ease_v = (t * t * t * (t * (6 * t - 15) + 10) for t in (u, v))

        def corner(a, b):
            at = (column + a) % TABLE, (row + b) % TABLE
            return self.east[at] * (u - a) + self.south[at] * (v - b)

        north = corner(0, 0) * (1 - ease_u) + corner(1, 0) * ease_u
        south = corner(0, 1) * (1 - ease_u) + corner(1, 1) * ease_u
        return np.clip(0.5 + 0.78 * (north * (1 - ease_v) + south * ease_v), 0, 1)

    def layers(self, x, z, octaves: int, ridged: bool = False):
        """Several sizes added, each half as big as the one before."""
        total, weight, share = 0.0, 0.0, 1.0
        for k in range(octaves):
            value = self.one(x + 17.3 * k, z + 31.7 * k)
            total = total + share * (1 - abs(2 * value - 1) if ridged else value)
            weight, share = weight + share, share / 2
            x, z = 2 * (0.8 * x - 0.6 * z), 2 * (0.6 * x + 0.8 * z)
        return total / weight


def blur(values, sigma: float):
    """Gaussian blur of a grid; `sigma` in cells. The border repeats itself outwards."""
    if sigma < 0.3:
        return values
    for _ in range(2):   # columns, then rows
        values = (_taps(values, sigma) if sigma <= 3 else _boxes(values, sigma)).T
    return values


def _taps(values, sigma):
    reach = int(np.ceil(3 * sigma))
    weights = np.exp(-0.5 * (np.arange(-reach, reach + 1) / sigma) ** 2)
    weights /= weights.sum()
    wide = np.pad(values, ((reach, reach), (0, 0)), mode="edge")
    rows = len(values)
    return sum(weight * wide[k:k + rows] for k, weight in enumerate(weights))


def _boxes(values, sigma):
    """Three averages in a row are nearly a Gaussian, and cost the same for any size."""
    half = max(1, round((np.sqrt(4 * sigma * sigma + 1) - 1) / 2))
    rows = len(values)
    for _ in range(3):
        wide = np.pad(values, ((half + 1, half), (0, 0)), mode="edge")
        added = np.cumsum(wide, axis=0)
        values = (added[2 * half + 1:] - added[:rows]) / (2 * half + 1)
    return values


def twice(values):
    """The same grid with cells half as big."""
    for _ in range(2):
        wide = np.pad(values, ((1, 1), (0, 0)), mode="edge")
        out = np.empty((2 * len(values), values.shape[1]))
        out[0::2] = 0.25 * wide[:-2] + 0.75 * wide[1:-1]
        out[1::2] = 0.75 * wide[1:-1] + 0.25 * wide[2:]
        values = out.T
    return values


def curve(sketch, x, z, size: float):
    """The heights of the sketch joined by curves that go through every one of them."""
    rows, columns = sketch.shape
    wide = np.pad(sketch, 1, mode="reflect", reflect_type="odd")
    places = []
    for value, count in ((z, rows), (x, columns)):
        t = np.clip(value / size + 0.5, 0, 1) * (count - 1)
        first = np.minimum(t.astype(np.int64), count - 2)
        t = t - first
        weights = (-0.5 * t + t**2 - 0.5 * t**3, 1 - 2.5 * t**2 + 1.5 * t**3,
                   0.5 * t + 2 * t**2 - 1.5 * t**3, 0.5 * t**3 - 0.5 * t**2)
        places.append((first, weights))
    (row, down), (column, across) = places
    return sum(down[a] * across[b] * wide[row + a, column + b]
               for a in range(4) for b in range(4))


def first_shape(shape: dict, noise: Noise, size: float, x, z):
    """The land before the water: the sketch bent, plus hills, plus flat-topped mesas."""
    sketch = np.array(shape["sketch"], float)
    bend, wave = shape["bend_m"], max(shape["bend_size_m"], 1)
    if bend:
        x, z = (x + bend * 4 * (noise.layers(x / wave + 3.3, z / wave + 8.8, 5) - 0.5),
                z + bend * 4 * (noise.layers(x / wave + 41, z / wave + 23, 5) - 0.5))
    ground = curve(sketch, x, z, size)
    height = ground.copy()
    for k, hills in enumerate(shape["hills"]):
        scale, away = hills["size_m"], 11.7 * (k + 1)
        value = noise.layers(x / scale + away, z / scale + 2 * away, hills["octaves"],
                             hills["ridged"])
        height += hills["height_m"] * value ** hills["sharp"] * _where(hills, ground)
    for k, mesas in enumerate(shape["mesas"]):
        scale, away = mesas["size_m"], 5.3 * (k + 1)
        value = noise.layers(x / scale + away, z / scale + 3 * away, 5)
        edge = 0.5 + 0.12 * NormalDist().inv_cdf(1 - mesas["share"])
        half = mesas["softness"] / 2
        height += mesas["height_m"] * ramp(edge - half, edge + half, value) * _where(mesas, ground)
    return height


def _where(rule: dict, ground):
    """Hills and mesas can keep to the high or the low part of the sketch."""
    if not rule["between_m"]:
        return 1.0
    low, high = rule["between_m"]
    return ramp(low, high, ground)
