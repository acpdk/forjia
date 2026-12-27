"""Frames within the colours and tiles of old consoles. Not a command."""

from __future__ import annotations

import itertools
import math

from sprite_sheet import nearest
from style_fields import rgb

HANDHELD = ("#0f380f", "#306230", "#8bac0f", "#9bbc0f")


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
