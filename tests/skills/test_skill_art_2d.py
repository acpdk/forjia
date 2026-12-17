"""Tests for skills/art-2d/scripts (sprite_check.py, export_icons.py)."""

import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/art-2d/scripts"


def write_png(path: Path, width: int, height: int, colour_type: int = 6) -> None:
    channels = {0: 1, 2: 3, 6: 4}[colour_type]
    raw = (b"\x00" + bytes(width * channels)) * height

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(
            ">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, colour_type, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def run(script, *args):
    result = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def test_frames_pass_and_fail(tmp_path):
    for i in range(4):
        write_png(tmp_path / f"run_{i:02d}.png", 32, 32)
    code, out = run("sprite_check.py", tmp_path, "--expect-count", "4", "--json")
    assert code == 0, out
    write_png(tmp_path / "run_04.png", 33, 32, colour_type=2)
    code, out = run("sprite_check.py", tmp_path, "--json")
    problems = "\n".join(json.loads(out)["problems"])
    assert code == 1
    assert "different sizes" in problems and "no transparency" in problems


def test_sheet_division_with_spacing(tmp_path):
    sheet = tmp_path / "tiles.png"
    write_png(sheet, 2 * 1 + 4 * 16 + 3 * 1, 16 + 2)  # margin 1, spacing 1, 4 tiles
    code, out = run("sprite_check.py", sheet, "--frame", "16x16", "--spacing", "1",
                    "--margin", "1", "--json")
    assert code == 0, out
    assert json.loads(out)["columns"] == 4
    code, out = run("sprite_check.py", sheet, "--frame", "16x16", "--json")
    assert code == 1


def test_sprite_check_bad_input(tmp_path):
    assert run("sprite_check.py", tmp_path / "missing.png")[0] == 2


def test_export_icons_dry_run(tmp_path):
    svg = tmp_path / "heart.svg"
    svg.write_text("<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16'/>")
    code, out = run("export_icons.py", svg, "--sizes", "16,32", "--out", tmp_path / "png",
                    "--dry-run", "--inkscape", "inkscape")
    commands = json.loads(out)["data"]["commands"]
    assert code == 0
    assert len(commands) == 2
    assert "--export-type=png" in commands[0] and "-w" in commands[0]


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX shell fake")
def test_export_icons_detects_wrong_size(tmp_path):
    fake = tmp_path / "inkscape"
    helper = tmp_path / "fake.py"
    helper.write_text(
        "import sys, struct, zlib\n"
        "out = [a.split('=', 1)[1] for a in sys.argv if a.startswith('--export-filename=')][0]\n"
        "def chunk(k, b):\n"
        "    return struct.pack('>I', len(b)) + k + b + struct.pack('>I', zlib.crc32(k + b))\n"
        "hdr = struct.pack('>IIBBBBB', 10, 10, 8, 6, 0, 0, 0)\n"
        "open(out, 'wb').write(b'\\x89PNG\\r\\n\\x1a\\n' + chunk(b'IHDR', hdr)"
        " + chunk(b'IDAT', zlib.compress(bytes(410))) + chunk(b'IEND', b''))\n")
    fake.write_text(f"#!/bin/sh\nexec {sys.executable} {helper} \"$@\"\n")
    fake.chmod(0o755)
    svg = tmp_path / "heart.svg"
    svg.write_text("<svg/>")
    code, out = run("export_icons.py", svg, "--sizes", "16", "--out", tmp_path / "png",
                    "--inkscape", fake)
    assert code == 1
    assert "expected 16x16" in json.loads(out)["data"]["problems"][0]
