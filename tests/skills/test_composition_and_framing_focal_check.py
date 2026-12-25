import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "composition-and-framing"
          / "scripts" / "focal_check.py")
DARK, ORANGE = (30, 35, 50), (230, 140, 40)


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def png(path, width, height, pixel):
    raw = b"".join(b"\x00" + bytes(c for x in range(width) for c in pixel(x, y))
                   for y in range(height))

    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return path


def blob(cx, cy, r=10):
    return lambda x, y: (x - cx) ** 2 + (y - cy) ** 2 < r * r


def test_a_wide_flat_colour_pulls_less_than_a_figure_in_front_of_a_plain_wall(tmp_path):
    figure, inside = blob(128, 30, 12), blob(128, 30, 9)

    def pixel(x, y):
        if inside(x, y):
            return 225, 180, 150
        if figure(x, y):
            return 60, 40, 35
        return (200, 60, 40) if y > 60 else (150, 150, 160)

    code, out = run(png(tmp_path / "f.png", 192, 108, pixel), "--focus", "0.58,0.1,0.18,0.35")
    assert code == 0, out


def test_subject_on_a_third_passes_and_writes_overlay(tmp_path):
    on_third = blob(128, 36)
    frame = png(tmp_path / "f.png", 192, 108, lambda x, y: ORANGE if on_third(x, y) else DARK)
    overlay = tmp_path / "o.png"
    code, out = run(frame, "--focus", "0.55,0.15,0.2,0.35", "--out", overlay)
    assert code == 0, out
    assert out["data"]["peak_in_focus"] is True
    assert out["data"]["third_distance"] < 0.05
    assert overlay.read_bytes().startswith(b"\x89PNG")


def test_brighter_spot_outside_focus_fails(tmp_path):
    goal, lamp = blob(128, 36, 6), blob(40, 80, 12)

    def pixel(x, y):
        if lamp(x, y):
            return (255, 250, 220)
        return (120, 80, 40) if goal(x, y) else DARK

    code, out = run(png(tmp_path / "f.png", 192, 108, pixel), "--focus", "0.55,0.15,0.2,0.35")
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "outside the focus" in text and "competing" in text


def test_report_only_without_focus(tmp_path):
    code, out = run(png(tmp_path / "f.png", 64, 36, lambda x, y: DARK))
    assert code == 0
    assert "peak_in_focus" not in out["data"]


def test_bad_input_exits_2(tmp_path):
    bad = tmp_path / "x.png"
    bad.write_bytes(b"not a png")
    assert run(bad)[0] == 2
    frame = png(tmp_path / "f.png", 8, 8, lambda x, y: DARK)
    assert run(frame, "--focus", "0.9,0.9,0.5,0.5")[0] == 2
