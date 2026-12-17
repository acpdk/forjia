"""Tests for skills/audio-to-engine/scripts/audio_import_plan.py."""

import json
import subprocess
import sys
import wave
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2]
          / "skills/audio-to-engine/scripts/audio_import_plan.py")


def write(path: Path, seconds: float, channels: int = 1, rate: int = 48000, width: int = 2):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(width)
        out.setframerate(rate)
        out.writeframes(bytes(int(seconds * rate) * channels * width))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def test_clean_set_passes_with_classes(tmp_path):
    write(tmp_path / "sfx_player_boots_step_grass_01.wav", 0.3)
    write(tmp_path / "ui_menu_button_click_01.wav", 0.1, channels=2)
    write(tmp_path / "amb_env_forest_day_loop_01.wav", 12.0, channels=2)
    code, report = run(tmp_path, "--engine", "unity")
    assert code == 0, report
    by_name = {Path(f["file"]).name: f for f in report["files"]}
    step = by_name["sfx_player_boots_step_grass_01.wav"]
    assert step["class"] == "short" and step["spatial"] is True
    assert "Decompress On Load" in step["settings"]
    assert "Streaming" in by_name["amb_env_forest_day_loop_01.wav"]["settings"]


def test_problems_detected(tmp_path):
    write(tmp_path / "sfx_weapon_pistol_fire_01.wav", 0.5, channels=2, rate=22050, width=3)
    code, report = run(tmp_path, "--engine", "unreal")
    problems = "\n".join(report["files"][0]["problems"])
    assert code == 1
    assert "stereo file plays in 3D" in problems
    assert "22050 Hz" in problems
    assert "24-bit WAV" in problems


def test_godot_prefers_ogg_for_long_sounds(tmp_path):
    write(tmp_path / "mus_level1_loop.wav", 11.0, channels=2)
    code, report = run(tmp_path, "--engine", "godot")
    assert code == 1
    assert "prefer .ogg" in report["files"][0]["problems"][0]


def test_no_files(tmp_path):
    assert run(tmp_path, "--engine", "godot")[0] == 2
