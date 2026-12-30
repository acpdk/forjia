"""Tests for skills/vegetation-foliage/scripts/leaf_sheet.py with a scan drawn here."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

Image = pytest.importorskip("PIL.Image")
ImageDraw = pytest.importorskip("PIL.ImageDraw")

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "vegetation-foliage" / "scripts"
          / "leaf_sheet.py")
RED, GREEN, BLUE = (200, 20, 20), (20, 200, 20), (20, 20, 200)
LEAVES = ((RED, (20, 20, 80, 160)), (GREEN, (120, 30, 180, 90)), (BLUE, (40, 190, 180, 240)))


def run(*args):
    done = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in done.stderr, done.stderr
    return done.returncode, json.loads(done.stdout)


@pytest.fixture
def scan(tmp_path):
    """Three leaves on white, their transparency, and a speck of dirt."""
    colour, alpha = Image.new("RGB", (256, 256), "white"), Image.new("L", (256, 256))
    for fill, box in LEAVES:
        ImageDraw.Draw(colour).ellipse(box, fill=fill)
        ImageDraw.Draw(alpha).ellipse(box, fill=255)
    alpha.putpixel((250, 5), 255)
    # Soft edges that show the white of the scan.
    small = alpha.resize((128, 128)).resize((256, 256))
    colour.save(tmp_path / "scan.png")
    small.save(tmp_path / "opacity.png")
    Image.new("L", (256, 256), 255).save(tmp_path / "full.png")
    return tmp_path


def test_each_leaf_gets_its_cell_and_no_light_rim(scan):
    out = scan / "leaves.png"
    code, report = run(scan / "scan.png", "--opacity", scan / "opacity.png", "--out", out,
                       "--cell", 64)
    assert code == 0, report
    cells = json.loads((scan / "leaves.json").read_text(encoding="utf-8"))
    assert cells["picture"] == "leaves.png" and (cells["cells"], cells["grid"]) == (3, 2)
    assert cells["widths"] == pytest.approx([0.45, 1, 1], abs=0.06)
    image = Image.open(out)
    assert image.size == (128, 128)
    for n, (fill, _) in enumerate(LEAVES):
        row, column = divmod(n, 2)
        cell = image.crop((column * 64, row * 64, column * 64 + 64, row * 64 + 64))
        assert cell.getchannel("A").getbbox()[3] >= 60   # the stem is on the lower edge
        seen = cell.convert("RGB").getextrema()
        assert all(high - 40 < q < low + 40 for (low, high), q in zip(seen, fill, strict=True))
    assert image.crop((64, 64, 128, 128)).getchannel("A").getextrema() == (0, 0)


def test_pick_turn_and_tint(scan):
    out = scan / "one.png"
    code, report = run(scan / "scan.png", "--opacity", scan / "opacity.png", "--out", out,
                       "--pick", "3", "--turn", 90, "--tint", "0.5,1,0.5")
    assert code == 0, report
    assert report["data"]["cells"] == 1 and report["data"]["found"] == 3


def test_a_dry_run_writes_nothing(scan):
    code, _ = run(scan / "scan.png", "--opacity", scan / "opacity.png", "--out", scan / "no.png",
                  "--dry-run")
    assert code == 0 and not (scan / "no.png").exists() and not (scan / "no.json").exists()


@pytest.mark.parametrize(("args", "said"), [
    ((), "no transparency"),
    (("--opacity", "full.png"), "nothing in the scan is transparent"),
    (("--opacity", "none.png"), "none.png"),
    (("--opacity", "opacity.png", "--pick", "9"), "from 1 to 3"),
    (("--opacity", "opacity.png", "--pick", "a"), "--pick"),
    (("--opacity", "opacity.png", "--tint", "1,2"), "--tint"),
    (("--opacity", "opacity.png", "--cell", "4"), "--cell"),
])
def test_wrong_input_is_said(scan, args, said):
    args = [scan / a if a.endswith(".png") else a for a in args]
    code, report = run(scan / "scan.png", "--out", scan / "out.png", *args)
    assert code == 2 and said in report["summary"], report


def test_the_scan_is_never_written_over(scan):
    before = (scan / "scan.png").read_bytes()
    code, _ = run(scan / "scan.png", "--opacity", scan / "opacity.png", "--out", scan / "scan.png")
    assert code == 2 and (scan / "scan.png").read_bytes() == before


def test_needles_are_drawn_without_a_scan(tmp_path):
    out, wide = tmp_path / "needles.png", []
    for long in (0.12, 0.4):
        code, report = run("--needles", long, "--out", out, "--cell", 64)
        assert code == 0, report
        image = Image.open(out)
        assert image.size == (128, 128) and image.getchannel("A").getextrema()[0] == 0
        wide.append(max(report["data"]["widths"]))
    assert wide[0] < 0.5 * wide[1] <= 0.5
    first = out.read_bytes()
    run("--needles", 0.4, "--out", out, "--cell", 64)
    assert out.read_bytes() == first


@pytest.mark.parametrize("args", [(), ("--needles", 2), ("scan.png", "--needles", 0.2)])
def test_a_scan_or_needles(tmp_path, args):
    code, report = run(*args, "--out", tmp_path / "out.png")
    assert code == 2 and "--needles" in report["summary"]
