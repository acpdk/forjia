"""Tests for skills/game-code-quality/scripts/check_code_size.py."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2]
          / "skills/game-code-quality/scripts/check_code_size.py")


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout.startswith("{") else None


def gd_function(name, body_lines):
    return [f"func {name}(delta):"] + ["\tvar x = 1"] * body_lines


def test_small_clean_project_passes(tmp_path):
    (tmp_path / "player.gd").write_text("\n".join(gd_function("move", 5)) + "\n")
    code, report = run(tmp_path)
    assert code == 0
    assert report["report"] == {}


def test_gdscript_hot_path_and_long_function(tmp_path):
    lines = ["extends Node", *gd_function("_process", 45), '\tvar s = $Sprite',
             "func other():", "\tpass"]
    (tmp_path / "enemy.gd").write_text("\n".join(lines) + "\n")
    code, report = run(tmp_path)
    warnings = " ".join(report["report"][str(tmp_path / "enemy.gd")]["warnings"])
    assert code == 0
    assert "node lookup" in warnings
    assert "over 40" in warnings
    assert run(tmp_path, "--strict")[0] == 1


def test_csharp_update_allocation_and_function_limit(tmp_path):
    body = ["        var list = new List<int>();"] + ["        x++;"] * 130
    source = ["class Enemy {", "    void Update()", "    {", *body, "    }", "}"]
    (tmp_path / "Enemy.cs").write_text("\n".join(source) + "\n")
    code, report = run(tmp_path)
    result = report["report"][str(tmp_path / "Enemy.cs")]
    assert code == 1
    assert "exceeds 120" in result["problems"][0]
    assert any("allocation" in w for w in result["warnings"])


def test_file_cap_and_baseline_ratchet(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    big = src / "Big.cpp"
    big.write_text("int x;\n" * 1600)
    baseline = tmp_path / "baseline.json"
    assert run(src)[0] == 1
    subprocess.run([sys.executable, str(SCRIPT), str(src), "--baseline", str(baseline),
                    "--write-baseline"], check=True, capture_output=True)
    assert run(src, "--baseline", baseline)[0] == 0
    big.write_text("int x;\n" * 1700)
    assert run(src, "--baseline", baseline)[0] == 1


def test_skips_vendor_folders_and_bad_input(tmp_path):
    vendor = tmp_path / "addons" / "gut"
    vendor.mkdir(parents=True)
    (vendor / "huge.gd").write_text("var x\n" * 2000)
    assert run(tmp_path)[0] == 0
    assert run(tmp_path / "missing")[0] == 2
