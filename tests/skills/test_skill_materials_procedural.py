"""Tests for skills/materials-procedural/scripts/mm_export.py (with a fake Material Maker)."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/materials-procedural/scripts/mm_export.py"

FAKE = """import sys
from pathlib import Path
args = sys.argv[1:]
out = Path(args[args.index("-o") + 1])
skip = "{skip}"
for graph in [a for a in args if a.endswith(".ptex")]:
    for suffix in ("albedo.png", "orm.png", "normal.png"):
        if suffix != skip:
            (out / f"{{Path(graph).stem}}_{{suffix}}").write_bytes(b"x")
"""


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout)


def fake_binary(tmp_path, skip=""):
    script = tmp_path / "fake_mm.py"
    script.write_text(FAKE.format(skip=skip))
    if sys.platform == "win32":
        wrapper = tmp_path / "material_maker.cmd"
        wrapper.write_text(f'@"{sys.executable}" "{script}" %*\r\n')
        return wrapper
    wrapper = tmp_path / "material_maker"
    wrapper.write_text(f"#!/bin/sh\nexec {sys.executable} {script} \"$@\"\n")
    wrapper.chmod(0o755)
    return wrapper


def test_dry_run_builds_documented_command(tmp_path):
    graph = tmp_path / "rock.ptex"
    graph.write_text("{}")
    code, env = run(graph, "--engine", "unreal", "--out", tmp_path / "out", "--dry-run")
    assert code == 0
    command = env["data"]["command"]
    assert command[1:4] == ["--export-material", "-t", "Unreal/Unreal Engine 5"]
    assert "--size" in command and command[-1].endswith("rock.ptex")


def test_export_checks_written_maps(tmp_path):
    graph = tmp_path / "rock.ptex"
    graph.write_text("{}")
    code, env = run(graph, "--engine", "godot", "--out", tmp_path / "out",
                    "--binary", fake_binary(tmp_path))
    assert code == 0, env
    assert env["data"]["missing"] == {}


def test_missing_map_fails(tmp_path):
    graph = tmp_path / "rock.ptex"
    graph.write_text("{}")
    code, env = run(graph, "--engine", "godot", "--out", tmp_path / "out",
                    "--binary", fake_binary(tmp_path, skip="normal.png"))
    assert code == 1
    assert env["data"]["missing"] == {"rock": ["normal.png"]}


def test_bad_input_and_size(tmp_path):
    assert run(tmp_path / "none.ptex", "--engine", "godot", "--out", tmp_path)[0] == 2
    graph = tmp_path / "a.ptex"
    graph.write_text("{}")
    assert run(graph, "--engine", "godot", "--out", tmp_path, "--size", "1000")[0] == 2
