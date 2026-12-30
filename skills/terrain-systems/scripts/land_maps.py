"""What a finished land offers: slope, sun, water and what covers it. Imported by shape_land.py."""

from __future__ import annotations

import numpy as np
from land_noise import blur, ramp
from land_water import Rivers, distance, flood

SUNS = ((-75, 18), (-40, 38), (0, 50), (40, 38), (75, 18))   # around from the south, and height


def shaded(height, cell: float, east: float, south: float, rise: float):
    """1 where nothing hides a sun in that direction."""
    side = len(height)
    lit = np.ones(height.shape, bool)
    for k in range(1, 40):
        far = k * (1 + k * 0.12)   # near cells one by one, far ones by leaps
        column, row = int(east * far), int(south * far)
        if max(abs(column), abs(row)) >= side:
            break
        here = (slice(max(0, -row), side - max(0, row)),
                slice(max(0, -column), side - max(0, column)))
        there = (slice(max(0, row), side + min(0, row)),
                 slice(max(0, column), side + min(0, column)))
        lit[here] &= height[there] <= height[here] + (far * rise + 0.3) * cell
    return lit


def sunlight(height, cell: float):
    """Share of the sun of a day, about 1 on open flat ground; the south is +z."""
    down, right = np.gradient(height, cell)
    upright = 1 / np.sqrt(1 + right**2 + down**2)
    total = weight = 0.0
    for around, high in SUNS:
        turn, lift = np.radians(around), np.radians(high)
        east, south = np.sin(turn), np.cos(turn)
        facing = (np.sin(lift) - (right * east + down * south) * np.cos(lift)) * upright
        total = total + np.maximum(facing, 0) * shaded(height, cell, east, south, np.tan(lift))
        weight += np.sin(lift)
    return total / weight


def make(height, soil, cell: float, sea: float, land: dict, noise, x, z, rng) -> dict:
    """The maps, in the units of references/shaping-land.md."""
    filled = flood(height, sea, 1e-4 * cell, rng)
    flow = 0.0
    for _ in range(6):
        rivers = Rivers(filled, sea, rng)
        flow = flow + rivers.back(rivers.water(cell * cell), height.shape) / 6
    slope = np.hypot(*np.gradient(blur(height, 0.7), cell))
    sun = np.clip(sunlight(height, cell), 0, 1.4)
    soak = np.log(blur(flow, 1.2) / cell / (slope + 0.03))   # wetness index of Beven and Kirkby
    dry, steep = land["ground"]["dry"], land["ground"]["soil_slope"]
    damp = ((1 - dry) * blur(soak, 1.5) + (0.85 - sun) * 2.5
            + dry * (blur(np.log(flow), 5) - 2 * np.minimum(slope, 1.5)))
    order = np.sort(damp[::3, ::3], axis=None)
    wet = np.interp(damp, order, np.linspace(0, 1, len(order)))
    stream = ramp(2.2e4 + 4e4 * dry, 5e4 + 1.5e5 * dry, flow) * (height > sea)

    earth = np.where(height > sea, soil, 1)
    rock = np.clip(ramp(steep * 0.75, steep * 1.35, slope) * ramp(1.6, 0.2, earth)
                   + ramp(steep * 1.4, steep * 1.9, slope) * 0.8, 0, 1)
    soak = blur(soak, 1)
    scree = (1 - dry) * 0.4 * ramp(steep * 0.45, steep * 0.8, slope) + dry * ramp(0.45, 0.15, slope)
    loose = np.clip(ramp(0.35, 1.6, earth) * scree * (1 - rock)
                    + ramp(9, 11.5, soak) * ramp(0.45, 0.2, slope), 0, 1)
    moist = ramp(3.2, 8.5, soak + (0.9 - sun) * 3)
    green = ((1 - dry) * (moist * 0.6 + 0.5) * (1 - rock) * ramp(steep * 1.9, steep * 1.2, slope)
             * (1 - loose * 0.85) + dry * moist * ramp(0.5, 0.2, slope))
    maps = {"height": height, "soil": soil, "slope": slope, "sun": sun, "wet": wet,
            "stream": stream}
    if land["water"]["sea_m"] is not None:
        above = height - sea + (noise.layers(x / 60 + 7, z / 60 + 2, 4) - 0.5) * 3
        loose = np.maximum(loose, ramp(4.2, 2.2, above) * ramp(0.6, 0.3, slope))
        green = green * ramp(2.5, 5, above)
        maps["shore"] = distance(height <= sea, cell, 80)
    return maps | {"rock": rock, "loose": loose, "green": np.clip(green, 0, 1)}
