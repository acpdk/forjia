"""Tests for skills/audio-sfx sfx_kit.py: every recipe becomes a clean WAV with nothing installed,
the finishes differ, loops meet their start and a broken spec is refused."""

import json
import math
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
    assert len(report["data"]["files"]) == len(shots) >= 30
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


@pytest.mark.parametrize("name", ["engine_idle", "electric_hum", "ventilation"])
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


def strike(at=0.0, **changes):
    return {"type": "strike", "material": "glass", "at": at, **changes}


def built(tmp_path, spec, *extra, variations=1):
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    code, report = run("build", path, "--out", tmp_path / "out", "--variations", str(variations),
                       "--finish", "designed", *extra)
    assert code == 0, report
    return [samples(f["file"])[1] for f in report["data"]["files"]]


def pitch(values, near):
    """The strongest frequency within 8 % of `near`, in steps of 0.25 %."""
    def power(freq):
        turn = 2 * math.pi * freq / 48000
        return math.hypot(sum(v * math.cos(turn * i) for i, v in enumerate(values)),
                          sum(v * math.sin(turn * i) for i, v in enumerate(values)))
    return max((near * (1 + step / 400) for step in range(-32, 33)), key=power)


def test_two_strikes_of_one_take_ring_the_same_note(tmp_path):
    for take in built(tmp_path, {"layers": [strike(), strike(0.8)], "length": 1.6}, variations=4):
        first, second = pitch(take[2400:7200], 1750), pitch(take[43200:48000], 1750)
        assert abs(first - second) / first < 0.004


def test_tuned_takes_keep_the_written_pitch(tmp_path):
    spec = {"layers": [{"type": "tone", "freq": [1000, 1000], "wave": "sine",
                        "env": [0.01, 0.3, 0.2]}]}
    loose = {pitch(v[2000:7000], 1000) for v in built(tmp_path, spec, variations=3)}
    assert len(loose) > 1
    written = built(tmp_path, {**spec, "tuned": True}, variations=3)
    for takes in (written, built(tmp_path, spec, "--tuned", variations=3)):
        assert all(abs(pitch(v[2000:7000], 1000) - 1000) < 5 for v in takes)


def test_a_strike_starts_at_its_time_inside_a_loop(tmp_path):
    loop = built(tmp_path, {"layers": [strike(0.5)], "length": 1.0, "loop": True})[0]
    peak = max(map(abs, loop))
    assert len(loop) == 48000 and max(map(abs, loop[20000:23800])) < peak * 0.05
    assert max(map(abs, loop[24000:25000])) > peak * 0.5
    late = tmp_path / "late.json"
    late.write_text(json.dumps({"layers": [strike(1.0)], "length": 1.0, "loop": True}),
                    encoding="utf-8")
    code, out = run("build", late, "--out", tmp_path / "x")
    assert code == 2 and "earlier than the loop" in json.dumps(out)
