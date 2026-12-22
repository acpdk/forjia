"""Shared by sprite_kit.py, pixel_tiles.py and pixel_fx.py: colour ramps, palettes and sheets.

Not a command.
"""

from __future__ import annotations

import colorsys
import json
import re
from pathlib import Path

import pixel_sprite

LEVELS = 5            # shades per colour: 0 darkest to 4 lightest
HEX = re.compile(r"#[0-9a-fA-F]{6}")


class InputError(ValueError):
    pass


# ---------------------------------------------------------------- colour ramps

def ramp(value: str) -> list[str]:
    """Five shades of a colour: shadows darker, richer and towards blue, lights towards yellow."""
    red, green, blue = (int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))
    hue, sat, bright = colorsys.rgb_to_hsv(red, green, blue)
    out = []
    for dim, rich, turn in ((0.30, 1.25, 0.05), (0.52, 1.18, 0.035), (0.76, 1.08, 0.018),
                            (1.0, 1.0, 0.0), (1.0, 0.62, -0.02)):
        target = 0.68 if turn > 0 else 0.15
        near = ((target - hue + 0.5) % 1.0) - 0.5
        shift = max(-abs(turn), min(abs(turn), near)) if sat > 0.02 else 0.0
        lit = bright * dim if dim < 1 or rich == 1 else bright + (1 - bright) * 0.45
        extra = 0.06 if turn > 0 else 0.0  # even a grey gets a cool shadow
        rgb = colorsys.hsv_to_rgb((hue + shift) % 1.0 if sat > 0.02 else 0.62,
                                  min(1.0, sat * rich + extra), lit)
        out.append("#" + "".join(f"{round(c * 255):02x}" for c in rgb))
    return out


def nearest(value: str, allowed: list[str]) -> str:
    def rgb(text):
        return [int(text[i:i + 2], 16) for i in (1, 3, 5)]
    r, g, b = rgb(value)

    def distance(other):
        x, y, z = rgb(other)
        mean = (r + x) / 2  # "redmean" weighting: closer to the eye than plain RGB
        return (2 + mean / 256) * (r - x) ** 2 + 4 * (g - y) ** 2 \
            + (2 + (255 - mean) / 256) * (b - z) ** 2
    return min(allowed, key=distance)


def read_allowed(source: str | None) -> list[str]:
    """Hex colours of a palette argument: a list, or a file (the bible's ## Palette section)."""
    if not source:
        return []
    if source.startswith("#") and HEX.match(source):
        found = HEX.findall(source)
    else:
        try:
            text = Path(source).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise InputError(f"cannot read the palette {source}: {exc}") from exc
        section = re.search(r"^##\s+Palette\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
        found = HEX.findall(section.group(1) if section else text)
    if not found:
        raise InputError(f"no #rrggbb colours in {source}")
    return sorted({c.lower() for c in found})


# ---------------------------------------------------------------- sheets

def sheet_files(name: str, pixels: dict, clips: dict, pivot, out: Path, picture: str | None,
                zoom: int, scale: int = 1) -> list[tuple[Path, bytes]]:
    """(path, content) of every frame, the sheet with one clip per row, its JSON and preview."""
    first = next(iter(pixels.values()))
    width, height = len(first[0]), len(first)
    lines = [c["frames"] for c in clips.values()] or [list(pixels)]
    columns = max(len(line) for line in lines)
    sheet, layout = [], {}
    for r, names in enumerate(lines):
        for c, frame in enumerate(names):
            layout[frame] = {"frame": {"x": c * width, "y": r * height, "w": width, "h": height}}
        for y in range(height):
            sheet.append([px for n in names for px in pixels[n][y]]
                         + [(0, 0, 0, 0)] * (width * (columns - len(names))))
    writes = [(out / f"{n}.png", pixel_sprite.png_bytes(p)) for n, p in pixels.items()]
    if clips:
        info = {"frames": layout, "clips": clips,
                "meta": {"image": f"{name}.png", "scale": scale, "pivot": list(pivot),
                         "size": {"w": width * columns, "h": height * len(lines)}}}
        writes += [(out / f"{name}.png", pixel_sprite.png_bytes(sheet)),
                   (out / f"{name}.json", json.dumps(info, indent=2).encode())]
    if picture:
        writes.append((Path(picture), pixel_sprite.png_bytes(enlarge(sheet, zoom))))
    return writes


def save(writes: list[tuple[Path, bytes]], dry_run: bool) -> list[str]:
    for path, content in writes:
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    return [str(path) for path, _ in writes]


def enlarge(rows: list[list[tuple]], zoom: int) -> list[list[tuple]]:
    """The picture enlarged on a grey checkerboard, to judge edges and transparency."""
    out = []
    for y, row in enumerate(rows):
        line = []
        for x, pixel in enumerate(row):
            ground = (92, 104, 124, 255) if (x // 8 + y // 8) % 2 else (108, 121, 142, 255)
            line += [pixel if pixel[3] else ground] * zoom
        out += [line] * zoom
    return out
