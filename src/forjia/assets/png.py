"""PNG header checks: size, bit depth, channels, power of two."""

from __future__ import annotations

import struct
from pathlib import Path

from forjia.envelope import BadInput

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
IHDR = struct.Struct(">IIBBBBB")
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
COLOR_NAMES = {0: "gray", 2: "rgb", 3: "palette", 4: "gray-alpha", 6: "rgba"}
MAX_SIDE = 8192
BYTES_PER_TEXEL_RGBA8 = 4
MIP_FACTOR = 4 / 3


def is_power_of_two(value: int) -> bool:
    return value > 0 and value & (value - 1) == 0


def read_header(path: Path) -> dict:
    with path.open("rb") as handle:
        head = handle.read(8 + 8 + IHDR.size)
    if head[:8] != PNG_SIGNATURE or head[12:16] != b"IHDR":
        raise BadInput(f"{path.name} is not a PNG file.")
    width, height, depth, color, _, _, interlace = IHDR.unpack_from(head, 16)
    return {"width": width, "height": height, "bit_depth": depth, "color_type": color,
            "interlaced": bool(interlace)}


def memory_mb(width: int, height: int) -> float:
    """Uncompressed RGBA8 with a full mip chain; compressed formats are 4–8x smaller."""
    return round(width * height * BYTES_PER_TEXEL_RGBA8 * MIP_FACTOR / 1024**2, 2)


def analyse(path: Path) -> dict:
    header = read_header(path)
    width, height = header["width"], header["height"]
    warnings = []
    if not (is_power_of_two(width) and is_power_of_two(height)):
        warnings.append(f"{width}x{height} is not a power of two: no mipmaps or block "
                        "compression on some platforms")
    if max(width, height) > MAX_SIDE:
        warnings.append(f"{max(width, height)} px exceeds {MAX_SIDE} px")
    if header["interlaced"]:
        warnings.append("interlaced PNG: slower to load, no benefit in games")
    if header["color_type"] == 3:
        warnings.append("palette PNG: engines expand it to RGBA on import")
    return {
        "kind": "texture", **header, "color": COLOR_NAMES.get(header["color_type"], "unknown"),
        "channels": CHANNELS.get(header["color_type"], 0),
        "memory_mb_uncompressed": memory_mb(width, height), "warnings": warnings,
    }
