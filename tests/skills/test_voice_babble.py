"""Tests for skills/voice-and-dialogue-audio voice_babble.py: invented voices for any language."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/voice-and-dialogue-audio/scripts"


def run(script, *args):
    result = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8", timeout=60)
    return result.returncode, json.loads(result.stdout)


def lines(tmp_path) -> Path:
    path = tmp_path / "lines.csv"
    path.write_text("id,speaker,text,voice\n"
                    'k.1,keeper,"¿Quién anda ahí?",babble\n'
                    "k.2,ghost,¿Quién anda ahí?,babble\n"
                    "k.3,ghost,こんにちは、元気ですか？,babble\n"
                    "k.4,player,Nobody.,none\n", encoding="utf-8")
    return path


def test_each_line_gets_a_wav_the_checker_accepts(tmp_path):
    source, out = lines(tmp_path), tmp_path / "vo"
    code, report = run("voice_babble.py", "lines", source, "--out", out)
    assert code == 0, report
    assert sorted(p.name for p in out.iterdir()) == ["k.1.wav", "k.2.wav", "k.3.wav"]
    code, report = run("check_vo_lines.py", source, "--audio-dir", out, "--json")
    assert code == 0, report
    assert report["data"]["voiced"] == 3 and report["data"]["ai_disclosure"] == []


def test_a_voice_repeats_and_two_characters_differ(tmp_path):
    source = lines(tmp_path)
    run("voice_babble.py", "lines", source, "--out", tmp_path / "a")
    run("voice_babble.py", "lines", source, "--out", tmp_path / "b")
    keeper = (tmp_path / "a/k.1.wav").read_bytes()
    assert keeper == (tmp_path / "b/k.1.wav").read_bytes()
    assert keeper != (tmp_path / "a/k.2.wav").read_bytes()


def test_blips_and_bad_input(tmp_path):
    voices = tmp_path / "voices.json"
    assert run("voice_babble.py", "example", "--out", voices)[0] == 0
    code, report = run("voice_babble.py", "blips", "--voices", voices, "--out", tmp_path / "b")
    assert code == 0 and len(report["data"]["files"]) == 16
    voices.write_text(json.dumps({"keeper": {"pitch": 9000}}), encoding="utf-8")
    code, report = run("voice_babble.py", "lines", lines(tmp_path), "--voices", voices, "--out",
                       tmp_path / "c")
    assert code == 2 and "pitch" in report["summary"]
    code, _ = run("voice_babble.py", "lines", lines(tmp_path), "--out", tmp_path / "c", "--dry-run")
    assert code == 0 and not (tmp_path / "c").exists()
