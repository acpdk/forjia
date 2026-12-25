"""Integration tests that run real tools; each is skipped when its tool is not installed.

Point FORJIA_GODOT / FORJIA_BLENDER at an executable to run the engine and Blender tests.
"""

import math
import shutil
import struct
import wave

import pytest

from forjia.env.tools import locate

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


def _tone(path, amplitude=0.1, seconds=2.0, rate=48000):
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"".join(
            struct.pack("<h", int(amplitude * 32767 * math.sin(2 * math.pi * 440 * i / rate)))
            for i in range(int(rate * seconds))))
    return path


@needs_ffmpeg
def test_audio_report_normalize_and_gate(tmp_path, forjia):
    tone = _tone(tmp_path / "tone.wav")
    code, envelope = forjia("audio", "report", tone)
    assert code == 0
    assert envelope["data"]["files"][0]["integrated_lufs"] < -20
    out = tmp_path / "out.wav"
    code, envelope = forjia("audio", "normalize", tone, "--target", "-18", "--out", out)
    assert code == 0, envelope
    code, envelope = forjia("review", "loudness", out, "--platform", "mobile")
    assert code == 0, envelope


@pytest.mark.skipif(locate("godot") is None, reason="Godot not found (set FORJIA_GODOT)")
def test_godot_create_script_and_run(tmp_path, forjia):
    project = tmp_path / "game"
    code, envelope = forjia("engine", "project.create", "--engine", "godot", "--path", project)
    assert code == 0, envelope
    code, envelope = forjia("engine", "script.add", "--engine", "godot", "--project", project,
                         "--name", "hello", "--scene", "res://main.tscn",
                         "--code", "extends Node3D\n\nfunc _ready() -> void:\n\tprint('hi')\n")
    assert code == 0, envelope
    code, envelope = forjia("engine", "script.add", "--engine", "godot", "--project", project,
                         "--name", "broken", "--code", "extends Node\nfunc (:\n")
    assert code == 1
    code, envelope = forjia("engine", "run", "--engine", "godot", "--project", project,
                         "--seconds", "1")
    assert code == 0, envelope


@pytest.mark.skipif(locate("blender") is None, reason="Blender not found (set FORJIA_BLENDER)")
def test_blender_mesh_report_on_factory_scene(forjia):
    code, envelope = forjia("blender", "run", "mesh_report")
    assert code == 0, envelope
    assert envelope["data"]["triangles"] >= 0


@needs_ffmpeg
def test_a_sound_too_short_for_a_loudness_is_brought_to_a_peak_in_every_format(tmp_path, forjia):
    blip = _tone(tmp_path / "blip.wav", seconds=0.12)
    outs = [tmp_path / "blip.ogg", tmp_path / "blip.mp3"]
    code, envelope = forjia("audio", "normalize", blip, "--out", outs[0])
    assert code == 2 and "--to-peak" in str(envelope)
    code, envelope = forjia("audio", "normalize", blip, "--to-peak", "-3", "--no-trim",
                            "--out", outs[0], "--out", outs[1])
    assert code == 0, envelope
    code, envelope = forjia("audio", "report", *outs)
    assert code == 0, envelope
    for row in envelope["data"]["files"]:
        assert row["true_peak_dbtp"] == pytest.approx(-3, abs=1.0), row
    silent = _tone(tmp_path / "silent.wav", amplitude=0)
    assert forjia("audio", "normalize", silent, "--to-peak", "-3", "--out", outs[0])[0] == 2
