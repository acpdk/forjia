"""The close finish of clothes: fabric, folds, seams, wear, dirt and torn hems."""

from __future__ import annotations

import math

import numpy as np
from model_close import Canvas, bend, blur, bright, cloudy, linear, noise, srgb, step, unbend
from model_skin import Surface


def limbs(rig) -> list[tuple]:
    out = []
    for s in "LR":
        out += [
            (f"upperarm_{s}", f"forearm_{s}"),
            (f"forearm_{s}", f"hand_{s}"),
            (f"thigh_{s}", f"shin_{s}"),
            (f"shin_{s}", f"foot_{s}"),
        ]
    return [tuple(np.asarray(rig.world[rig[j]], np.float32) for j in pair) for pair in out]


def folds(p, person, dress: bool):
    """The relief of cloth in metres: pressed together at the joints, long where it hangs."""
    rig, size = person.rig, person.height / 1.75
    p = p / size
    level = {j: rig.world[rig[j]][1] / size for j in ("hips", "chest", "neck", "shin_L")}
    out = np.zeros(p.shape[:-1], np.float32)
    share = np.zeros_like(out)
    warp = np.stack([noise(p * 7, 60 + k) for k in range(3)], -1) * 0.02
    q = p + warp
    pairs = limbs(rig)
    for k, (a, b) in enumerate(pairs):
        if dress and k % 4 > 1:
            continue
        a, b = a / size, b / size
        way = b - a
        length = float(np.linalg.norm(way))
        way = way / length
        along = (q - a) @ way
        off = q - a - along[..., None] * way
        near = (
            np.exp(-((np.linalg.norm(off, axis=-1) / 0.11) ** 4))
            * step(-0.05, 0.03, along)
            * step(length + 0.05, length - 0.03, along)
        )
        side = off + 0.45 * along[..., None] * np.array([0, 0, 1])  # folds run slightly askew
        spot = np.stack([along * 27, side[..., 2] * 9, side[..., 0] * 9], -1)
        ridge = 1 - np.abs(noise(spot, 70 + k)) * 2
        joint = length if k % 2 == 0 else 0.0  # the elbow or the knee
        press = np.exp(-(((along - joint) / 0.085) ** 2))
        press = press + 0.6 * np.exp(-(((along - (0 if k % 2 == 0 else length)) / 0.07) ** 2))
        out += near * ridge * (0.0009 + 0.0040 * press)
        share += near
    trunk = np.clip(1 - share, 0, 1)
    around = np.arctan2(p[..., 0], p[..., 2]) * 0.14
    waist = np.exp(-(((p[..., 1] - level["hips"] - 0.1) / 0.09) ** 2))
    flat = np.stack([around * 9, p[..., 1] * 21 + around * 7, p[..., 2] * 3], -1)
    out += trunk * (1 - np.abs(noise(flat, 81)) * 2) * (0.0012 + 0.0030 * waist)
    if dress:
        hang = step(level["chest"], level["hips"] - 0.15, p[..., 1])
        drape = np.stack([around * 34, p[..., 1] * 1.6, np.zeros_like(around)], -1)
        out += trunk * hang * noise(drape, 83) * 0.011
        out += trunk * noise(np.stack([around * 60, p[..., 1] * 5, around * 0], -1), 85) * 0.0022
    return out * size


def parts(surface: Surface) -> np.ndarray:
    """For every point, the height of the middle of the piece of cloth it belongs to."""
    group = list(range(len(surface.points)))

    def top(i):
        while group[i] != i:
            group[i] = group[group[i]]
            i = group[i]
        return i

    for face in surface.faces:
        first = top(face[0])
        for i in face[1:]:
            group[top(i)] = first
    group = np.array([top(i) for i in range(len(group))])
    y = np.asarray(surface.points)[:, 1]
    total = np.zeros(len(y))
    count = np.bincount(group, minlength=len(y))
    np.add.at(total, group, y)
    return (total / np.maximum(count, 1))[group]


def cloth_maps(
    canvas: Canvas,
    photo,
    normal,
    person,
    colours: dict,
    look: dict,
    rough: float,
    dress: bool,
    shoes: bool = False,
) -> dict:
    """The colour, relief, roughness and holes of a garment.

    colours: linear colours for "top" and "bottom"; None keeps the photograph's own colour."""
    p, size = canvas.place, person.height / 1.75
    tone = linear(photo)
    lum = bright(tone)
    waist = person.rig.world[person.rig["hips"]][1] + 0.02 * size
    upper = canvas.extra[..., 0] > waist
    for name, where in (("top", upper), ("bottom", ~upper)):
        colour, area = colours.get(name), where & canvas.cover
        if colour is None or not area.any():
            continue
        shade = lum / max(1e-3, float(np.median(lum[area])))
        shade = np.clip(shade, 0.25, 2.2)[..., None] ** 0.8
        tone = np.where(where[..., None], np.asarray(colour, np.float32) * shade, tone)
    height = folds(p, person, dress) * look["folds"] if not shoes else np.zeros(p.shape[:2])
    detail = lum - blur(lum, 2.0)
    height = height + np.clip(detail, -0.08, 0.08) * 0.003
    sx, sy = canvas.slopes(height)
    if normal is not None:
        nx, ny = unbend(normal)
        sx, sy = sx + nx * 1.5, sy + ny * 1.5
    # where the relief is hollow it is dark, where it stands out it is worn
    hollow = (np.roll(sx, -1, 1) - np.roll(sx, 1, 1)) + (np.roll(sy, -1, 0) - np.roll(sy, 1, 0))
    hollow = hollow * canvas.cover
    curve = blur(hollow, 1.2) * 0.9 + blur(hollow, 5) * 1.6
    cavity = np.clip(1 - np.clip(curve, 0, 0.45), 0, 1)
    ridge = np.clip(-curve * 1.5, 0, 0.6)
    mottled = cloudy(p * 9, 91, 4)
    tone = tone * (1 + 0.16 * mottled + 0.10 * noise(p / 0.0035, 93))[..., None]
    worn = np.clip(ridge * 1.6 * (0.5 + step(-0.4, 0.6, mottled)), 0, 1) * look["wear"]
    pale = bright(tone)[..., None] * 1.7 + 0.03
    tone = tone + (pale - tone) * worn[..., None] * 0.7
    tone = tone * (cavity[..., None] ** 0.9)
    dirt = step(0.55 * size, 0.0, p[..., 1]) * 0.8 + step(0.15, 0.9, cloudy(p * 6, 95, 4)) * 0.8
    dirt = np.clip(dirt * (0.55 + 0.6 * cloudy(p * 25, 97, 3)) + (1 - cavity) * 0.4, 0, 1)
    tone = tone + (np.array([0.075, 0.057, 0.037]) - tone) * (dirt * look["dirt"])[..., None]
    dry = rough + 0.08 * mottled - 0.12 * worn
    if look["stains"]:
        blot = cloudy(p * 7 + 3, 101, 4) + 0.35 * cloudy(p * 30, 103)
        rim = np.exp(-(((blot - 0.32) / 0.035) ** 2)) * 0.55 + step(0.3, 0.42, blot) * 0.6
        tone = tone * (1 - (rim * look["stains"])[..., None] * np.array([0.42, 0.56, 0.74]))
        old = step(0.42, 0.6, cloudy(p * 8 + 9, 105, 4) + 0.3 * noise(p * 50, 107))
        tone = (
            tone + (np.array([0.06, 0.010, 0.006]) - tone) * (old * look["stains"] * 0.8)[..., None]
        )
    out = {
        "base": srgb(np.clip(tone, 0, 1)),
        "normal": bend(sx, sy),
        "orm": np.dstack([cavity, np.clip(dry, 0.25, 1), np.zeros_like(dry)]),
    }
    if look["torn"]:
        low = canvas.extra[..., 1]  # metres above the hem straight below
        ragged = 0.5 + 0.5 * noise(
            np.stack([p[..., 0] * 38, p[..., 1] * 5, p[..., 2] * 38], -1), 111
        )
        ragged = ragged * 0.6 + 0.4 * (0.5 + 0.5 * noise(p * np.array([120, 14, 120]), 113))
        gone = low < ragged**2 * 0.17 * look["torn"] * size
        holes = cloudy(p * 13 + 5, 115, 4) > 0.95 - 0.25 * look["torn"]
        out["alpha"] = np.where(gone | holes, 0.0, 1.0)
        frayed = step(0.03, 0.0, low - ragged**2 * 0.17 * look["torn"] * size)
        out["base"] = out["base"] * (1 - 0.35 * frayed[..., None])
    return out


def hem(surface: Surface) -> np.ndarray:
    """For every point, metres above the lowest edge of the cloth in its direction."""
    p = np.asarray(surface.points)
    edge = sorted({i for e in surface.border() for i in e})
    if not edge:
        return np.full(len(p), 9.0)
    rim = p[edge]
    rim = rim[rim[:, 1] < p[:, 1].min() + 0.25 * np.ptp(p[:, 1])]
    if not len(rim):
        return np.full(len(p), 9.0)
    turn = np.arctan2(p[:, 0], p[:, 2])
    rim_turn = np.arctan2(rim[:, 0], rim[:, 2])
    gap = np.abs((turn[:, None] - rim_turn[None] + math.pi) % (2 * math.pi) - math.pi)
    return p[:, 1] - rim[gap.argmin(1), 1]


def loosen(surface: Surface, person, amount: float) -> None:
    """Cloth that hangs from the chest instead of holding the waist."""
    rig, p = person.rig, np.asarray(surface.points, np.float64)
    top, low = rig.world[rig["chest"]][1], rig.world[rig["hips"]][1] - 0.04 * person.height
    axis = rig.world[rig["spine"]]
    owner = [rig.names[max(row, key=row.get)] for row in surface.weights]
    middle = ("hips", "spine", "chest", "neck", "thigh_L", "thigh_R")
    trunk = np.array([o in middle for o in owner])
    flat = p[:, [0, 2]] - (axis[0], axis[2])
    turn, far = np.arctan2(flat[:, 0], flat[:, 1]), np.hypot(*flat.T)

    def ring(level):
        near = trunk & (np.abs(p[:, 1] - level) < 0.035 * person.height)
        bins = np.linspace(-math.pi, math.pi, 25)
        middle = (bins[1:] + bins[:-1]) / 2
        gap = np.abs((turn[None] - middle[:, None] + math.pi) % (2 * math.pi) - math.pi)
        wide = np.where(near[None] & (gap < 0.3), far[None], 0).max(1)
        full = wide > 0
        return np.interp(turn, middle[full], wide[full], period=2 * math.pi) if full.any() else far

    upper, under = ring(top), ring(low)
    t = np.clip((top - p[:, 1]) / (top - low), 0, None)
    wanted = np.where(t < 1, upper + (under - upper) * t, under * (1 + 0.10 * (t - 1)))
    grow = np.maximum(wanted / np.maximum(far, 1e-6), 1)
    grow = 1 + (grow - 1) * amount * trunk * step(0, 0.25, t)
    p[:, 0] = axis[0] + flat[:, 0] * grow
    p[:, 2] = axis[2] + flat[:, 1] * grow
    surface.points = [tuple(float(c) for c in row) for row in p]
