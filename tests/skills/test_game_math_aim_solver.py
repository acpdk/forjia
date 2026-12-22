"""game-math: every solved shot is flown against its target, in Python and in Godot."""

import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "game-math"
SCRIPT = SKILL / "scripts" / "aim_solver.py"
SAMPLE = json.loads((SKILL / "assets" / "aim.json").read_text(encoding="utf-8"))
MORTAR = SAMPLE["shots"][1]


def run(tmp_path, data):
    path = tmp_path / "aim.json"
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, encoding="utf-8", check=False)
    return result.returncode, json.loads(result.stdout)


def one(shot, **change):
    return {**SAMPLE, "shots": [{**MORTAR, **shot}], **change}


@pytest.mark.parametrize("rate", [20, 60, 128])
@pytest.mark.parametrize("mode", ["semi-implicit", "exact"])
def test_a_solved_shot_hits_at_every_tick_rate(tmp_path, rate, mode):
    code, out = run(tmp_path, {**SAMPLE, "tick_rate": rate, "integration": mode})
    assert code == 0, out
    for row, shot in zip(out["data"]["shots"], SAMPLE["shots"], strict=True):
        assert row["miss"] < 0.06, row
        assert math.hypot(*row["velocity"]) == pytest.approx(shot["speed"], rel=1e-3)
        assert row["miss_without_prediction"] > shot["hit_radius"]


def test_a_2d_shot_with_y_down_hits(tmp_path):
    shot = {"shooter": [0, 500], "target": [600, 480], "target_velocity": [-80, 0],
            "speed": 900, "arc": "low", "hit_radius": 12, "max_time_s": 3}
    code, out = run(tmp_path, one(shot, gravity=[0, 980]))
    row = out["data"]["shots"][0]
    assert code == 0 and row["velocity"][1] < 0  # up on a screen
    assert "ray or shape cast" not in str(out["warnings"])


def test_out_of_reach_gives_the_speed_that_works(tmp_path):
    code, out = run(tmp_path, one({"speed": 10}))
    row = out["data"]["shots"][0]
    assert code == 1 and not row["reachable"] and "at least" in out["data"]["problems"][0]
    assert run(tmp_path, one({"speed": row["lowest_speed"] + 0.01}))[0] == 0


def test_the_high_arc_takes_longer(tmp_path):
    times = [run(tmp_path, one({"arc": arc}))[1]["data"]["shots"][0]["time_s"]
             for arc in ("low", "high")]
    assert times[0] < times[1]


def test_ignoring_the_step_makes_the_shot_miss():
    sys.path.insert(0, str(SCRIPT.parent))
    import aim_solver as aim
    offset, still, gravity, dt = [25.0, 0.0], [0.0, 0.0], [0.0, -9.8], 1 / 20
    t = 3.0
    misses = [aim.closest([0.0, 0.0], aim.launch_velocity(offset, still, gravity, t, step),
                          gravity, offset, still, t, dt, exact=False) for step in (dt, 0.0)]
    assert misses[0] < 1e-6 and misses[1] > 0.3


def test_a_fast_small_target_is_warned_about(tmp_path):
    shot = {"speed": 300, "gravity_scale": 0, "hit_radius": 0.3}
    code, out = run(tmp_path, one(shot))
    assert code == 0 and "ray or shape cast" in out["warnings"][0]


@pytest.mark.parametrize("bad", [
    "{", "[]", {"shots": []}, {**SAMPLE, "gravity": [0]}, {**SAMPLE, "tick_rate": 0},
    {**SAMPLE, "integration": "magic"}, one({"speed": -1}), one({"arc": "flat"}),
    one({"target": [1, 2]}), one({"speed": True}), one({"max_time_s": 1e9}),
    {**SAMPLE, "shots": [{"speed": 3}]}])
def test_bad_input_is_exit_2(tmp_path, bad):
    code, out = run(tmp_path, bad)
    assert code == 2 and not out["ok"]


@pytest.mark.skipif(not os.environ.get("GODOT_BIN"), reason="needs GODOT_BIN")
def test_godot_code_gives_the_same_shot(tmp_path):
    shutil.copy(SKILL / "assets" / "aim.gd", tmp_path / "aim.gd")
    (tmp_path / "project.godot").write_text("config_version=5\n", encoding="utf-8")
    calls = []
    for shot in SAMPLE["shots"]:
        offset = [t - s for t, s in zip(shot["target"], shot["shooter"], strict=True)]
        pull = [g * shot.get("gravity_scale", 1) for g in SAMPLE["gravity"]]
        vectors = ", ".join(f"Vector3({v[0]}, {v[1]}, {v[2]})" for v in
                            (offset, shot.get("target_velocity", [0, 0, 0]), pull))
        high = str(shot.get("arc") == "high").lower()
        calls.append(f"    show(Aim.launch({vectors}, {shot['speed']}, {shot['max_time_s']}, "
                     f"1.0 / {SAMPLE['tick_rate']}, {high}))")
    (tmp_path / "t.gd").write_text(
        'extends SceneTree\nconst Aim := preload("res://aim.gd")\n'
        'func show(v: Vector3) -> void:\n    print("AIM ", v.x, " ", v.y, " ", v.z)\n'
        "func _initialize() -> void:\n" + "\n".join(calls) + "\n    quit()\n", encoding="utf-8")
    done = subprocess.run([os.environ["GODOT_BIN"], "--headless", "--path", str(tmp_path),
                           "--script", "res://t.gd"], capture_output=True, text=True, timeout=120,
                          check=False)
    found = [[float(x) for x in line.split()[1:]] for line in done.stdout.splitlines()
             if line.startswith("AIM")]
    expected = [r["velocity"] for r in run(tmp_path, SAMPLE)[1]["data"]["shots"]]
    assert len(found) == len(expected), done.stdout + done.stderr
    for mine, theirs in zip(found, expected, strict=True):
        assert mine == pytest.approx(theirs, abs=0.01)
