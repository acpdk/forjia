"""Tests for skills/blender-to-engine (naming_report.py standalone mode, export presets)."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "skills/blender-to-engine"
SCRIPT = ROOT / "scripts/naming_report.py"


def run(engine, names, tmp_path):
    path = tmp_path / "names.json"
    path.write_text(json.dumps(names))
    result = subprocess.run([sys.executable, str(SCRIPT), "--engine", engine, "--names", path],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout)


def test_unreal_collision_must_match_a_render_mesh(tmp_path):
    names = [{"name": "SM_Crate", "type": "MESH"}, {"name": "UCX_SM_Crate_00", "type": "MESH"},
             {"name": "UBX_SM_Barrel_01", "type": "MESH"},
             {"name": "SOCKET_SM_Crate_01", "type": "EMPTY"}]
    code, report = run("unreal", names, tmp_path)
    assert code == 1
    assert report["problems"] == ["'UBX_SM_Barrel_01': collision for 'SM_Barrel', which is not "
                                  "exported"]


def test_unity_lod_gaps_and_duplicates(tmp_path):
    code, report = run("unity", ["Rock_LOD0", "Rock_LOD2", "Tree.001"], tmp_path)
    text = "\n".join(report["problems"])
    assert code == 1
    assert "must run 0..n" in text and "duplicate suffix" in text


def test_godot_suffixes_and_near_misses(tmp_path):
    code, report = run("godot", ["Wall-col", "Floor_colonly", "Rock_collision", "Rock_LOD1"],
                       tmp_path)
    warnings = "\n".join(report["warnings"])
    assert code == 0
    assert "Rock_collision" in warnings and "Godot ignores _LODn" in warnings
    assert "Wall-col" not in warnings and "Floor_colonly" not in warnings


def test_godot_suffix_flagged_for_other_engines(tmp_path):
    code, report = run("unity", ["Wall-col"], tmp_path)
    assert code == 0
    assert "no meaning in unity" in report["warnings"][0]


def test_presets_are_complete():
    presets = json.loads((ROOT / "assets/export-presets.json").read_text())
    for name, preset in presets.items():
        if name.startswith("_"):
            continue
        assert preset["exporter"] in ("gltf", "fbx")
        assert preset["extension"] == (".glb" if preset["exporter"] == "gltf" else ".fbx")
        assert isinstance(preset["args"], dict)
