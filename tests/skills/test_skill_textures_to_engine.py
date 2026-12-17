"""Tests for skills/textures-to-engine/scripts/engine_pack.py."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/textures-to-engine/scripts/engine_pack.py"
spec = importlib.util.spec_from_file_location("engine_pack", SCRIPT)
engine_pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine_pack)


def make_set(folder: Path, with_ao: bool = True) -> None:
    w = h = 4
    engine_pack.write_png(folder / "crate_albedo.png", w, h, 3, bytes([120, 90, 60]) * 16)
    engine_pack.write_png(folder / "crate_normal.png", w, h, 3, bytes([128, 100, 255]) * 16)
    engine_pack.write_png(folder / "crate_roughness.png", w, h, 1, bytes(range(0, 160, 10)))
    if with_ao:
        engine_pack.write_png(folder / "crate_ao.png", w, h, 1, bytes([200]) * 16)


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout)


def test_png_round_trip(tmp_path):
    pixels = bytes(range(48))
    engine_pack.write_png(tmp_path / "a.png", 4, 4, 3, pixels)
    assert engine_pack.read_png(tmp_path / "a.png") == (4, 4, 3, bytearray(pixels))


def test_unreal_orm_plan_uses_white_ao_and_black_metal(tmp_path):
    make_set(tmp_path, with_ao=False)
    code, env = run(tmp_path, "--name", "crate", "--engine", "unreal", "--prepare-only")
    assert code == 0, env
    command = env["data"]["commands"][0]
    assert command[command.index("--out") + 1].endswith("crate_orm.png")
    ao = Path(command[command.index("--r") + 1])
    metal = Path(command[command.index("--b") + 1])
    assert set(engine_pack.first_channel(ao)[2]) == {255}
    assert set(engine_pack.first_channel(metal)[2]) == {0}
    assert "Flip Green Channel" in env["data"]["normal_y"]


def test_unity_smoothness_is_inverted_roughness(tmp_path):
    make_set(tmp_path)
    code, env = run(tmp_path, "--name", "crate", "--engine", "unity-hdrp", "--prepare-only",
                    "--flip-normal-green")
    assert code == 0, env
    command = env["data"]["commands"][0]
    smooth = Path(command[command.index("--a") + 1])
    assert engine_pack.first_channel(smooth)[2] == bytes(255 - v for v in range(0, 160, 10))
    assert command[command.index("--g") + 1].endswith("crate_ao.png")
    _, _, _, flipped = engine_pack.read_png(Path(env["data"]["normal_dx"]))
    assert flipped[:3] == bytearray([128, 155, 255])


def test_godot_needs_no_packing_and_missing_maps_fail(tmp_path):
    make_set(tmp_path)
    code, env = run(tmp_path, "--name", "crate", "--engine", "godot", "--dry-run")
    assert code == 0 and env["data"]["commands"] == []
    assert run(tmp_path, "--name", "barrel", "--engine", "unreal")[0] == 2


def test_stdlib_pack_matches_channel_layout(tmp_path):
    make_set(tmp_path)
    engine_pack.write_png(tmp_path / "metal.png", 4, 4, 1, bytes([255]) * 16)
    out = tmp_path / "orm.png"
    engine_pack.pack_stdlib(["--r", tmp_path / "crate_ao.png", "--g",
                             tmp_path / "crate_roughness.png", "--b", tmp_path / "metal.png",
                             "--out", out])
    width, height, channels, pixels = engine_pack.read_png(out)
    assert (width, height, channels) == (4, 4, 3)
    assert pixels[:3] == bytearray([200, 0, 255]) and pixels[3:6] == bytearray([200, 10, 255])
