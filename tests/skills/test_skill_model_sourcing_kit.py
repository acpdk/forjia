"""Tests for skills/model-sourcing model_kit.py and model_preview.py: every recipe and the
documented example become a game-ready .glb with nothing installed, and a broken spec is refused."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from forjia.assets import gltf
from forjia.review.asset_gates import gltf_problems, mesh_limits

SKILL = Path(__file__).resolve().parents[2] / "skills/model-sourcing"
KIT, PREVIEW = SKILL / "scripts/model_kit.py", SKILL / "scripts/model_preview.py"
CHECK = SKILL / "scripts/check_model_map.py"
RECIPES = sorted(p.stem for p in (SKILL / "assets/recipes").glob("*.json"))
ALIVE = {"bird", "dragon", "fish", "ghost", "knight", "person", "robot", "slime", "snake",
         "spider", "wolf"}
REAL = {"oak", "person", "rocks", "wolf"}  # their finish needs the budgets the skill asks for
BLOCK = {"shape": "box", "size": [1, 1, 1], "at": [0, 0.5, 0]}


def run(script, *args):
    result = subprocess.run([sys.executable, str(script), *map(str, args), "--json"],
                            capture_output=True, text=True, encoding="utf-8", timeout=120)
    return result.returncode, json.loads(result.stdout)


def build(tmp_path, body, *extra):
    spec, out = tmp_path / "spec.json", tmp_path / "spec.glb"
    spec.write_text(json.dumps(body), encoding="utf-8")
    code, data = run(KIT, "build", spec, "--out", out, *extra)
    return code, data, out


def test_the_list_names_every_recipe():
    code, data = run(KIT, "list")
    assert code == 0
    assert all(name in json.dumps(data) for name in RECIPES)
    assert set(RECIPES) > ALIVE


@pytest.mark.parametrize("name", RECIPES)
def test_every_recipe_is_a_game_ready_gltf(tmp_path, name):
    spec, out = tmp_path / f"{name}.json", tmp_path / f"{name}.glb"
    assert run(KIT, "recipe", name, "--out", spec)[0] == 0
    code, data = run(KIT, "build", spec, "--out", out)
    assert code == 0, data
    report = gltf.analyse(out)
    assert report["warnings"] == []
    budgets = {"triangles_asset": 80000, "materials_per_mesh": 6} if name in REAL else {}
    assert gltf_problems(report, mesh_limits({"budgets": budgets})) == []
    alive = name in ALIVE
    if alive:
        assert report["skins"] == 1 and report["animations"] >= 4
        assert {"idle", "attack", "hit", "death"} <= set(data["data"]["animations"])
    entry = {"id": name, "role": "player" if alive else "object", "model": out.name,
             "source": "generated", "tool": f"model_kit.py {name}",
             "tried": ["cc0: none fits", "blender: missing"]}
    model_map = tmp_path / "model-map.json"
    model_map.write_text(json.dumps({"models": [entry]}), encoding="utf-8")
    code, data = run(CHECK, "files", model_map, "--root", tmp_path)
    assert code == 0, data


def test_the_documented_example_builds_the_same_file_twice(tmp_path):
    text = (SKILL / "references/model-kit-spec.md").read_text(encoding="utf-8")
    body = json.loads(re.search(r"```json\n(.*?)```", text, re.S)[1])
    code, data, out = build(tmp_path, body)
    assert code == 0, data
    first = out.read_bytes()
    assert build(tmp_path, body)[2].read_bytes() == first


def test_the_bible_recolours_and_the_height_scales(tmp_path):
    body = {"name": "Block", "height": 1, "parts": [{**BLOCK, "colour": "main"}]}
    plain = build(tmp_path, body)[2].read_bytes()
    code, _, out = build(tmp_path, body, "--palette", "#2f4858,#f6ae2d", "--height", 2)
    assert code == 0 and out.read_bytes() != plain
    assert gltf.analyse(out)["size_m"][1] == pytest.approx(2, rel=0.01)


def test_a_floating_part_is_refused_unless_it_is_meant(tmp_path):
    halo = {"shape": "torus", "radius": 0.3, "thickness": 0.05, "at": [0, 3, 0]}
    code, data, out = build(tmp_path, {"name": "Saint", "height": 2, "parts": [BLOCK, halo]})
    assert code != 0 and "float" in json.dumps(data) and not out.exists()
    code, data, _ = build(tmp_path, {"name": "Saint", "height": 2,
                                     "parts": [BLOCK, {**halo, "floats": True}]})
    assert code == 0, data


@pytest.mark.parametrize("parts", [
    [], [{"shape": "teapot"}], [{**BLOCK, "size": [1, -1, 1]}], [{**BLOCK, "colour": "nothing"}],
    [{**BLOCK, "joint": "tail"}], [{"shape": "use", "model": "no-such-recipe"}],
])
def test_a_broken_spec_is_bad_input_not_a_crash(tmp_path, parts):
    code, data, out = build(tmp_path, {"name": "Bad", "height": 1, "parts": parts})
    assert code == 2 and not data["ok"] and not out.exists()


def test_the_triangle_limit_and_dry_run_write_nothing(tmp_path):
    body = {"name": "Block", "height": 1, "parts": [BLOCK]}
    code, _, out = build(tmp_path, body, "--max-triangles", 4)
    assert code != 0 and not out.exists()
    code, _, out = build(tmp_path, body, "--dry-run")
    assert code == 0 and not out.exists()


def test_the_preview_draws_views_and_clips(tmp_path):
    spec, model = tmp_path / "slime.json", tmp_path / "slime.glb"
    run(KIT, "recipe", "slime", "--out", spec)
    run(KIT, "build", spec, "--out", model)
    code, data = run(PREVIEW, model, "--out", tmp_path / "views.png", "--size", 48)
    assert code == 0, data
    png = (tmp_path / "views.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    code, data = run(PREVIEW, model, "--out", tmp_path / "clips.png", "--clips", "idle,attack",
                     "--poses", 3, "--size", 48)
    assert code == 0, data
    clips = (tmp_path / "clips.png").read_bytes()
    assert int.from_bytes(clips[16:20], "big") >= 3 * 48
    assert int.from_bytes(clips[20:24], "big") >= 2 * 48
    assert run(PREVIEW, model, "--out", tmp_path / "x.png", "--clips", "dance")[0] == 2
    assert run(PREVIEW, spec, "--out", tmp_path / "x.png")[0] == 2
