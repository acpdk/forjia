"""Water, falls and waves that shape a land. Imported by shape_land.py, never run.

Rain runs down, digs where a lot of it goes fast and drops what it carries where it slows down
(stream power, solved from the outlets up as in Braun and Willett 2013). Slopes too steep fall.
"""

from __future__ import annotations

import itertools
from heapq import heapify, heappop, heappush

import numpy as np
from land_noise import Noise, blur, grid, ramp

AROUND = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
FAR = [2**0.5 if row and column else 1.0 for row, column in AROUND]
CORE = (slice(1, -1), slice(1, -1))


def beside(row: int, column: int):
    """The neighbour of every cell of CORE in that direction."""
    return (slice(1 + row, None if row == 1 else row - 1),
            slice(1 + column, None if column == 1 else column - 1))


def flood(height, sea: float, rise: float, rng):
    """Fill the hollows, so that all the water finds its way out."""
    side, count = height.shape[1], height.size
    level = height.ravel().tolist()
    lifts = (rise * (0.1 + 3 * rng.random(count) ** 3)).tolist()   # uneven: no straight rivers
    out = height <= sea
    out[[0, -1]] = out[:, [0, -1]] = True
    inside = np.pad(~out, 1)
    shore = out & np.logical_or.reduce([np.roll(inside, step, (0, 1)) for step in AROUND])[CORE]
    seen = bytearray(out.ravel().tobytes()) + bytearray(b"\1" * (2 * side))
    heap = [(level[i], i) for i in np.flatnonzero(shore).tolist()]
    heapify(heap)
    hollow = []
    steps = [row * side + column for row, column in AROUND]
    while heap or hollow:
        if hollow:
            i = hollow.pop()
            low = level[i]
        else:
            low, i = heappop(heap)
        for step in steps:
            j = i + step
            if seen[j]:
                continue
            seen[j] = 1
            lifted = low + lifts[j]
            if level[j] < lifted:
                level[j] = lifted
                hollow.append(j)
            else:
                heappush(heap, (level[j], j))
    return np.array(level).reshape(height.shape)


class Rivers:
    """Where each cell sends its water, and the cells in order from the outlets up."""

    def __init__(self, filled, sea: float, rng):
        core = filled[CORE]
        best = np.zeros(core.shape)
        way = np.full(core.shape, -1)
        for k, step in enumerate(AROUND):
            fall = (core - filled[beside(*step)]) / FAR[k] * (0.55 + 0.9 * rng.random(core.shape))
            better = fall > best   # a little by chance, or the rivers follow the grid
            best[better], way[better] = fall[better], k
        way[core <= sea] = -1
        side = filled.shape[1]
        steps = np.array([row * side + column for row, column in AROUND] + [0])
        ways = np.full(filled.shape, -1)
        ways[CORE] = way
        ways = ways.ravel()
        target = np.arange(filled.size) + steps[ways]
        depth, jump = (ways >= 0).astype(np.int64), target
        while True:   # each round looks twice as far down the river
            more = depth[jump]
            if not more.any():
                break
            depth, jump = depth + more, jump[jump]
        self.order = np.argsort(depth, kind="stable")
        place = np.empty(filled.size, np.int64)
        place[self.order] = np.arange(filled.size)
        self.down = place[target[self.order]]
        self.length = np.array([*FAR, 1.0])[ways[self.order]]
        ends = np.cumsum(np.bincount(depth))
        self.levels = [slice(a, b) for a, b in itertools.pairwise(ends)]

    def water(self, rain: float):
        """How much passes through each cell, in the order of the rivers."""
        flow = np.full(len(self.order), rain)
        for part in reversed(self.levels):
            np.add.at(flow, self.down[part], flow[part])
        return flow

    def back(self, values, shape):
        """From the order of the rivers to the grid."""
        out = np.empty(len(values))
        out[self.order] = values
        return out.reshape(shape)


def carve(height, soil, rivers: Rivers, wear, cell: float, sea: float, rules: dict):
    """One age of rain: `wear` is how easily each cell is dug. Gives the new height and soil."""
    shape, order, down = height.shape, rivers.order, rivers.down
    ground, loose = height.ravel()[order], soil.ravel()[order]
    flow = rivers.water(cell * cell)
    length = rivers.length * cell
    pull = wear.ravel()[order] * np.where(loose > 0.3, 2.5, 1) * flow ** rules["power"] / length
    before = ground.copy()
    for part in rivers.levels:
        under, here = ground[down[part]], ground[part]
        new = (here + pull[part] * np.maximum(under, sea - 3)) / (1 + pull[part])
        ground[part] = np.where(under < here, new, here)
    dug = before - ground
    loose = np.maximum(loose - dug, 0)
    most = rules["carries"] * flow ** 0.9
    load = dug
    for part in reversed(rivers.levels):
        under, here = ground[down[part]], ground[part]
        fall = np.maximum(here - under, 0)
        extra = load[part] - most[part] * (fall / length[part]) ** 1.1
        left = np.minimum(np.maximum(extra, 0) * 0.5, 0.6 + 1.01 * np.maximum(under - here, 0))
        left[here <= sea] = 0
        ground[part] += left
        loose[part] += left
        np.add.at(load, down[part], load[part] - left)
    return rivers.back(ground, shape), rivers.back(loose, shape)


def slide(height, soil, rock_slope, soil_slope: float, cell: float, rounds: int, creep: float):
    """Slopes too steep fall and loose earth creeps. Changes both grids."""
    for _ in range(rounds):
        core = height[CORE]
        steepest = np.where(soil[CORE] > 0.25, soil_slope, rock_slope[CORE]) * cell
        over = [np.maximum(core - height[beside(*step)] - steepest * far, 0)
                for step, far in zip(AROUND, FAR)]
        total = sum(over)
        falls = np.minimum(0.16 * np.maximum.reduce(over), np.maximum(soil[CORE], 0.35 * cell))
        share = np.divide(falls, total, out=np.zeros_like(total), where=total > 0)
        change = np.zeros_like(height)
        for step, part in zip(AROUND, over):
            change[beside(*step)] += share * part
        change[CORE] -= np.where(total > 0, falls, 0)
        gain = change.copy()
        if creep:
            bowl = (height[:-2, 1:-1] + height[2:, 1:-1] + height[1:-1, :-2]
                    + height[1:-1, 2:] - 4 * core)
            moved = creep * np.minimum(1, 0.15 + soil[CORE]) * bowl
            change[CORE] += moved
            gain[CORE] += np.maximum(moved, 0)
        height += change
        np.maximum(soil + gain, 0, out=soil)


def rain_drops(height, soil, wear, cell: float, sea: float, count: int, rng):
    """Single drops that dig gullies and leave fans, several thousand at a time."""
    side = len(height)
    near = [(a, b, max(0.0, 2 - (a * a + b * b) ** 0.5)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
    weight = sum(part[2] for part in near)
    flat, earth, soft = height.ravel(), soil.ravel(), wear.ravel()
    batch = max(1, side * side // 60)
    for start in range(0, count, batch):
        some = min(batch, count - start)
        at = rng.random((2, some)) * (side - 5) + 2
        going, load, water = np.zeros((2, some)), np.zeros(some), 1.0
        speed = np.ones(some)

        def corners(at):
            first = at.astype(np.int64)
            v, u = at - first
            index = first[0] * side + first[1]
            return index, ((index, (1 - u) * (1 - v)), (index + 1, u * (1 - v)),
                           (index + side, (1 - u) * v), (index + side + 1, u * v)), u, v

        for _ in range(60):
            index, spots, u, v = corners(at)
            a, b, c, d = (flat[place] for place, _ in spots)
            here = sum(flat[place] * share for place, share in spots)
            slope = np.array([(c - a) * (1 - u) + (d - b) * u, (b - a) * (1 - v) + (d - c) * v])
            going = going * 0.25 - slope / cell * 0.75
            long = np.hypot(*going)
            going = going / np.maximum(long, 1e-9)
            to = at + going
            alive = ((long > 1e-6) & (to > 2).all(0) & (to < side - 3).all(0) & (here > sea))
            if not alive.any():
                break
            at, to, going, load, speed, index, here = (
                part[..., alive] for part in (at, to, going, load, speed, index, here))
            _, ahead, _, _ = corners(to)
            drop = sum(flat[place] * share for place, share in ahead) - here
            most = np.maximum(-drop / cell, 0.004) * speed * water * 2 * cell
            leaves = np.where(drop > 0, np.minimum(drop, load), np.maximum(load - most, 0) * 0.25)
            digs = np.minimum(np.maximum(most - load, 0) * 0.1 * soft[index], -drop * 0.8)
            digs = np.where(drop > 0, 0, digs)
            load += digs - leaves
            _, spots, _, _ = corners(at)
            for place, share in spots:
                np.add.at(flat, place, leaves * share)
                np.add.at(earth, place, leaves * share)
            for row, column, share in near:
                place = index + row * side + column
                np.subtract.at(flat, place, digs * share / weight)
                np.subtract.at(earth, place, digs * share / weight)
            speed = np.clip(np.sqrt(np.maximum(speed**2 - drop / cell * 1.5, 0.05)), 0, 4)
            water *= 0.985
            at = to
    np.maximum(soil, 0, out=soil)


def distance(mask, cell: float, most_m: float):
    """Metres from each cell to the nearest one of `mask`, up to `most_m`."""
    away = np.where(np.pad(mask, 1), 0, most_m)
    for _ in range(int(most_m / cell) + 1):
        near = np.minimum.reduce([away[beside(*step)] + far * cell
                                  for step, far in zip(AROUND, FAR)])
        near = np.minimum(near, away[CORE])
        if np.array_equal(near, away[CORE]):
            break
        away[CORE] = near
    return away[CORE]


def waves(height, soil, wear, cell: float, sea: float, reach: float, noise: Noise):
    """The sea eats the exposed shore into cliffs and leaves sand where it is sheltered."""
    x, z = grid(len(height), len(height) * cell)
    land = height >= sea
    away = distance(~land, cell, 2.2 * reach + 40)
    open_sea = blur(blur((~land).astype(float), 70 / cell), 10 / cell)
    exposed = ramp(0.36, 0.62, open_sea / 0.75)
    eaten = reach * exposed * (0.45 + 1.1 * noise.layers(x / 28, z / 28, 4))
    foot = sea - 0.8 + 0.05 * away + 0.9 * (noise.layers(x / 5, z / 5, 3) - 0.5)
    cut = land & (away < eaten * np.clip(wear, 0.5, 1.6))
    left = (land & ~cut).astype(float)
    cut |= land & (away < 60) & (height > foot + 1) & (blur(left, 9 / cell) < 0.35)   # thin walls
    height[cut], soil[cut] = np.minimum(height, foot)[cut], 0
    beach = sea - 0.3 + 0.07 * away
    calm = land & ~cut & (height > beach)
    sand = ramp(34, 10, away) * ramp(0.35, 0.1, exposed) * ramp(16, 6, height - sea) * calm
    height += sand * (np.minimum(height, beach) - height)
    np.maximum(soil, 2 * sand, out=soil)
