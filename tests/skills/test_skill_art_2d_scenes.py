"""Tests for skills/art-2d pixel_scene.py and vector_scene.py: every ready scene is drawn in
layers, keeps its colours, and a bad scene is refused before anything is written."""

import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills/art-2d"
PIXEL, VECTOR, KIT = (SKILL / "scripts" / n for n in (
    "pixel_scene.py", "vector_scene.py", "sprite_kit.py"))
PIXEL_SCENES = sorted(p.stem for p in (SKILL / "assets/scenes").glob("*.json"))
VECTOR_SCENES = sorted(p.stem for p in (SKILL / "assets/vector-scenes").glob("*.json"))
SMALL = {"size": [48, 32], "sun": [40, 4],
         "ramps": {"ink": "#101018", "sky": "#203060 #4060a0 #80a0e0", "stone": "#303040 #606070"},
         "layers": [{"name": "sky", "scroll": 0, "draw": [{"kind": "sky", "stops": [10, 20]}]},
                    {"name": "play", "draw": [{"kind": "ground", "box": [0, 20, 48, 32]}]}]}


def run(script, *args, **env):
    result = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True,
                            text=True, encoding="utf-8", timeout=120, env={**os.environ, **env})
    return result.returncode, json.loads(result.stdout)


def save(tmp_path, scene):
    path = tmp_path / "scene.json"
    path.write_text(json.dumps(scene), encoding="utf-8")
    return path


def size(png: Path) -> tuple[int, int]:
    data = png.read_bytes()
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


@pytest.mark.parametrize("name", PIXEL_SCENES)
def test_every_pixel_scene_is_drawn_in_layers(tmp_path, name):
    spec, out = tmp_path / "spec.json", tmp_path / "out"
    assert run(PIXEL, "recipe", name, "--out", spec)[0] == 0
    code, report = run(PIXEL, "build", spec, "--out", out, "--preview", tmp_path / "p.png",
                       "--zoom", 2)
    assert code == 0, report
    assert report["data"]["colours"] <= 64
    info = json.loads((out / "scene.json").read_text(encoding="utf-8"))
    assert len(info["layers"]) >= 5
    scrolls = [layer["scroll"] for layer in info["layers"]]
    assert scrolls == sorted(scrolls)
    assert all(size(out / layer["image"]) == (384, 216) for layer in info["layers"])
    assert size(tmp_path / "p.png") == (768, 432)


def test_a_pixel_scene_is_the_same_every_time(tmp_path):
    spec = SKILL / "assets/scenes" / f"{PIXEL_SCENES[0]}.json"
    for name in ("a", "b"):
        assert run(PIXEL, "build", spec, "--out", tmp_path / name)[0] == 0
    for file in (tmp_path / "a").iterdir():
        assert file.read_bytes() == (tmp_path / "b" / file.name).read_bytes()


def test_light_and_mist_add_no_colour(tmp_path):
    scene = json.loads(json.dumps(SMALL))
    scene["layers"][0]["draw"].append({"kind": "mist", "rows": [0, 32]})
    scene["layers"][1]["draw"].append({"kind": "light", "at": [20, 24], "r": 12})
    assert run(PIXEL, "build", save(tmp_path, scene), "--out", tmp_path / "out")[0] == 0
    info = json.loads((tmp_path / "out/scene.json").read_text(encoding="utf-8"))
    allowed = {c for ramp in scene["ramps"].values() for c in ramp.split()}
    assert set(info["palette"]) <= allowed


def test_a_scene_over_the_colour_limit_is_not_written(tmp_path):
    code, report = run(PIXEL, "build", save(tmp_path, SMALL), "--out", tmp_path / "out",
                       "--max-colours", 3)
    assert code == 1 and "over 3" in report["summary"]
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(("change", "words"), [
    ({"kind": "rainbow"}, "kind must be one of"),
    ({"kind": "sky"}, "stops"),
    ({"kind": "sky", "stops": [4], "colour": "red"}, "colour"),
    ({"kind": "ground", "box": [0, 0, 9, 9], "ramp": "mud"}, "no ramp 'mud'"),
    ({"kind": "shape", "parts": [{"c": "sky", "rect": [0, 0, 2, 2]}]}, "RAMP:SHADE"),
    ({"kind": "sprite", "kit": "nobody", "at": [5, 5]}, "cannot read"),
])
def test_a_bad_pixel_item_is_named(tmp_path, change, words):
    scene = {**SMALL, "layers": [{"name": "one", "draw": [change]}]}
    code, report = run(PIXEL, "build", save(tmp_path, scene), "--out", tmp_path / "out")
    assert code == 2 and words in report["summary"] and "layer one, item 0" in report["summary"]
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("name", VECTOR_SCENES)
def test_every_vector_scene_is_valid_svg_in_layers(tmp_path, name):
    spec, out = tmp_path / "spec.json", tmp_path / "out"
    assert run(VECTOR, "recipe", name, "--out", spec)[0] == 0
    code, report = run(VECTOR, "build", spec, "--out", out)
    assert code == 0, report
    for layer in [*report["data"]["layers"], {"image": "scene.svg"}]:
        text = (out / layer["image"]).read_text(encoding="utf-8")
        ET.fromstring(text)
        assert "$" not in text and "nan" not in text
        used, made = set(re.findall(r"url\(#(\w+)\)", text)), re.findall(r'id="([gc]\d+)"', text)
        assert used <= set(made) and len(made) == len(set(made))


@pytest.mark.parametrize(("item", "words"), [
    ({"kind": "art", "svg": "<script>1</script>"}, "plain SVG"),
    ({"kind": "art", "svg": "<rect onload='x()'/>"}, "plain SVG"),
    ({"kind": "art", "svg": "<use href='http://example.com/a.svg'/>"}, "plain SVG"),
    ({"kind": "disc", "r": 5, "colour": "$gold"}, "no colour $gold"),
    ({"kind": "ridge", "points": "@hill", "colour": "#112233"}, "no curve"),
    ({"kind": "disc", "colour": "#112233"}, "'r'"),
])
def test_a_bad_vector_item_is_refused(tmp_path, item, words):
    scene = {"layers": [{"name": "one", "draw": [item]}]}
    code, report = run(VECTOR, "build", save(tmp_path, scene), "--out", tmp_path / "out")
    assert code == 2 and words in report["summary"]
    assert not (tmp_path / "out").exists()


def test_a_missing_browser_is_reported_and_keeps_the_svg(tmp_path):
    scene = {"size": [64, 32], "layers": [{"name": "one", "draw": [
        {"kind": "disc", "at": [9, 9], "r": 5, "colour": "#112233"}]}]}
    code, report = run(VECTOR, "build", save(tmp_path, scene), "--out", tmp_path / "out", "--png",
                       FORJIA_BROWSER=str(tmp_path / "no-browser"))
    assert code == 1 and "browser" in report["summary"]
    assert (tmp_path / "out/one.svg").is_file()


@pytest.mark.parametrize("script", [PIXEL, VECTOR])
def test_dry_run_writes_nothing_and_a_recipe_is_not_overwritten(tmp_path, script):
    folder = "scenes" if script == PIXEL else "vector-scenes"
    spec = next((SKILL / "assets" / folder).glob("*.json"))
    code, report = run(script, "build", spec, "--out", tmp_path / "out", "--dry-run")
    assert code == 0 and report["data"]["files"] and not (tmp_path / "out").exists()
    mine = tmp_path / "mine.json"
    mine.write_text("{}", encoding="utf-8")
    assert run(script, "recipe", spec.stem, "--out", mine)[0] == 2
    assert mine.read_text(encoding="utf-8") == "{}"


def test_a_hand_picked_ramp_and_ink_are_used_as_written(tmp_path):
    shades = ["#101010", "#402020", "#803030", "#c04040", "#ff9090"]
    spec = tmp_path / "ball.json"
    spec.write_text(json.dumps({
        "name": "ball", "size": [24, 24], "pivot": [12, 22], "outline": "ink",
        "palette": {"red": shades},
        "parts": [{"shape": "ellipse", "colour": "red", "at": [0, 10], "r": [8, 8]},
                  {"shape": "ellipse", "colour": "red", "at": [3, 10], "r": [4, 4], "z": 1}]}),
        encoding="utf-8")
    code, report = run(KIT, "build", spec, "--out", tmp_path / "out")
    assert code == 0 and set(report["data"]["colours"]) <= set(shades)
    assert shades[0] in report["data"]["colours"]


def test_a_long_stone_wall_does_not_repeat(tmp_path):
    scene = json.loads(json.dumps(SMALL))
    scene.update(size=[192, 64])
    scene["layers"][1]["draw"] = [{"kind": "ground", "box": [0, 0, 192, 64], "of": "rocks"}]
    assert run(PIXEL, "build", save(tmp_path, scene), "--out", tmp_path / "out")[0] == 0
    image = pytest.importorskip("PIL.Image").open(tmp_path / "out/play.png").convert("L")
    rows = [[image.getpixel((x, y)) for x in range(2, 190)] for y in range(4, 60)]
    same = [sum(row[x] == row[x + shift] for row in rows for x in range(188 - shift))
            / (56 * (188 - shift)) for shift in range(8, 97)]
    assert max(same) < 0.6  # at no distance does the wall look like a copy of itself
