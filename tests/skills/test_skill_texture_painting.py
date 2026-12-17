"""Tests for skills/texture-painting/scripts/map_set_check.py."""

import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/texture-painting/scripts/map_set_check.py"


def write_png(path: Path, width: int, height: int, pixel, filter_type: int = 0) -> None:
    channels = len(pixel)
    colour = {1: 0, 3: 2, 4: 6}[channels]
    row = bytes(pixel) * width
    if filter_type == 2:  # Up filter: every row after the first is all zeros
        raw = b"\x00" + row + (b"\x02" + bytes(len(row))) * (height - 1)
    else:
        raw = (b"\x00" + row) * height

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(
            ">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, colour, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout)


def good_set(folder: Path) -> None:
    write_png(folder / "crate_basecolor.png", 64, 64, (120, 90, 60))
    write_png(folder / "crate_normal.png", 64, 64, (128, 128, 255), filter_type=2)
    write_png(folder / "crate_metallic.png", 64, 64, (0,))
    rough = folder / "crate_roughness.png"
    write_png(rough, 64, 64, (180,))


def test_complete_set_passes_except_flat_roughness(tmp_path):
    good_set(tmp_path)
    code, result = run(tmp_path)
    assert code == 1
    assert result["problems"] == ["crate_roughness.png: roughness is nearly flat; vary it with "
                                  "the surface detail"]
    assert set(result["maps"]) == {"basecolor", "normal", "metallic", "roughness"}


def test_missing_wrong_size_and_bad_normal(tmp_path):
    write_png(tmp_path / "rock_albedo.png", 64, 64, (250, 250, 250))
    write_png(tmp_path / "rock_nor.png", 100, 64, (200, 40, 40))
    code, result = run(tmp_path, "--set", "orm")
    text = "\n".join(result["problems"])
    assert code == 1
    assert "missing orm map" in text
    assert "not a power of two" in text
    assert "far from (128,128,255)" in text
    assert "outside 30-240" in text
    assert "different sizes" in text


def test_bad_folder(tmp_path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "none")],
                            capture_output=True, text=True)
    assert result.returncode == 2
