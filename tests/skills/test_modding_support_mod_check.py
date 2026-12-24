import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "modding-support" / "scripts"
          / "mod_check.py")
MODS = Path(__file__).resolve().parents[1] / "fixtures" / "craft" / "mods"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def add_mod(root, mod_id, **manifest):
    folder = root / mod_id
    folder.mkdir(parents=True)
    (folder / "mod.json").write_text(json.dumps({"id": mod_id, "name": mod_id,
                                                 "version": "1.0.0", "game_version": "^1.0",
                                                 **manifest}), encoding="utf-8")
    return folder


def test_sample_passes_in_order():
    code, report = run(MODS, "--game-version", "1.4.0")
    assert code == 0, report
    assert report["data"]["load_order"] == ["longbows-plus", "archery-rebalance"]
    assert report["warnings"] == []


def test_game_version_out_of_range():
    code, report = run(MODS, "--game-version", "2.0.0")
    assert code == 1
    assert sum("does not support" in p for p in report["data"]["problems"]) == 2


def test_missing_dependency_cycle_native_and_conflict(tmp_path):
    root = tmp_path / "mods"
    shutil.copytree(MODS, root)
    add_mod(root, "a", load_after=["b"], files=["data/items.json"])
    add_mod(root, "b", load_after=["a"])
    add_mod(root, "c", dependencies={"ghost": "^1.0"}, files=["data/items.json"])
    (add_mod(root, "d") / "hack.dll").write_bytes(b"MZ")
    (root / "e").mkdir()
    code, report = run(root, "--game-version", "1.4.0")
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    for text in ("cycle", "missing mod ghost", "native code", "no mod.json"):
        assert text in problems
    assert any("data/items.json" in w for w in report["warnings"])


def test_dependency_version_range(tmp_path):
    root = tmp_path / "mods"
    add_mod(root, "base", version="2.1.0")
    add_mod(root, "addon", dependencies={"base": ">=1.0.0, <2.0.0"})
    code, report = run(root, "--game-version", "1.4.0")
    assert code == 1
    assert "found 2.1.0" in report["data"]["problems"][0]


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "nowhere", "--game-version", "1.0.0")[0] == 2
    assert run(MODS, "--game-version", "one")[0] == 2
