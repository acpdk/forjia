"""Tests for the recordings of skills/audio-sfx: the library is complete and free, the realistic
finish plays it, nothing pretends to be real without ffmpeg, and a room echoes as its size says."""

import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills/audio-sfx"
LIBRARY = SKILL / "assets/recordings"
INDEX = json.loads((LIBRARY / "index.json").read_text(encoding="utf-8"))
RECORDED = json.loads((SKILL / "assets/recorded-recipes.json").read_text(encoding="utf-8"))
SCENE = ROOT / "skills/audio-to-engine/assets/threejs/sound-scene.js"
needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
NOTHING = {**os.environ, "PATH": ""}
# Enough of Web Audio to follow what the player asks for.
SCENE_TEST = """
const played = [];
const param = () => ({ setTargetAtTime() {}, cancelScheduledValues() {} });
class Node { constructor(ctx, o = {}) { Object.assign(this, o); this.gain = param(); }
  connect(next) { return next; } start() { played.push(this.buffer); } stop() {} }
globalThis.AudioContext = class { currentTime = 0; destination = new Node();
  decodeAudioData(data) { return data; } resume() {} suspend() {} };
for (const name of ['GainNode', 'DynamicsCompressorNode', 'ConvolverNode', 'PannerNode',
  'AudioBufferSourceNode']) globalThis[name] = Node;
globalThis.document = { addEventListener() {}, hidden: false };
globalThis.fetch = async (file) => ({ ok: file !== 'gone.ogg', status: 404,
  arrayBuffer: async () => ({ file, duration: 1 }) });
console.warn = () => {};
const { SoundScene } = await import(process.argv[1]);
const scene = new SoundScene({ sounds: { step: { files: ['a.ogg', 'b.ogg', 'c.ogg'] },
  lost: { files: ['gone.ogg'] } } });
const early = scene.play('step');
await scene.start();
for (let i = 0; i < 40; i += 1) scene.play('step', { at: { x: 0, y: 0, z: i } });
console.log(JSON.stringify({ early, lost: scene.play('lost'), missing: scene.missing,
  repeats: played.filter((b, i) => b === played[i - 1]).length,
  takes: new Set(played).size }));
"""


def run(script, *args, env=None):
    result = subprocess.run([sys.executable, str(SKILL / "scripts" / script), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8", timeout=120, env=env)
    return result.returncode, json.loads(result.stdout)


def test_every_recording_is_there_free_and_signed():
    assert INDEX["licence"] == "CC0-1.0"
    listed = [f["file"] for take in INDEX["takes"].values() for f in take["files"]]
    assert sorted(listed) == sorted(p.name for p in LIBRARY.glob("*.ogg"))
    for name, take in INDEX["takes"].items():
        assert take["author"] and take["from"] and take["about"] and take["group"], name
    assert sum(p.stat().st_size for p in LIBRARY.iterdir()) < 7_000_000  # it ships in the wheel


@needs_ffmpeg
def test_every_recorded_recipe_is_valid_and_uses_a_recording(tmp_path):
    code, report = run("sfx_kit.py", "build", *RECORDED, "--out", tmp_path, "--finish",
                       "realistic", "--dry-run")
    assert code == 0, report
    assert all(entry["recorded"] for entry in report["data"]["files"])


@needs_ffmpeg
def test_the_realistic_finish_plays_recordings_and_the_others_do_not(tmp_path):
    build = ("sfx_kit.py", "build", "footstep_concrete", "--variations", "2", "--dry", "--out")
    code, report = run(*build, tmp_path / "real", "--finish", "realistic")
    files = report["data"]["files"]
    assert code == 0 and not report["warnings"] and all(f["recorded"] for f in files)
    assert Path(files[0]["file"]).read_bytes() != Path(files[1]["file"]).read_bytes()
    again = run(*build, tmp_path / "again", "--finish", "realistic")[1]["data"]["files"]
    assert Path(again[1]["file"]).read_bytes() == Path(files[1]["file"]).read_bytes()
    for more in (["--finish", "designed"], ["--finish", "realistic", "--synthetic"]):
        report = run(*build, tmp_path / "made", *more)[1]
        assert not any(f["recorded"] for f in report["data"]["files"])


@needs_ffmpeg
def test_a_spec_takes_the_persons_own_file(tmp_path):
    own = tmp_path / "door.ogg"
    shutil.copy(LIBRARY / "latch_01.ogg", own)
    spec = tmp_path / "vault.json"
    spec.write_text(json.dumps({"layers": [{"type": "recording", "take": str(own),
                                            "pitch": -5}]}), encoding="utf-8")
    code, report = run("sfx_kit.py", "build", spec, "--out", tmp_path, "--variations", "1")
    assert code == 0 and report["data"]["files"][0]["recorded"], report


def test_a_take_that_does_not_exist_is_bad_input(tmp_path):
    spec = tmp_path / "x.json"
    spec.write_text('{"layers": [{"type": "recording", "take": "kazoo"}]}', encoding="utf-8")
    code, report = run("sfx_kit.py", "build", spec, "--out", tmp_path)
    assert code == 2 and "kazoo" in report["summary"]


def test_without_ffmpeg_the_kit_says_that_nothing_is_real(tmp_path):
    code, report = run("sfx_kit.py", "build", "footstep_concrete", "--variations", "1",
                       "--finish", "realistic", "--dry", "--out", tmp_path, env=NOTHING)
    assert code == 0 and not report["data"]["files"][0]["recorded"]
    assert "ffmpeg" in report["warnings"][0]
    code, report = run("sfx_kit.py", "build", "breath_scared", "--finish", "realistic", "--out",
                       tmp_path, env=NOTHING)
    assert code == 3 and "ffmpeg" in report["summary"]


def test_a_bigger_and_harder_place_echoes_longer(tmp_path):
    room = ("sfx_room.py", "make", "--box")
    small = run(*room, 3, 2.5, 3, "--surface", "furnished", "--out", tmp_path / "s.wav")[1]
    code, report = run(*room, 12, 8, 20, "--surface", "concrete", "--out", tmp_path / "b.wav")
    longer = [(big, little) for big, little in zip(report["data"]["rt60"].values(),
                                                   small["data"]["rt60"].values())]
    assert code == 0 and longer and all(big > 2 * little > 0 for big, little in longer)
    with wave.open(str(tmp_path / "b.wav")) as echo:
        assert echo.getnchannels() == 2 and echo.getframerate() == 48000
    run(*room, 3, 2.5, 3, "--out", tmp_path / "dry.wav", "--dry-run")
    assert not (tmp_path / "dry.wav").exists()


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_the_web_player_never_repeats_a_take_and_survives_a_missing_file():
    done = subprocess.run(["node", "--input-type=module", "-e", SCENE_TEST, SCENE.as_uri()],
                          capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == {"early": None, "lost": None, "missing": ["gone.ogg"],
                                       "repeats": 0, "takes": 3}
