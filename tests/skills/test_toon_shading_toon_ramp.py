import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "toon-shading" / "scripts"
          / "toon_ramp.py")


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def rgb_png(path, values, filter_type=0):
    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    row = bytes(c for v in values for c in (v, v, v))
    if filter_type == 1:  # Sub filter, to exercise un-filtering
        row = bytes((row[i] - (row[i - 3] if i >= 3 else 0)) & 255 for i in range(len(row)))
    header = struct.pack(">IIBBBBB", len(values), 1, 8, 2, 0, 0, 0)
    raw = bytes([filter_type]) + row
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return path


def test_written_ramp_checks_clean(tmp_path):
    ramp = tmp_path / "ramp.png"
    code, report = run(ramp, "--bands", "3")
    assert code == 0, report
    assert ramp.is_file()
    code, report = run("--check", ramp)
    assert code == 0 and report["data"]["bands"] == 3
    assert report["data"]["levels"][0] > 0


def test_dry_run_writes_nothing(tmp_path):
    ramp = tmp_path / "ramp.png"
    code, _ = run(ramp, "--dry-run")
    assert code == 0 and not ramp.exists()


def test_soft_gradient_fails(tmp_path):
    gradient = rgb_png(tmp_path / "g.png", list(range(60, 256)), filter_type=1)
    code, report = run("--check", gradient)
    assert code == 1
    assert any("blends" in p or "bands" in p for p in report["data"]["problems"])


def test_black_shadow_and_reversed_ramp_fail(tmp_path):
    black = rgb_png(tmp_path / "b.png", [0] * 100 + [255] * 100)
    code, report = run("--check", black)
    assert code == 1 and any("black" in p for p in report["data"]["problems"])
    reverse = rgb_png(tmp_path / "r.png", [230] * 100 + [90] * 100)
    code, report = run("--check", reverse)
    assert code == 1 and any("darker" in p for p in report["data"]["problems"])


def test_bad_input_exit_2(tmp_path):
    (tmp_path / "x.png").write_text("not a png")
    assert run("--check", tmp_path / "x.png")[0] == 2
    assert run(tmp_path / "y.png", "--bands", "1")[0] == 2
