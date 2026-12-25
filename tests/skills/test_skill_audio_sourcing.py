"""Tests for skills/audio-sourcing: the route fits the look, size and computer; AI models wait for
the person's yes; and ai_audio.py is run against a stand-in for the models."""

import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills/audio-sourcing/scripts"
FAMILIES = json.loads((ROOT / "skills/art-style-profiles/assets/profiles.json").read_text(
    encoding="utf-8"))["families"]
NEEDS_NOTHING = {"kit", "chip-synth", "composed", "babble"}
STRONG = ("--ram-gb", "32", "--vram-gb", "12")
FAKE_UV = """#!/usr/bin/env python3
import sys, wave, math, array, pathlib, re
args = sys.argv[1:]
if "sync" in args:
    sys.exit(0)
if "--config" in args:
    text = pathlib.Path(args[args.index("--config") + 1]).read_text()
    seconds = float(re.search(r"duration = ([\\d.]+)", text)[1])
    out = pathlib.Path(re.search(r'save_dir = "(.*)"', text)[1]) / "song.wav"
else:
    seconds = float(args[args.index("--duration") + 1])
    out = pathlib.Path(args[args.index("-o") + 1])
rate = 44100
data = array.array("h", [int(9000 * math.sin(i * 0.03)) for i in range(int(seconds * rate))
                         for _ in range(2)])
with wave.open(str(out), "wb") as clip:
    clip.setnchannels(2); clip.setsampwidth(2); clip.setframerate(rate)
    clip.writeframes(data.tobytes())
"""
needs_tools = pytest.mark.skipif(
    os.name == "nt" or not shutil.which("ffmpeg") or not shutil.which("git"),
    reason="needs ffmpeg, git and a shebang script")


def run(script, *args, env=None):
    result = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8", timeout=120, env=env)
    return result.returncode, json.loads(result.stdout)


def names(report, part) -> list[str]:
    return [s["source"] for s in report["data"]["parts"][part]]


@pytest.fixture
def fake_models(tmp_path):
    """A `uv` that writes a tone where each model would, and both repositories in place."""
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "uv").write_text(FAKE_UV, encoding="utf-8")
    (tools / "uv").chmod(0o755)
    for name in ("stable-audio-3", "ACE-Step-1.5"):
        (tmp_path / "models" / name).mkdir(parents=True)
        (tmp_path / "models" / name / "pyproject.toml").write_text("", encoding="utf-8")
    return {**os.environ, "PATH": f"{tools}{os.pathsep}{os.environ['PATH']}",
            "FORJIA_MODELS": str(tmp_path / "models")}


@pytest.mark.parametrize("family", sorted(FAMILIES))
def test_every_style_family_has_a_sound_world_that_needs_nothing(family):
    code, report = run("audio_route.py", "--style-family", family, "--scope", "aa", *STRONG,
                       "--ai", "yes")
    assert code == 0, report
    for part, sources in report["data"]["parts"].items():
        assert NEEDS_NOTHING & {s["source"] for s in sources}, (family, part)


def test_the_route_picks_tools_and_never_a_character_of_the_sound():
    data = json.loads((SCRIPTS.parent / "assets/sound-worlds.json").read_text(encoding="utf-8"))
    assert all(set(world) == {"ai_from"} for world in data["worlds"].values())
    report = run("audio_route.py", "--style-family", "toon")[1]["data"]
    assert "style-bible" in report["character"] and "traits" not in report


def test_a_pixel_game_never_gets_ai_models():
    report = run("audio_route.py", "--style-family", "pixel-art", "--scope", "aaa", *STRONG)[1]
    assert report["data"]["world"] == "chip" and report["data"]["offer"] is None
    report = run("audio_route.py", "--style-family", "pixel-art", *STRONG, "--ai", "yes")[1]
    assert not [n for part in report["data"]["parts"] for n in names(report, part)
                if n.startswith("ai:")]
    assert "left out" in report["warnings"][0]
    assert names(report, "sfx")[0] == "chip-synth"


def test_ai_models_wait_for_the_persons_yes_and_a_computer_that_fits(tmp_path):
    brief = {"style_family": "realistic", "scope": "indie", "content": {"voice": False},
             "allowed": {"network": True}}
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    report = run("audio_route.py", "--brief", path, *STRONG)[1]
    assert [m["id"] for m in report["data"]["offer"]["models"]] == ["stable-audio-sfx", "ace-step"]
    assert names(report, "music") == ["composed"] and "voice" not in report["data"]["parts"]

    brief["allowed"]["ai_audio"] = True
    path.write_text(json.dumps(brief), encoding="utf-8")
    report = run("audio_route.py", "--brief", path, *STRONG)[1]
    assert report["data"]["offer"] is None and names(report, "music")[0] == "ai:ace-step"
    assert names(report, "sfx") == ["library", "cc0", "ai:stable-audio-sfx", "kit"]
    weak = run("audio_route.py", "--brief", path, "--ram-gb", "16")[1]
    assert "ai:ace-step" not in names(weak, "music")
    tiny = run("audio_route.py", "--brief", path, "--ram-gb", "4")[1]
    assert names(tiny, "music") == ["composed"] and "cannot run" in tiny["warnings"][0]

    brief["allowed"] = {"ai_audio": False, "network": False}
    path.write_text(json.dumps(brief), encoding="utf-8")
    report = run("audio_route.py", "--brief", path, *STRONG)[1]
    assert report["data"]["offer"] is None and names(report, "sfx") == ["library", "kit"]


def test_a_realistic_game_starts_from_recordings_at_every_scope():
    for scope in ("jam", "indie", "aa", "aaa"):
        report = run("audio_route.py", "--style-family", "realistic", "--scope", scope)[1]
        assert names(report, "sfx")[0] == names(report, "ambience")[0] == "library"


def test_a_realistic_game_may_not_make_its_sounds_in_code(tmp_path):
    (tmp_path / "game.yaml").write_text("game:\n  style_family: realistic\n", encoding="utf-8")
    code = tmp_path / "src/audio.js"
    code.parent.mkdir()
    code.write_text("const o = ctx.createOscillator();\nconst b = ctx.createBuffer(1, 9, 9);\n"
                    "d[i] = Math.random() * 2 - 1;\n", encoding="utf-8")
    status, report = run("check_sound_sources.py", tmp_path)
    found = report["data"]["problems"]
    assert status == 1 and len(found) == 3
    assert found[0].startswith("src/audio.js:1") and found[1].startswith("src/audio.js:3")
    assert run("check_sound_sources.py", tmp_path, "--world", "chip")[0] == 0

    code.write_text("ctx.createOscillator(); // synth: the radar beeps\n", encoding="utf-8")
    (tmp_path / "step.ogg").write_bytes(b"OggS")
    assert run("check_sound_sources.py", tmp_path)[0] == 0
    (tmp_path / "game.yaml").unlink()
    assert run("check_sound_sources.py", tmp_path)[0] == 2


def test_the_computer_is_read_from_env_detect(tmp_path):
    env = tmp_path / "env.json"
    env.write_text(json.dumps({"ok": True, "data": {"host": {
        "ram_gb": 32, "gpus": [{"name": "x", "vendor": "nvidia", "vram_gb": 8.0}]}}}),
        encoding="utf-8")
    report = run("audio_route.py", "--style-family", "realistic", "--env", env)[1]
    assert report["data"]["host"] == {"ram_gb": 32, "vram_gb": 8.0}
    assert "ace-step" in [m["id"] for m in report["data"]["offer"]["models"]]


def test_an_unknown_look_is_bad_input(tmp_path):
    assert run("audio_route.py", "--style-family", "cubism")[0] == 2
    assert run("audio_route.py", "--brief", tmp_path / "none.json")[0] == 2
    assert run("audio_route.py", "--world", "retro")[0] == 0


@needs_tools
def test_a_model_makes_loops_and_leaves_a_record_for_the_store(tmp_path, fake_models):
    out = tmp_path / "audio"
    code, report = run("ai_audio.py", "music", "--prompt", "slow synth", "--bpm", "120", "--bars",
                       "4", "--name", "mus_title", "--out", out, env=fake_models)
    assert code == 0, report
    with wave.open(str(out / "mus_title_01.wav")) as clip:
        assert clip.getframerate() == 48000 and clip.getnchannels() == 2
        assert clip.getnframes() == 8 * 48000  # 4 bars at 120 BPM exactly
    code, report = run("ai_audio.py", "sfx", "--prompt", "steel door", "--seconds", "2", "--name",
                       "door", "--variations", "2", "--out", out, env=fake_models)
    assert code == 0, report
    with wave.open(str(out / "door_02.wav")) as clip:
        assert clip.getnchannels() == 1
    note = json.loads((out / "door_02.wav.ai.json").read_text(encoding="utf-8"))
    assert note["ai_generated"] and note["prompt"] == "steel door" and note["seed"] == 2
    code, report = run("ai_audio.py", "disclosure", out)
    assert code == 0 and "3 AI-made" in report["summary"]
    assert "ACE-Step" in report["data"]["store_text"]


def test_a_missing_model_is_exit_3_and_a_dry_run_writes_nothing(tmp_path):
    env = {**os.environ, "FORJIA_MODELS": str(tmp_path / "none")}
    door = ("sfx", "--prompt", "door", "--seconds", "2", "--name", "door", "--out",
            tmp_path / "out")
    assert run("ai_audio.py", *door, env=env)[0] == 3
    code, report = run("ai_audio.py", *door, "--dry-run", env=env)
    assert code == 0 and "small-sfx" in report["data"]["commands"][0]
    code, report = run("ai_audio.py", "setup", "ace-step", "--dry-run", env=env)
    assert code == 0 and report["data"]["commands"][0].startswith("git clone")
    assert not (tmp_path / "out").exists() and not (tmp_path / "none").exists()


def test_bad_requests_are_refused(tmp_path):
    base = ("music", "--prompt", "x", "--out", tmp_path, "--dry-run")
    assert run("ai_audio.py", *base, "--name", "../x", "--bpm", "90", "--bars", "4")[0] == 2
    assert run("ai_audio.py", *base, "--name", "x", "--bpm", "5", "--bars", "4")[0] == 2
    assert run("ai_audio.py", *base, "--name", "x", "--bpm", "60", "--bars", "250")[0] == 2
    assert run("ai_audio.py", *base, "--name", "x", "--bpm", "90", "--bars", "4", "--model",
               "kokoro")[0] == 2


def test_a_voice_job_needs_a_voice_for_every_speaker(tmp_path):
    lines, voices = tmp_path / "lines.csv", tmp_path / "voices.json"
    lines.write_text("id,speaker,text,voice\na.1,keeper,Hola,tts\na.2,ghost,Boo,babble\n",
                     encoding="utf-8")
    voices.write_text("{}", encoding="utf-8")
    args = ("voice", lines, "--voices", voices, "--out", tmp_path / "vo", "--dry-run")
    code, report = run("ai_audio.py", *args)
    assert code == 2 and "keeper" in report["summary"]
    voices.write_text(json.dumps({"keeper": {"preset": "ef_dora"}}), encoding="utf-8")
    code, report = run("ai_audio.py", *args)
    assert code == 0 and [Path(f["file"]).name for f in report["data"]["files"]] == ["a.1.wav"]
