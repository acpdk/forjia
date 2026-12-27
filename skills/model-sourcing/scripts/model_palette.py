"""The palette a model takes from the style bible, and the small picture that holds it."""

from __future__ import annotations

import re
import struct
import zlib
from pathlib import Path

from model_math import InputError

ROLES = ("main", "accent", "skin", "dark", "hair", "light")
DEFAULT_PALETTE = ("#55687a", "#c8823a", "#e0b48c", "#2a2630", "#5a3a2a", "#f2d27a")
HEX_RE = re.compile(r"#([0-9a-fA-F]{6})\b")
CELL_PX, GRID = 4, 4  # palette texture: 4 x 4 cells of 4 px = 16 px (glTF needs no power of 2)


def read_palette(text: str | None, bible: str | None) -> dict[str, str]:
    values: list[str] = []
    if text:
        values = [v.strip().lower() for v in text.split(",") if v.strip()]
    elif bible:
        try:
            markdown = Path(bible).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise InputError(f"cannot read the style bible {bible}: {exc}") from exc
        section, current = [], None
        for line in markdown.splitlines():
            heading = re.match(r"^##\s+(.+?)\s*$", line)
            if heading:
                current = heading.group(1).strip().lower()
            elif current == "palette":
                section.append(line)
        values = [f"#{v.lower()}" for v in HEX_RE.findall("\n".join(section))]
        if not values:
            raise InputError(f"{bible} has no #rrggbb colours in its '## Palette' section")
    for value in values:
        if not re.fullmatch(r"#[0-9a-f]{6}", value):
            raise InputError(f"palette colour {value!r} is not #rrggbb")
    chosen = dict(zip(ROLES, values))
    for role, fallback in zip(ROLES, DEFAULT_PALETTE):
        if role not in chosen:
            chosen[role] = shade(values[0], role) if values else fallback
    return chosen


def shade(base: str, role: str) -> str:
    """A colour derived from the first palette colour for a role the palette did not name."""
    r, g, b = (int(base[i:i + 2], 16) for i in (1, 3, 5))
    factor = {"accent": 1.35, "skin": 1.6, "dark": 0.35, "hair": 0.6, "light": 1.8}[role]
    return "#" + "".join(f"{min(255, int(c * factor)):02x}" for c in (r, g, b))


def palette_png(colours: list[str]) -> bytes:
    grid = grid_for(len(colours))
    size = CELL_PX * grid
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            index = (y // CELL_PX) * grid + x // CELL_PX
            value = colours[index] if index < len(colours) else colours[0]
            row += bytes(int(value[i:i + 2], 16) for i in (1, 3, 5))
        rows.append(bytes(row))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def grid_for(count: int) -> int:
    """Cells per side of the palette texture: 4 holds 16 colours, 8 holds 64."""
    if count > 64:
        raise InputError(f"{count} colours; a palette texture holds 64")
    return GRID if count <= GRID * GRID else GRID * 2


def cell_uv(index: int, grid: int = GRID) -> tuple[float, float]:
    return (((index % grid) + 0.5) / grid, ((index // grid) + 0.5) / grid)
