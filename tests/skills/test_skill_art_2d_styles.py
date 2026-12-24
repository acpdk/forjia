"""Tests for --style in skills/art-2d: every style draws characters, terrain and effects, the
consoles keep their colour limits, and smooth terrain has no seams."""

import json
import sys
from pathlib import Path

import pytest
from test_skill_art_2d_generators import FX, KIT, SKILL, TILES, colours, pixels, run

sys.path.insert(0, str(SKILL / "scripts"))
import sprite_styles

HERO = SKILL / "assets/recipes/blob.json"
STYLES = [s for s in sprite_styles.STYLES if s != "pixel"]


@pytest.mark.parametrize("style", STYLES)
def test_every_style_draws_a_character(tmp_path, style):
    for folder in ("a", "b"):
        code, report = run(KIT, "build", HERO, "--style", style, "--out", tmp_path / folder)
        assert code == 0, report
    data = report["data"]
    smooth = style in sprite_styles.SMOOTH
    size = [n * (4 if smooth else 1) for n in json.loads(HERO.read_text("utf-8"))["size"]]
    for clip in data["clips"].values():
        assert clip["frames"]
    frame = f"{data['clips']['idle']['frames'][0]}.png"
    drawn = pixels(tmp_path / "a" / frame)
    assert [len(drawn[0]), len(drawn)] == size and colours(drawn)
    assert any({p[3] for row in drawn for p in row} - {0, 255}) == smooth  # soft edges
    for path in (tmp_path / "a").iterdir():
        assert path.read_bytes() == (tmp_path / "b" / path.name).read_bytes()


@pytest.mark.parametrize("style", STYLES)
def test_every_style_draws_terrain_and_effects(tmp_path, style):
    smooth = style in sprite_styles.SMOOTH
    code, report = run(TILES, "grass", "--view", "side", "--style", style, "--variants", 1,
                       "--scale" if smooth else "--seed", 2, "--out", tmp_path)
    assert code == 0, report
    side = 32 if smooth else 16
    sheet = json.loads((tmp_path / "grass.json").read_text("utf-8"))
    assert sheet["tile"] == side and sheet["style"] == style
    assert len({t["mask"] for t in sheet["tiles"]}) == 47
    assert len(pixels(tmp_path / "grass.png")[0]) % side == 0
    code, report = run(FX, "fire", "--style", style, "--size", 24, "--out", tmp_path / "fx")
    assert code == 0, report
    drawn = pixels(tmp_path / "fx" / f"{report['data']['clips']['fire']['frames'][0]}.png")
    assert len(drawn) == len(drawn[0]) == 24 * (4 if smooth else 1) and colours(drawn)


def test_the_consoles_keep_their_colour_limits(tmp_path):
    hero = SKILL / "assets/recipes/biped.json"
    for style, most in (("handheld", 3), ("16-bit", 15), ("8-bit", 13)):
        code, report = run(KIT, "build", hero, "--style", style, "--out", tmp_path / style)
        assert code == 0, report
        assert len(report["data"]["colours"]) <= most
    for path in (tmp_path / "8-bit").glob("biped_*.png"):
        rows = pixels(path)
        for y in range(0, len(rows), 8):
            for x in range(0, len(rows[0]), 8):
                assert len(colours([row[x:x + 8] for row in rows[y:y + 8]])) <= 3


@pytest.mark.parametrize("style", sprite_styles.SMOOTH)
def test_smooth_terrain_joins_without_seams(tmp_path, style):
    code, report = run(TILES, "stone", "--set", "fill", "--variants", 1, "--style", style,
                       "--out", tmp_path)
    assert code == 0, report
    rows = [[p[:3] for p in row] for row in pixels(tmp_path / "stone.png")]
    size = len(rows)

    def step(a, b):
        return sum(abs(row[a][i] - row[b][i]) for row in rows for i in range(3)) / size
    assert step(size - 1, 0) <= max(step(x, x + 1) for x in range(size - 1)) * 1.1


def test_every_style_family_has_a_2d_style():
    profiles = json.loads((SKILL.parent / "art-style-profiles/assets/profiles.json").read_text(
        "utf-8"))
    families = profiles.get("families", profiles)
    names = {f["id"] for f in families} if isinstance(families, list) else set(families)
    assert len(names) >= 18
    known = {sprite_styles.FAMILIES.get(name, name) for name in names}
    assert known <= set(sprite_styles.STYLES)


def test_a_wrong_style_or_scale_writes_nothing(tmp_path):
    out = tmp_path / "out"
    for script, first in ((KIT, ("build", HERO)), (TILES, ("grass",)), (FX, ("fire",))):
        for extra in (("--style", "sketchy"), ("--scale", 4), ("--style", "8-bit", "--scale", 4),
                      ("--style", "vector", "--scale", 99)):
            code, report = run(script, *first, *extra, "--out", out)
            assert code == 2 and not report["ok"] and not out.exists(), (script.name, extra)


def test_more_frames_and_a_family_name(tmp_path):
    assert run(KIT, "build", HERO, "--style", "vector", "--out", tmp_path / "a")[0] == 0
    code, report = run(KIT, "build", HERO, "--style", "vector-flat", "--smooth", 2, "--out",
                       tmp_path / "b")
    assert code == 0 and report["data"]["style"] == "vector"
    few = json.loads(next(Path(tmp_path / "a").glob("*.json")).read_text("utf-8"))["clips"]["idle"]
    many = report["data"]["clips"]["idle"]
    assert len(many["frames"]) == 2 * len(few["frames"]) and many["fps"] == 2 * few["fps"]
