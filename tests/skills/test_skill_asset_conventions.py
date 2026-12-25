"""Tests for skills/asset-conventions/scripts/check_names.py."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/asset-conventions/scripts/check_names.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def make(folder, *names):
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).write_bytes(b"")
    return folder


def test_good_unreal_names(tmp_path):
    folder = make(tmp_path / "a", "SM_Lantern_01.glb", "T_Lantern_BaseColor.png",
                  "T_Lantern_ORM.png", "SFX_Lantern_Ignite_01.wav", "lantern.blend", "notes.txt")
    code, report = run(folder, "--engine", "unreal")
    assert code == 0, report
    assert report["checked"] == 5


def test_godot_requires_lowercase(tmp_path):
    folder = make(tmp_path / "a", "sm_lantern_01.glb", "T_Lantern_BaseColor.png")
    code, report = run(folder, "--engine", "godot")
    assert code == 1
    assert list(report["problems"]) == [str(folder / "T_Lantern_BaseColor.png")]


def test_bad_names(tmp_path):
    folder = make(tmp_path / "a", "lantern final.png", "T_Lantern.png", "Rock_v2.glb", "boom.wav")
    code, report = run(folder, "--engine", "unity")
    assert code == 1
    text = json.dumps(report["problems"])
    assert "map suffix" in text
    assert "no versions" in text
    assert "needs a prefix" in text
    assert "ASCII" in text


def test_missing_path_exit_2(tmp_path):
    assert run(tmp_path / "nope", "--engine", "unity")[0] == 2


def test_the_default_engine_teaches_names_the_checker_accepts(tmp_path):
    text = "\n".join(page.read_text(encoding="utf-8")
                     for page in (ROOT / "skills/engine-threejs").rglob("*.md"))
    named = set(re.findall(r"\b(\w[\w-]*\.(?:glb|png|jpg|ogg|mp3|wav))\b", text)) - {"x.glb"}
    assert named
    for name in named:
        (tmp_path / name).touch()
    code, out = run(tmp_path, "--engine", "threejs")
    assert code == 0, out
