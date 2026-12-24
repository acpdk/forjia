import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "lighting-and-mood" / "scripts"
          / "value_report.py")


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def png(path, rows, colour=2):
    """Write RGB rows; odd rows use the Up filter to exercise decoding."""
    width = len(rows[0])
    raw, previous = b"", bytes(width * 3)
    for index, row in enumerate(rows):
        line = bytes(c for px in row for c in px)
        if index % 2:
            raw += b"\x02" + bytes((a - b) & 0xFF for a, b in zip(line, previous))
        else:
            raw += b"\x00" + line
        previous = line

    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, len(rows), 8, colour, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return path


def test_mid_grey_with_bright_goal_passes(tmp_path):
    rows = [[(90, 90, 90)] * 10 for _ in range(10)]
    for y in range(4, 6):
        for x in range(4, 6):
            rows[y][x] = (200, 200, 200)
    gray = tmp_path / "gray.png"
    code, out = run(png(tmp_path / "c.png", rows), "--focus", "0.4,0.4,0.2,0.2",
                    "--min-focus-delta", "20", "--out", gray)
    assert code == 0, out
    assert out["data"]["focus_mean"] == 200.0
    assert out["data"]["focus"] == {"fractions": [0.4, 0.4, 0.2, 0.2], "pixels": [4, 4, 2, 2]}
    assert gray.read_bytes().startswith(b"\x89PNG")
    code, again = run(gray)
    assert again["data"]["mean"] == out["data"]["mean"]


def test_clipped_crushed_and_flat_goal_fail(tmp_path):
    rows = [[(255, 255, 255)] * 10 for _ in range(5)] + [[(0, 0, 0)] * 10 for _ in range(5)]
    code, out = run(png(tmp_path / "c.png", rows), "--focus", "0,0,0.5,0.5",
                    "--min-focus-delta", "300")
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "blown out" in text and "crushed" in text and "does not lead the eye" in text


def test_bad_input_exits_2(tmp_path):
    bad = tmp_path / "x.png"
    bad.write_bytes(b"not a png")
    assert run(bad)[0] == 2
    rows = [[(1, 1, 1)] * 2] * 2
    assert run(png(tmp_path / "c.png", rows), "--focus", "2,2,1,1")[0] == 2
    code, out = run(png(tmp_path / "c.png", rows), "--focus", "10,10,40,40")
    assert code == 2 and "fractions" in out["summary"] and "not pixels" in out["summary"]
