"""Radiance HDR (.hdr, RGBE) header checks: size, pixel format, panorama shape.

Format: a `#?RADIANCE` or `#?RGBE` first line, header lines (FORMAT=32-bit_rle_rgbe or
32-bit_rle_xyze, EXPOSURE, ...), a blank line, then a resolution line such as `-Y 1024 +X 2048`
(height first in the standard orientation) and the pixel data.
Source: Greg Ward, "The RADIANCE Picture File Format", radsite.lbl.gov/radiance/refer/filefmts.pdf
"""

from __future__ import annotations

import re
from pathlib import Path

from forjia.envelope import BadInput

MAGIC = (b"#?RADIANCE", b"#?RGBE")
FORMATS = {"32-bit_rle_rgbe": "rgbe", "32-bit_rle_xyze": "xyze"}
RESOLUTION = re.compile(rb"^([-+])([XY]) (\d+) ([-+])([XY]) (\d+)$")
MAX_HEADER = 64 * 1024
MAX_SIDE = 16384  # common practice: larger skies rarely load on GPUs with 16k texture limits
BYTES_PER_TEXEL_RGBA16F = 8  # engines import HDR as half-float RGBA (Godot, Unity, Unreal)
MIP_FACTOR = 4 / 3


def read_header(path: Path) -> dict:
    with path.open("rb") as handle:
        head = handle.read(MAX_HEADER)
        size = path.stat().st_size
    lines = head.split(b"\n")
    if not lines or lines[0].strip() not in MAGIC:
        raise BadInput(f"{path.name} is not a Radiance HDR file (no #?RADIANCE line).")
    fmt, index = None, 1
    while index < len(lines) and lines[index].strip():
        key, _, value = lines[index].strip().partition(b"=")
        if key == b"FORMAT":
            fmt = value.decode("ascii", "replace")
        index += 1
    if index + 1 >= len(lines):
        raise BadInput(f"{path.name}: the HDR header has no resolution line.")
    match = RESOLUTION.match(lines[index + 1].strip())
    if not match or match.group(2) == match.group(5):
        raise BadInput(f"{path.name}: unreadable HDR resolution line "
                       f"{lines[index + 1][:40]!r}.")
    first, second = int(match.group(3)), int(match.group(6))
    width, height = (second, first) if match.group(2) == b"Y" else (first, second)
    data_start = sum(len(line) + 1 for line in lines[:index + 2])
    return {"width": width, "height": height, "format": fmt,
            "orientation": lines[index + 1].strip().decode("ascii"),
            "data_bytes": max(size - data_start, 0)}


def analyse(path: Path) -> dict:
    header = read_header(path)
    width, height = header["width"], header["height"]
    warnings = []
    if header["format"] is None:
        warnings.append("no FORMAT line: readers assume 32-bit_rle_rgbe")
    elif header["format"] not in FORMATS:
        warnings.append(f"FORMAT={header['format']} is not RGBE or XYZE")
    if not header["data_bytes"]:
        warnings.append("the file has a header but no pixel data")
    if width != 2 * height:
        warnings.append(f"{width}x{height} is not 2:1: a sky or environment panorama "
                        "(equirectangular) is twice as wide as it is high")
    if max(width, height) > MAX_SIDE:
        warnings.append(f"{max(width, height)} px exceeds {MAX_SIDE} px")
    memory = round(width * height * BYTES_PER_TEXEL_RGBA16F * MIP_FACTOR / 1024**2, 2)
    return {"kind": "texture", "hdr": True, "width": width, "height": height,
            "color": FORMATS.get(header["format"] or "32-bit_rle_rgbe", "unknown"),
            "orientation": header["orientation"], "memory_mb_uncompressed": memory,
            "warnings": warnings}
