"""The close finish of skin: pores, wrinkles, veins, grime and wounds, as colour and relief."""

from __future__ import annotations

import numpy as np
from model_close import Canvas, bend, blur, bright, cloudy, linear, noise, srgb, step


def skin_maps(canvas: Canvas, photo, person, marks: dict, rough: float, head: bool) -> dict:
    """The colour, relief and roughness of the skin. photo is sRGB from 0 to 1."""
    p, tone = canvas.place, linear(photo)
    lum = bright(photo)
    fine, wide = lum - blur(lum, 2.5), blur(lum, 2.5) - blur(lum, 14)
    texel = float(np.median(canvas.across))
    pores = (
        noise(p / max(0.0011, texel * 2.2), 3) * 0.6 + noise(p / max(0.0021, texel * 4), 5) * 0.5
    )
    # a dark line in the photograph is a crease in the skin; stubble is dark too, so it is capped
    relief = (
        np.clip(fine, -0.06, 0.04) * 0.0035
        + np.clip(wide, -0.1, 0.06) * 0.007
        + pores * 0.00005 * (1 if head else 1.6)
    )
    sx, sy = canvas.slopes(relief)
    rig = person.rig
    eyes = [np.asarray(rig.world[rig[f"eye_{s}"]], np.float32) for s in "LR"]
    size = person.height / 1.75
    dry = rough + 0.05 * cloudy(p * 60, 9)
    if head:
        box = person.head_box()
        zero, one = np.asarray(box((0, 0, 0))), np.asarray(box((1, 1, 1)))
        q = p * (one - zero) + zero
        oily = (
            np.exp(-((q[..., 0] / 0.28) ** 2))
            * step(0.25, 0.6, q[..., 1])
            * step(0.3, 0.8, q[..., 2])
        )
        dry = dry - 0.12 * oily
        red = tone[..., 0] / np.clip(tone[..., 1], 0.01, None)
        lips = step(1.9, 2.6, red) * step(0.12, 0.2, q[..., 1]) * step(0.42, 0.34, q[..., 1])
        dry = dry - 0.14 * lips
    dry = dry - 0.6 * np.clip(pores, -1, 0) * 0.06
    if marks.get("pallor"):
        grey = bright(tone)[..., None] * np.array([0.98, 1.0, 1.03])
        tone = tone + (grey - tone) * marks["pallor"] * 0.8
    if marks.get("veins"):
        lines = 1 - np.abs(noise(p * 34 + 0.5 * noise(p * 60, 4)[..., None], 21)) * 7
        lines = np.maximum(lines, 0.7 - np.abs(noise(p * 75, 23)) * 7)
        where = step(-0.1, 0.5, cloudy(p * 14, 25)) * np.clip(blur(np.clip(lines, 0, 1), 1.2), 0, 1)
        tone = tone * (1 - where[..., None] * marks["veins"] * np.array([0.62, 0.45, 0.3]))
    if marks.get("sockets") and head:
        far = (
            np.minimum(
                *(np.linalg.norm((p - e) * np.array([0.85, 1.1, 0.6]), axis=-1) for e in eyes)
            )
            / size
        )
        hollow = step(0.036, 0.014, far) * (0.8 + 0.3 * cloudy(p * 120, 31)) * marks["sockets"]
        tone = tone * (1 - np.clip(hollow, 0, 1)[..., None] * np.array([0.68, 0.84, 0.8]))
        dry = dry - 0.1 * hollow
    if marks.get("grime"):
        ends = [
            np.asarray(rig.world[rig[j]], np.float32)
            for j in ("middle2_L", "middle2_R", "foot_L", "foot_R", "shin_L", "shin_R")
        ]
        near = np.maximum.reduce(
            [np.exp(-((np.linalg.norm(p - e, axis=-1) / (0.13 * size)) ** 2)) for e in ends]
        )
        spots = cloudy(p * 18, 41, 4) + cloudy(p * 70, 43) * 0.5
        dirt = np.clip(step(0.25, 0.9, spots) * 0.75 + near * step(-0.5, 0.6, spots), 0, 1)
        dirt = dirt * marks["grime"]
        tone = tone + (np.array([0.035, 0.026, 0.017]) - tone) * (dirt * 0.85)[..., None]
        dry = dry + 0.2 * dirt
    if marks.get("blood") and head:
        jaw = np.asarray(rig.world[rig["jaw"]], np.float32)
        front = np.array([0, eyes[0][1] - 0.068 * size, jaw[2] + 0.09 * size], np.float32)
        d = np.linalg.norm((p - front) * np.array([1, 0.55, 0.6]), axis=-1) / size
        runs = noise(p * np.array([210, 14, 90]), 51) * 0.5 + cloudy(p * 45, 53)
        wet = step(0.0, 0.14, runs * 0.75 + (0.030 - d) * 18) * step(
            0.03, 0.012, p[..., 1] - front[1]
        )
        wet = wet * marks["blood"]
        tone = tone + (np.array([0.045, 0.004, 0.003]) - tone) * (wet * 0.96)[..., None]
        dry = dry - 0.25 * wet
    dry = np.clip(dry, 0.2, 0.95)
    return {
        "base": srgb(np.clip(tone, 0, 1)),
        "normal": bend(sx, sy),
        "orm": np.dstack([np.ones_like(dry), dry, np.zeros_like(dry)]),
    }
