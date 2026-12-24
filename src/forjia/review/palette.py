"""Palette gate: textures and captures must use the colours of the game's style bible.

Reads the `## Palette` section of docs/style-bible.md (`#rrggbb` values), reduces each image to its
dominant colours and measures how much of it sits near a palette colour in CIELAB. A free or
generated asset that was not recoloured to the bible fails, which is how a stock CC0 look or a
generic AI colour scheme shows up before a person sees it.
"""

from __future__ import annotations

import re
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ToolMissing, checked
from forjia.locations import find_project
from forjia.texture.pack import PILLOW_HINT

HEX_RE = re.compile(r"#([0-9a-fA-F]{6})\b")
HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
SAMPLE_PX = 128
DOMINANT_COLOURS = 12
# ForjIA defaults: ΔE76 of about 2.3 is a just-noticeable difference (Sharma 2003); 25 keeps
# shading, wear and lighting of one palette colour while rejecting a different hue family.
NEAR_DELTA_E = 25.0
MIN_SHARE = 0.7
SHADOW_L = 12.0          # near-black pixels (shadows, outlines) belong to every palette
LIGHTNESS_WEIGHT = 0.5   # light and shade move lightness: weigh it half against hue and chroma
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")
DEFAULT_BIBLE = "docs/style-bible.md"


def bible_palette(markdown: str) -> list[str]:
    current, lines = None, []
    for line in markdown.splitlines():
        heading = HEADING_RE.match(line)
        if heading:
            current = heading.group(1).strip().lower()
        elif current == "palette":
            lines.append(line)
    return [f"#{value.lower()}" for value in HEX_RE.findall("\n".join(lines))]


def _linear(channel: float) -> float:
    channel /= 255
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def to_lab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    r, g, b = (_linear(c) for c in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def distance(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return ((LIGHTNESS_WEIGHT * (a[0] - b[0])) ** 2 + (a[1] - b[1]) ** 2
            + (a[2] - b[2]) ** 2) ** 0.5


def hex_rgb(value: str) -> tuple[int, int, int]:
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def on_palette_share(colours: list[tuple[int, tuple[int, int, int]]], palette: list[str],
                     near: float = NEAR_DELTA_E) -> tuple[float, list[str]]:
    """Share of pixels near a palette colour, and the off-palette colours that cover most."""
    targets = [to_lab(hex_rgb(p)) for p in palette]
    total = sum(count for count, _ in colours) or 1
    near_count, off = 0, []
    for count, rgb in sorted(colours, reverse=True):
        lab = to_lab(rgb)
        if lab[0] < SHADOW_L or min(distance(lab, t) for t in targets) <= near:
            near_count += count
        else:
            off.append("#" + "".join(f"{c:02x}" for c in rgb))
    return near_count / total, off[:3]


def _dominant(path: Path) -> list[tuple[int, tuple[int, int, int]]]:
    """Dominant colours of the opaque pixels, as (pixel count, rgb)."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise ToolMissing("Pillow", PILLOW_HINT, "compare colours with the palette") from exc
    with Image.open(path) as image:
        image = image.convert("RGBA")
        image.thumbnail((SAMPLE_PX, SAMPLE_PX))
        raw = image.tobytes()
    opaque = [tuple(raw[i:i + 3]) for i in range(0, len(raw), 4) if raw[i + 3] >= 128]
    if not opaque:
        return []
    strip = Image.new("RGB", (len(opaque), 1))
    strip.putdata(opaque)
    quantized = strip.quantize(DOMINANT_COLOURS)
    lookup = quantized.getpalette()
    return [(count, tuple(lookup[i * 3:i * 3 + 3]))
            for count, i in quantized.getcolors(DOMINANT_COLOURS)]


def images(paths: list[str]) -> list[Path]:
    """The images of files and folders. The run's own `.forjia` inside a folder is left out,
    unless the caller names it or a folder in it."""
    found: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found += sorted(p for p in path.rglob("*") if p.suffix.lower() in IMAGE_SUFFIXES
                            and ".forjia" not in p.relative_to(path).parts)
        elif path.is_file():
            found.append(path)
        else:
            raise BadInput(f"Not found: {raw}")
    return [f for f in found if f.suffix.lower() in IMAGE_SUFFIXES]


def gate(paths: list[str], bible: str | None = None, near: float = NEAR_DELTA_E) -> Envelope:
    bible_path = Path(bible) if bible else (find_project() or Path.cwd()) / DEFAULT_BIBLE
    if not bible_path.is_file():
        raise BadInput(f"No style bible at {bible_path}: write it with game-soul first.")
    palette = bible_palette(bible_path.read_text(encoding="utf-8"))
    if len(palette) < 2:
        raise BadInput(f"{bible_path} has no '## Palette' with #rrggbb colours.")
    files = images(paths)
    if not files:
        raise BadInput("No images found (png, jpg, webp).")
    problems, results = [], []
    for path in files:
        share, off = on_palette_share(_dominant(path), palette, near)
        results.append({"path": str(path), "on_palette": round(share, 3), "off_palette": off})
        if share < MIN_SHARE:
            problems.append(f"{path.name}: {share:.0%} on the bible palette (need "
                            f"{MIN_SHARE:.0%}); off-palette colours {', '.join(off)}: recolour "
                            "it to the palette")
    return checked(problems, f"{len(files)} image(s) use the bible palette.",
                   f"{len(problems)} image(s) off the bible palette.",
                   {"palette": palette, "images": results})
