"""Tests for skills/audio-sfx sfx_kit.py: every recipe becomes a clean WAV with nothing installed,
the finishes differ, loops meet their start and a broken spec is refused."""

import json
import struct
import subprocess
import sys
import wave
from itertools import pairwise
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills/audio-sfx"
KIT = SKILL / "scripts/sfx_kit.py"
RECIPES = json.loads((SKILL / "assets/recipes.json").read_text(encoding="utf-8"))
LOOPS = [name for name, spec in RECIPES.items() if spec.get("loop")]


def run(*args):
    result = subprocess.run([sys.executable, str(KIT), *map(str, args)], capture_output=True,
                            text=True, encoding="utf-8", timeout=120)
    return result.returncode, json.loads(result.stdout)


def samples(path) -> tuple[int, list[int]]:
    with wave.open(str(path)) as clip:
        assert clip.getframerate() == 48000
        raw = clip.readframes(clip.getnframes())
        return clip.getnchannels(), list(struct.unpack(f"<{len(raw) // 2}h", raw))


def test_every_recipe_builds_a_clean_sound(tmp_path):
    shots = [name for name in RECIPES if name not in LOOPS]
    code, report = run("build", *shots, "--out", tmp_path, "--variations", "1", "--finish", "retro")
    assert code == 0, report
    assert len(report["data"]["files"]) == len(shots) >= 40
    for entry in report["data"]["files"]:
        channels, values = samples(entry["file"])
        peak = max(map(abs, values))
        assert channels == 1 and 0.85 * 32767 < peak <= 0.9 * 32767, entry  # -1 dBFS
        assert 0.01 < entry["seconds"] < 6, entry
        assert max(map(abs, values[:480])) > peak * 0.001, entry  # starts at once


def test_the_same_seed_repeats_and_variations_differ(tmp_path):
    first = run("build", "footstep_gravel", "--out", tmp_path / "a", "--variations", "3")[1]
    again = run("build", "footstep_gravel", "--out", tmp_path / "b", "--variations", "3")[1]
    one = [Path(f["file"]).read_bytes() for f in first["data"]["files"]]
    assert one == [Path(f["file"]).read_bytes() for f in again["data"]["files"]]
    assert len(set(one)) == 3


def test_the_finishes_differ_and_chip_has_few_levels(tmp_path):
    levels = {}
    for finish in ("chip", "retro", "designed", "realistic"):
        report = run("build", "sword_clash", "--out", tmp_path / finish, "--variations", "1",
                     "--finish", finish)[1]
        levels[finish] = len(set(samples(report["data"]["files"][0]["file"])[1]))
    assert levels["chip"] < 400  # 31 steps, plus the short fade at the end
    assert levels["chip"] < levels["retro"] < levels["realistic"]


@pytest.mark.parametrize("name", ["engine_idle", "electric_hum", "ventilation", "spaceship"])
def test_loops_meet_their_start(tmp_path, name):
    code, report = run("build", name, "--out", tmp_path, "--finish", "realistic")
    entry = report["data"]["files"][0]
    assert code == 0 and entry["loop"] and entry["seconds"] == RECIPES[name]["length"]
    channels, values = samples(entry["file"])
    assert channels == entry["channels"] == (2 if RECIPES[name].get("stereo") else 1)
    for side in range(channels):
        signal = values[side::channels]
        largest = max(abs(b - a) for a, b in pairwise(signal))
        assert abs(signal[0] - signal[-1]) <= largest * 1.5


def test_size_makes_a_sound_longer(tmp_path):
    small = run("build", "shield_block", "--out", tmp_path / "s", "--size", "0.5", "--variations",
                "1", "--space", "room")[1]["data"]["files"][0]
    big = run("build", "shield_block", "--out", tmp_path / "b", "--size", "3", "--variations",
              "1", "--space", "room")[1]["data"]["files"][0]
    assert big["seconds"] > small["seconds"]


@pytest.mark.parametrize(("spec", "word"), [
    ({"layers": []}, "layers"),
    ({"layers": [{"type": "kazoo"}]}, "type"),
    ({"layers": [{"type": "strike", "material": "cheese"}]}, "material"),
    ({"layers": [{"type": "noise", "band": [100, 900]}]}, "env"),
    ({"layers": [{"type": "noise", "band": "low", "env": [0, 0, 1]}]}, "band"),
    ({"layers": [{"type": "strike", "material": "wood", "pitch": 3}]}, "pitch"),
    ({"loop": True, "layers": [{"type": "strike", "material": "wood"}]}, "length"),
    ({"length": 9000, "layers": [{"type": "strike", "material": "wood"}]}, "length"),
])
def test_a_broken_spec_is_bad_input(tmp_path, spec, word):
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    code, report = run("build", path, "--out", tmp_path / "out")
    assert code == 2 and word in report["summary"]
    assert not (tmp_path / "out").exists()


def test_a_recipe_can_be_copied_changed_and_a_dry_run_writes_nothing(tmp_path):
    spec = tmp_path / "door.json"
    assert run("recipe", "door_wood", "--out", spec)[0] == 0
    assert json.loads(spec.read_text(encoding="utf-8")) == RECIPES["door_wood"]
    code, report = run("build", spec, "--out", tmp_path / "out", "--dry-run")
    assert code == 0 and len(report["data"]["files"]) == 4
    assert not (tmp_path / "out").exists()
    assert run("build", "no_such_sound", "--out", tmp_path)[0] == 2
