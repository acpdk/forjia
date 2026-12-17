"""Tests for skills/verify/scripts/summarize_envelopes.py."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/verify/scripts/summarize_envelopes.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def envelope(ok=True, **data):
    return {"ok": ok, "summary": "s", "data": data, "warnings": [], "next": None}


def test_all_pass_with_existing_artifact(tmp_path):
    png = tmp_path / "after.png"
    png.write_bytes(b"x")
    (tmp_path / "a.json").write_text(json.dumps(envelope(png=str(png))))
    code, out = run(tmp_path / "a.json", "--require-artifacts", "--json")
    assert code == 0
    assert json.loads(out)["ok"] is True


def test_missing_artifact_fails(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps(envelope(log=str(tmp_path / "gone.log"))))
    code, out = run(tmp_path / "a.json", "--require-artifacts", "--json")
    assert code == 1
    assert json.loads(out)["missing_artifacts"]


def test_engine_paths_are_not_checked(tmp_path):
    (tmp_path / "a.json").write_text(json.dumps(envelope(path="res://hero.glb")))
    assert run(tmp_path / "a.json", "--require-artifacts")[0] == 0


def test_failed_step_and_json_lines(tmp_path):
    lines = [json.dumps(envelope()), json.dumps(envelope(ok=False, problems=["boom"]))]
    (tmp_path / "a.json").write_text("\n".join(lines))
    code, out = run(tmp_path / "a.json")
    assert code == 1
    assert "boom" in out


def test_bad_input(tmp_path):
    (tmp_path / "a.json").write_text("{not json")
    assert run(tmp_path / "a.json")[0] == 2
    assert run(tmp_path / "missing.json")[0] == 2
