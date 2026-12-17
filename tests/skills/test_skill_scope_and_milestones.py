"""Tests for skills/scope-and-milestones/scripts/set_milestone.py."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2]
          / "skills/scope-and-milestones/scripts/set_milestone.py")
GAME = ("game:\n  name: demo\n  pitch: A demo game for tests.\n  dims: 2d\n  scope: indie\n"
        "engine:\n  name: godot\nmilestone: prototype       # concept | prototype\n")


def run(game, *args):
    result = subprocess.run([sys.executable, str(SCRIPT), "--game", str(game), *args, "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def test_next_step_keeps_comment(tmp_path):
    game = tmp_path / "game.yaml"
    game.write_text(GAME)
    code, report = run(game, "--to", "vertical-slice")
    assert code == 0 and report["written"]
    assert "milestone: vertical-slice  # concept | prototype\n" in game.read_text()


def test_skip_and_back_need_force(tmp_path):
    game = tmp_path / "game.yaml"
    game.write_text(GAME)
    assert run(game, "--to", "beta")[0] == 1
    assert run(game, "--to", "concept")[0] == 1
    assert run(game, "--to", "beta", "--force")[0] == 0
    assert "milestone: beta" in game.read_text()


def test_dry_run_does_not_write(tmp_path):
    game = tmp_path / "game.yaml"
    game.write_text(GAME)
    code, report = run(game, "--to", "vertical-slice", "--dry-run")
    assert code == 0 and not report["written"]
    assert game.read_text() == GAME


def test_bad_input(tmp_path):
    game = tmp_path / "game.yaml"
    game.write_text("game:\n  name: x\n")
    assert run(game, "--to", "alpha")[0] == 2
    assert run(tmp_path / "missing.yaml", "--to", "alpha")[0] == 2
