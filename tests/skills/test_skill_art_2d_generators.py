"""Tests for skills/art-2d sprite_kit.py, pixel_tiles.py and pixel_fx.py: every recipe, terrain
and effect is drawn with nothing installed, inside its canvas and its colours."""

import itertools
import json
import re
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills/art-2d"
KIT, TILES, FX, SPRITE = (SKILL / "scripts" / name for name in (
    "sprite_kit.py", "pixel_tiles.py", "pixel_fx.py", "pixel_sprite.py"))
RECIPES = sorted(p.stem for p in (SKILL / "assets/recipes").glob("*.json"))
EFFECTS = ("explosion", "hit", "slash", "smoke", "dust", "splash", "sparkle", "heal", "fire",
           "magic")
TERRAINS = ("grass", "dirt", "sand", "snow", "stone", "brick", "wood", "water", "lava")


def run(script, *args):
    result = subprocess.run([sys.executable, str(script), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8", timeout=120)
    return result.returncode, json.loads(result.stdout)


def pixels(path: Path) -> list[list[tuple]]:
    """Rows of RGBA of an 8-bit PNG that uses filter 0, as these scripts write."""
    data = path.read_bytes()
    width, height, depth, kind = (int.from_bytes(data[16:20], "big"),
                                  int.from_bytes(data[20:24], "big"), data[24], data[25])
    assert depth == 8 and kind == 6
    idat, pos = b"", 8
    while pos < len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        if data[pos + 4:pos + 8] == b"IDAT":
            idat += data[pos + 8:pos + 8 + length]
        pos += 12 + length
    raw, stride, rows = zlib.decompress(idat), width * 4 + 1, []
    for y in range(height):
        assert raw[y * stride] == 0
        line = raw[y * stride + 1:(y + 1) * stride]
        rows.append([tuple(line[i:i + 4]) for i in range(0, len(line), 4)])
    return rows


def colours(rows):
    return {"#" + bytes(p[:3]).hex() for row in rows for p in row if p[3]}


@pytest.mark.parametrize("name", RECIPES)
def test_every_recipe_draws_clean_frames(tmp_path, name):
    spec = tmp_path / "spec.json"
    assert run(KIT, "recipe", name, "--out", spec)[0] == 0
    code, report = run(KIT, "build", spec, "--out", tmp_path / "out", "--name", name)
    assert code == 0 and report["warnings"] == [], report
    data = report["data"]
    assert len(data["colours"]) <= 32
    frames = [f for clip in data["clips"].values() for f in clip["frames"]] or [name]
    if data["clips"]:  # a still icon is one PNG, with no sheet
        sheet = json.loads((tmp_path / "out" / f"{name}.json").read_text(encoding="utf-8"))
        assert sheet["clips"] == data["clips"] and set(frames) <= set(sheet["frames"])
    drawn = pixels(tmp_path / "out" / f"{frames[0]}.png")
    assert [len(drawn[0]), len(drawn)] == data["size"]
    assert colours(drawn) and colours(drawn) <= set(data["colours"])


def test_the_documented_example_builds_the_same_files_twice(tmp_path):
    text = (SKILL / "references/sprite-kit-spec.md").read_text(encoding="utf-8")
    spec = tmp_path / "spec.json"
    spec.write_text(re.search(r"```json\n(.*?)```", text, re.S)[1], encoding="utf-8")
    for folder in ("a", "b"):
        assert run(KIT, "build", spec, "--out", tmp_path / folder)[0] == 0
    for path in (tmp_path / "a").iterdir():
        assert path.read_bytes() == (tmp_path / "b" / path.name).read_bytes()


def test_a_palette_is_the_only_source_of_colour(tmp_path):
    palette = "#1a1c2c,#5d275d,#b13e53,#ef7d57,#ffcd75,#38b764,#257179,#3b5dc9,#f4f4f4,#94b0c2"
    spec = tmp_path / "spec.json"
    run(KIT, "recipe", "blob", "--out", spec)
    code, report = run(KIT, "build", spec, "--out", tmp_path / "s", "--palette", palette)
    assert code == 0 and set(report["data"]["colours"]) <= set(palette.split(","))
    code, _ = run(TILES, "grass", "--out", tmp_path / "t", "--palette", palette)
    assert code == 0 and colours(pixels(tmp_path / "t/grass.png")) <= set(palette.split(","))
    code, _ = run(FX, "hit", "--out", tmp_path / "f", "--palette", palette)
    assert code == 0 and colours(pixels(tmp_path / "f/hit.png")) <= set(palette.split(","))


def test_frames_can_be_retouched_as_text_grids(tmp_path):
    spec, grid = tmp_path / "spec.json", tmp_path / "grid.json"
    run(KIT, "recipe", "spin", "--out", spec)
    code, report = run(KIT, "build", spec, "--out", tmp_path / "a", "--grid", grid)
    assert code == 0, report
    code, report = run(SPRITE, grid, "--out", tmp_path / "b")
    assert code == 0, report
    names = json.loads(grid.read_text(encoding="utf-8"))["frames"]
    assert names
    for name in names:
        assert pixels(tmp_path / f"a/{name}.png") == pixels(tmp_path / f"b/{name}.png")


@pytest.mark.parametrize("change", [
    {"parts": []}, {"size": [0, 4]}, {"rig": "centipede"}, {"palette": {"iron": "grey"}},
    {"parts": [{"shape": "ellipse", "bone": "nowhere", "colour": "iron", "at": [0, 0],
                "r": [2, 2]}]},
])
def test_a_broken_sprite_spec_is_bad_input_not_a_crash(tmp_path, change):
    body = {"name": "x", "size": [16, 16], "pivot": [8, 14], "palette": {"iron": "#59606b"},
            "bones": {"root": [0, 0]},
            "parts": [{"shape": "ellipse", "bone": "root", "colour": "iron", "at": [0, 5],
                       "r": [4, 4]}], **change}
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(body), encoding="utf-8")
    code, report = run(KIT, "build", spec, "--out", tmp_path / "out")
    assert code == 2 and not report["ok"] and not (tmp_path / "out").exists()


@pytest.mark.parametrize("kind", TERRAINS)
def test_a_blob_set_covers_every_neighbour_case(tmp_path, kind):
    code, report = run(TILES, kind, "--out", tmp_path, "--variants", 1)
    assert code == 0, report
    sheet = json.loads((tmp_path / f"{kind}.json").read_text(encoding="utf-8"))
    tiles = sheet["tiles"]
    tiles = list(tiles.values()) if isinstance(tiles, dict) else tiles
    masks = {t["mask"] for t in tiles}
    wanted = set()
    for mask in range(256):  # a corner counts only between two present sides
        for corner, sides in ((2, 5), (8, 20), (32, 80), (128, 65)):
            if mask & sides != sides:
                mask &= ~corner
        wanted.add(mask)
    assert len(wanted) == 47 and masks == wanted


def test_corner_sets_have_sixteen_masks_and_variants_are_counted(tmp_path):
    assert run(TILES, "stone", "--set", "corners", "--out", tmp_path, "--variants", 1)[0] == 0
    tiles = json.loads((tmp_path / "stone.json").read_text(encoding="utf-8"))["tiles"]
    tiles = list(tiles.values()) if isinstance(tiles, dict) else tiles
    assert {t["mask"] for t in tiles} == set(range(16)) or {t["mask"] for t in tiles} == set(
        range(1, 16))
    code, report = run(TILES, "brick", "--set", "fill", "--variants", 3, "--out", tmp_path)
    assert code == 0 and report["data"]["tiles"] == 3


@pytest.mark.parametrize("kind", EFFECTS)
def test_every_effect_moves_and_stays_inside_its_canvas(tmp_path, kind):
    code, report = run(FX, kind, "--out", tmp_path, "--size", 32)
    assert code == 0, report
    sheet = json.loads((tmp_path / f"{kind}.json").read_text(encoding="utf-8"))
    (clip,) = sheet["clips"].values()
    assert clip["loop"] == (kind in ("fire", "magic"))
    drawn = [pixels(tmp_path / f"{name}.png") for name in clip["frames"]]
    assert all(len(f) == 32 and len(f[0]) == 32 and colours(f) for f in drawn)
    assert all(a != b for a, b in itertools.pairwise(drawn))


def test_dry_run_and_bad_input_write_nothing(tmp_path):
    out, spec = tmp_path / "out", tmp_path / "spec.json"
    run(KIT, "recipe", "still", "--out", spec)
    for script, args in ((KIT, ("build", spec)), (TILES, ("grass",)), (FX, ("fire",))):
        assert run(script, *args, "--out", out, "--dry-run")[0] == 0 and not out.exists()
        assert run(script, *args, "--out", out, "--palette", "red")[0] == 2 and not out.exists()
