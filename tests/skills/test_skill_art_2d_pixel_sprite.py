"""Tests for skills/art-2d/scripts/pixel_sprite.py."""

import json
import subprocess
import sys
import zlib
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/art-2d/scripts/pixel_sprite.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, timeout=60)
    return result.returncode, json.loads(result.stdout)


def png_size_and_pixels(path: Path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    idat, pos = b"", 8
    while pos < len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        if data[pos + 4:pos + 8] == b"IDAT":
            idat += data[pos + 8:pos + 8 + length]
        pos += 12 + length
    return width, height, zlib.decompress(idat)


def spec(tmp_path: Path, **extra) -> Path:
    body = {"palette": {".": None, "k": "#1a1c2c", "r": "#b13e53"},
            "frames": {"idle_0": [".k.", "krk", ".k."], "idle_1": ["...", "krk", "..."]},
            **extra}
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(body), encoding="utf-8")
    return path


def test_frames_and_sheet_are_written(tmp_path):
    out = tmp_path / "out"
    code, report = run(spec(tmp_path, sheet={"name": "hero", "columns": 2}), "--out", out,
                       "--scale", 2)
    assert code == 0, report
    assert {Path(f).name for f in report["data"]["files"]} == {
        "idle_0.png", "idle_1.png", "hero.png", "hero.json"}
    width, height, raw = png_size_and_pixels(out / "idle_0.png")
    assert (width, height) == (6, 6)
    # first row: filter byte, then two transparent pixels (scale 2), then the dark colour
    assert raw[1:9] == bytes(8)
    assert raw[9:13] == bytes([0x1A, 0x1C, 0x2C, 255])
    sheet = json.loads((out / "hero.json").read_text(encoding="utf-8"))
    assert sheet["frames"]["idle_1"]["frame"] == {"x": 6, "y": 0, "w": 6, "h": 6}
    assert png_size_and_pixels(out / "hero.png")[:2] == (12, 6)


def test_bad_sprites_are_reported_and_nothing_is_written(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"palette": {".": None, "k": "#000000", "r": "#ff0000"},
                                "max_colours": 1,
                                "frames": {"a": ["kx", "k"]}}), encoding="utf-8")
    code, report = run(path, "--out", tmp_path / "out")
    assert code == 1
    text = " ".join(report["data"]["problems"])
    assert "different widths" in text and "not in the palette: x" in text
    assert "max_colours" in text
    assert not (tmp_path / "out").exists()


def test_dry_run_writes_nothing(tmp_path):
    code, report = run(spec(tmp_path), "--out", tmp_path / "out", "--dry-run")
    assert code == 0 and report["data"]["dry_run"]
    assert not (tmp_path / "out").exists()
