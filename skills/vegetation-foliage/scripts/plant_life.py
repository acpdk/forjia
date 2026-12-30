"""How plants spread, shade each other and die. Imported by place_plants.py, never run."""

from __future__ import annotations

import numpy as np

STEP_YEARS = 8
MOST_PLANTS = 400_000
MOST_PAIRS = 4_000_000   # neighbours compared at once: about 200 MB


def ramp(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def between(values, x, z, size: float):
    """A map at any place in metres, joining its four nearest cells."""
    last = len(values) - 1
    columns, rows = (np.clip((at / size + 0.5) * len(values) - 0.5, 0, last) for at in (x, z))
    row, column = (np.minimum(at.astype(np.int64), last - 1) for at in (rows, columns))
    v, u = rows - row, columns - column
    return ((values[row, column] * (1 - u) + values[row, column + 1] * u) * (1 - v)
            + (values[row + 1, column] * (1 - u) + values[row + 1, column + 1] * u) * v)


def fits(kinds: list[dict], maps: dict, cell: float):
    """How well each species lives in each cell, from 0 to 1."""
    out = []
    for kind in kinds:
        good = np.exp(-(((maps["wet"] - kind["water"]) / kind["water_range"]) ** 2))
        good = good * ramp(kind["steepest"], kind["steepest"] * 0.7, maps["slope"])
        good *= (1 - maps["stream"]) * (1 - maps["rock"] * (1 - kind["on_rock"]))
        good *= 1 - maps["loose"] * (1 - kind["on_loose"])
        if kind["highest_m"] is not None:   # the sunny side lets them live higher
            top = maps["height"] - 30 * (maps["sun"] - 0.8)
            good *= ramp(kind["highest_m"] + 40, kind["highest_m"] - 50, top)
        if maps["shore"] is not None:
            good *= ramp(kind["shore_m"], kind["shore_m"] + 6, maps["shore"])
        out.append(good ** 0.7)
    return np.array(out)


def shades(x, z, reach, tall, cell: float):
    """How much the taller neighbours cover each plant; over 1 is in the dark."""
    column, row = (np.floor((at - at.min()) / cell).astype(np.int64) + 1 for at in (x, z))
    wide = column.max() + 2
    home = row * wide + column
    order = np.argsort(home, kind="stable")
    counts = np.bincount(home, minlength=(row.max() + 2) * wide)
    first = np.cumsum(counts) - counts
    dark = np.zeros(len(x))
    for step in (a * wide + b for a in (-1, 0, 1) for b in (-1, 0, 1)):
        near = counts[home + step]
        ends = np.cumsum(near)
        start = 0
        while start < len(x):   # in parts, so that a big wood fits in memory
            before = ends[start - 1] if start else 0
            stop = max(start + 1, int(np.searchsorted(ends, before + MOST_PAIRS, "right")))
            some = near[start:stop]
            me = np.repeat(np.arange(start, stop), some)
            nth = np.arange(len(me)) - np.repeat(ends[start:stop] - some - before, some)
            other = order[first[home[me] + step] + nth]
            taller = (tall[other] > tall[me] * 0.9) & (other != me)
            me, other = me[taller], other[taller]
            over = reach[me] + reach[other] - np.hypot(x[me] - x[other], z[me] - z[other])
            covers = np.clip(over / (2 * np.maximum(reach[me], 0.4)), 0, 1)
            higher = np.minimum((tall[other] / np.maximum(tall[me], 0.3) - 0.8) * 1.5, 1)
            dark[start:stop] += np.bincount(me - start, covers * higher, stop - start)
            start = stop
    return dark


def live(kinds: list[dict], fit, size: float, area, years: int, rng):
    """Let the plants live for `years`. Gives them, and whether they were too many."""
    crown, tall, shade, grown_in, lives, seeds = (
        np.array([kind[key] for kind in kinds]) for key in
        ("crown_radius_m", "height_m", "shade", "grown_years", "lives_years", "seeds_m"))
    low, high = np.array(area[:2]), np.array(area[2:])
    count = len(fit[0])

    def fit_at(kind, place):
        column, row = np.clip(((place / size + 0.5) * count).astype(np.int64), 0, count - 1)
        return fit[kind, row, column]

    names = ("x", "z", "kind", "grown", "age", "health", "span")
    all_ = {name: np.empty(0, np.int64 if name == "kind" else float) for name in names}

    def sprout(place, kind, grown):
        lucky = ((place > low[:, None]) & (place < high[:, None])).all(0)
        place, kind, grown = place[:, lucky], kind[lucky], grown[lucky]
        lucky = rng.random(len(kind)) < fit_at(kind, place)
        place, kind, grown = place[:, lucky], kind[lucky], grown[lucky]
        fresh = {"x": place[0], "z": place[1], "kind": kind, "grown": grown,
                 "age": np.zeros(len(kind)), "health": np.full(len(kind), 0.5),
                 "span": lives[kind] * rng.uniform(0.7, 1.3, len(kind))}
        for name in names:
            all_[name] = np.concatenate([all_[name], fresh[name]])

    full = False
    for turn in range(max(1, years // STEP_YEARS)):
        parent = np.flatnonzero((all_["grown"] > 0.45)
                                & (rng.random(len(all_["x"])) < 0.35 * all_["health"]))
        kind = all_["kind"][parent]
        away = rng.exponential(1, len(parent)) * seeds[kind] * 0.6 + crown[kind] * 0.5
        around = rng.uniform(0, 2 * np.pi, len(parent))
        near = np.array([all_["x"][parent], all_["z"][parent]])
        sprout(near + away * np.array([np.cos(around), np.sin(around)]), kind,
               np.full(len(kind), 0.04))
        # Wind and birds bring some from far; the first year there is nothing else.
        many = int(np.prod(high - low) / (400 if turn == 0 else 12_000)) + 1
        kind = np.repeat(np.arange(len(kinds)), many)
        place = low[:, None] + rng.random((2, len(kind))) * (high - low)[:, None]
        sprout(place, kind, 0.04 + (0.5 * rng.random(len(kind)) if turn == 0 else 0 * kind))
        if len(all_["x"]) > MOST_PLANTS:
            full = True
            break
        if not len(all_["x"]):
            continue
        kind, grown = all_["kind"], all_["grown"]
        dark = shades(all_["x"], all_["z"], crown[kind] * grown, tall[kind] * grown,
                      2 * crown.max())
        light = np.maximum(0, 1 - dark * (1 - shade[kind]))
        health = fit_at(kind, np.array([all_["x"], all_["z"]])) * light
        all_["health"], all_["age"] = health, all_["age"] + STEP_YEARS
        faster = STEP_YEARS / grown_in[kind] * health * (1.15 - grown) * 1.8
        all_["grown"] = np.minimum(1, grown + faster)
        dies = (0.02 + 0.55 * np.maximum(0, 0.33 - health) / 0.33
                + 0.5 * (all_["age"] > all_["span"]))
        stays = rng.random(len(kind)) >= np.minimum(1, dies)
        for name in names:
            all_[name] = all_[name][stays]
    return all_, full
