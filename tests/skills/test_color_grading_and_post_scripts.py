import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "color-grading-and-post"
LUT = SKILL / "scripts" / "neutral_lut.py"
STACK = SKILL / "scripts" / "post_stack_check.py"


def run(script, *args):
    result = subprocess.run([sys.executable, str(script), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def read_png_rows(path):
    data = path.read_bytes()
    width, height = struct.unpack(">II", data[16:24])
    pos, idat = 8, b""
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if kind == b"IDAT":
            idat += data[pos + 8:pos + 8 + length]
        pos += 12 + length
    raw = zlib.decompress(idat)
    stride = width * 3 + 1
    return width, height, [raw[y * stride + 1:(y + 1) * stride] for y in range(height)]


def write_rows(path, width, rows):
    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, len(rows), 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def test_neutral_strip_layout_matches_unreal(tmp_path):
    out = tmp_path / "n.png"
    code, report = run(LUT, out, "--size", "16")
    assert code == 0, report
    width, height, rows = read_png_rows(out)
    assert (width, height) == (256, 16)
    assert tuple(rows[0][0:3]) == (0, 0, 0)
    assert tuple(rows[0][15 * 3:15 * 3 + 3]) == (255, 0, 0)      # red across a tile
    assert tuple(rows[15][0:3]) == (0, 255, 0)                   # green down
    assert tuple(rows[0][16 * 3:16 * 3 + 3]) == (0, 0, 17)       # blue from tile to tile
    assert run(LUT, "--verify", out)[0] == 1                     # still neutral


def test_graded_strip_verifies_and_cube_and_dry_run(tmp_path):
    out = tmp_path / "n.png"
    run(LUT, out, "--size", "4")
    width, _, rows = read_png_rows(out)
    warm = [bytes(min(255, v + 20) if i % 3 == 0 else v for i, v in enumerate(r)) for r in rows]
    graded = tmp_path / "g.png"
    write_rows(graded, width, warm)
    code, report = run(LUT, "--verify", graded)
    assert code == 0
    assert report["data"]["mean_shift_rgb"][0] > 0
    cube = tmp_path / "n.cube"
    assert run(LUT, cube, "--size", "3")[0] == 0
    lines = cube.read_text(encoding="ascii").splitlines()
    assert lines[1] == "LUT_3D_SIZE 3" and len(lines) == 2 + 27
    assert lines[3] == "0.500000 0.000000 0.000000"              # red changes fastest
    assert run(LUT, tmp_path / "d.png", "--dry-run")[0] == 0
    assert not (tmp_path / "d.png").exists()


def test_sample_stack_passes():
    code, out = run(STACK, SKILL / "assets" / "post-stack.json")
    assert code == 0, out


def test_stack_problems_fail(tmp_path):
    stack = tmp_path / "s.json"
    stack.write_text(json.dumps({
        "lut": {"size": 20},
        "effects": {"motion_blur": {"enabled": True}, "bloom": {"strength": 3}},
        "scenes": {"cave": {"tonemapper": "reinhard", "effects": {"film_grain": 0.5}}},
    }), encoding="utf-8")
    code, out = run(STACK, stack)
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for part in ("no tonemapper", "lut.size", "motion_blur: on without a player toggle",
                 "bloom: strength", "overrides the tonemapper", "no mood line",
                 "turns on film_grain"):
        assert part in text


def test_bad_input_exits_2(tmp_path):
    bad = tmp_path / "s.json"
    bad.write_text("[1, 2]", encoding="utf-8")
    assert run(STACK, bad)[0] == 2
    assert run(LUT, tmp_path / "x.jpg")[0] == 2
    assert run(LUT, tmp_path / "x.png", "--size", "1")[0] == 2
