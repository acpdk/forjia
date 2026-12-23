import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "set-dressing"
CRAFT = Path(__file__).resolve().parents[1] / "fixtures/craft"
SCRIPT = SKILL / "scripts" / "dress_place.py"
SPEC = json.loads((CRAFT / "dressing.json").read_text(encoding="utf-8"))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), "--json", *map(str, args)],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def save(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def problems(tmp_path, spec, placed):
    code, out = run("check", save(tmp_path / "spec.json", spec),
                    save(tmp_path / "placed.json", {"placed": placed}))
    assert code == (1 if out["data"]["problems"] else 0)
    return "\n".join(out["data"]["problems"])


@pytest.fixture
def placed(tmp_path):
    code, out = run("place", CRAFT / "dressing.json", "--out", tmp_path / "first.json")
    assert code == 0, out
    return json.loads((tmp_path / "first.json").read_text(encoding="utf-8"))["placed"]


def test_the_sample_is_laid_out_and_passes_with_any_seed(tmp_path):
    source = CRAFT / "dressing.json"
    wanted = sum(i.get("count", 1) for g in SPEC["groups"] for i in g["items"]) + 1
    layouts = []
    for seed in (1, 2, 3):
        out_file = tmp_path / f"{seed}.json"
        code, out = run("place", source, "--seed", seed, "--out", out_file)
        assert code == 0, out
        assert out["data"]["things"] == wanted
        assert run("check", source, out_file)[0] == 0
        layouts.append(out_file.read_text(encoding="utf-8"))
    run("place", source, "--seed", 1, "--out", tmp_path / "again.json")
    assert (tmp_path / "again.json").read_text(encoding="utf-8") == layouts[0]
    assert layouts[0] != layouts[1]


def test_three_equal_crates_in_a_corner_are_refused(tmp_path):
    def crate(name, x, z, yaw, **extra):
        return {"id": name, "model": "crate", "tier": "medium", "pos": [x, 0, z], "yaw": yaw,
                "size": [0.5, 0.31, 0.39], **extra}

    row = [crate("a", -1.8, -1.0, 7), crate("b", -1.8, -1.6, -9), crate("c", -1.8, -2.2, -17)]
    assert "a and b are the same crate" in problems(tmp_path, SPEC, row)
    changed = [dict(p, variant=i) for i, p in enumerate(row)]
    assert "are the same crate" not in problems(tmp_path, SPEC, changed)
    lined_up = [dict(p, aligned=True) for p in row]
    assert "are the same crate" not in problems(tmp_path, SPEC, lined_up)


def test_each_layout_mistake_is_found(tmp_path, placed):
    assert problems(tmp_path, SPEC, placed) == ""

    def broken(model, **change):
        items = copy.deepcopy(placed)
        next(p for p in items if p["model"] == model).update(change)
        return problems(tmp_path, SPEC, items)

    assert "floats at 0.40 m" in broken("bowl", pos=[-1.5, 0.4, -5.3])
    assert "blocks the path lane" in broken("keg", pos=[0.2, 0, -2.0])
    assert "goes through" in broken("keg", pos=[1.68, 0, -3.95])
    assert "does not rest on" in broken("mug", pos=[1.0, 0.46, 1.0])
    assert "no small things" in problems(tmp_path, SPEC,
                                         [p for p in placed if p["tier"] != "small"])
    grid = [{"id": f"p{i}", "model": f"m{i}", "tier": "small", "size": [0.1, 0.1, 0.1], "yaw": 0,
             "pos": [-2.1 + 1.05 * (i % 5), 0, -8.5 + 1.2 * (i // 5)]} for i in range(40)]
    assert "spread evenly" in problems(tmp_path, SPEC, grid)
    at_the_entrance = [dict(placed[0], pos=[-1.8, 0, 2.5])]
    assert "path lane is bare around" in problems(tmp_path, SPEC, at_the_entrance)


def test_a_place_without_a_story_is_refused(tmp_path, placed):
    spec = copy.deepcopy(SPEC)
    spec["story"]["happened"] = "mysterious"
    spec["wear"] = spec["wear"][:1]
    del spec["groups"][0]["trace"]
    del spec["groups"][1]["why"]
    found = problems(tmp_path, spec, placed)
    for part in ("story.happened", "1 wear mark", "nothing shows what happened", "group break"):
        assert part in found


def test_no_room_is_reported_and_bad_input_exits_2(tmp_path):
    spec = copy.deepcopy(SPEC)
    spec["groups"][1]["items"][0].update(count=30)
    code, out = run("place", save(tmp_path / "s.json", spec), "--out", tmp_path / "o.json")
    assert code == 1 and "no room for break/stool" in "\n".join(out["data"]["problems"])
    spec["groups"][1]["items"][0].update(size=[0, 1, 1])
    for bad in (tmp_path / "none.json", save(tmp_path / "b.json", spec),
                save(tmp_path / "l.json", [])):
        assert run("place", bad, "--out", tmp_path / "o.json")[0] == 2


def test_the_plan_is_drawn_from_above(tmp_path, placed):
    out_file = tmp_path / "map.svg"
    code, _ = run("map", CRAFT / "dressing.json",
                  save(tmp_path / "p.json", {"placed": placed}), "--out", out_file)
    assert code == 0
    assert out_file.read_text(encoding="utf-8").count("<title>") == len(placed)


def test_a_wide_or_fast_path_sees_further(tmp_path, placed):
    spec = copy.deepcopy(SPEC)
    spec["paths"] = [{"id": "track", "points": [[0, 40], [60, 40]], "width": 10}]
    far = [dict(p, pos=[p["pos"][0], p["pos"][1], p["pos"][2] + 24]) for p in placed]
    assert "path track is bare around" in problems(tmp_path, spec, far)
    spec["paths"][0]["reach"] = 80
    assert "is bare" not in problems(tmp_path, spec, far)
    spec["paths"][0]["reach"] = 0
    assert run("check", save(tmp_path / "s.json", spec),
               save(tmp_path / "p.json", {"placed": far}))[0] == 2
