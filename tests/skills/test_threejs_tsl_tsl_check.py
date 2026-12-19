import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "threejs-tsl" / "scripts"
          / "tsl_check.py")
ASSETS = SCRIPT.parents[1] / "assets"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_sample_passes():
    code, report = run(ASSETS)
    assert code == 0, report
    assert report["warnings"] == []


def test_glsl_material_under_webgpu_fails(tmp_path):
    (tmp_path / "main.js").write_text(
        "import * as THREE from 'three/webgpu';\n"
        "const renderer = new THREE.WebGPURenderer();\n"
        "renderer.setAnimationLoop(() => renderer.render(scene, camera));\n", encoding="utf-8")
    (tmp_path / "fx.ts").write_text(
        "const m = new THREE.ShaderMaterial({ fragmentShader });\n"
        "// new THREE.RawShaderMaterial() in a comment is ignored\n"
        "renderer.renderAsync(scene, camera);\n", encoding="utf-8")
    nested = tmp_path / "node_modules" / "lib"
    nested.mkdir(parents=True)
    (nested / "x.js").write_text("new ShaderMaterial()", encoding="utf-8")
    code, report = run(tmp_path)
    problems = report["data"]["problems"]
    assert code == 1
    assert len(problems) == 1 and "ShaderMaterial" in problems[0]
    assert any("renderAsync" in w for w in report["warnings"])


def test_node_slots_without_webgpu_and_old_path_fail(tmp_path):
    (tmp_path / "a.js").write_text(
        "import { uv } from 'three/nodes';\n"
        "const r = new THREE.WebGLRenderer();\nmaterial.colorNode = uv();\n",
        encoding="utf-8")
    code, report = run(tmp_path)
    problems = report["data"]["problems"]
    assert code == 1
    assert any("three/nodes" in p for p in problems)
    assert any("WebGLRenderer ignores" in p for p in problems)


def test_missing_init_warns(tmp_path):
    (tmp_path / "a.js").write_text("const r = new WebGPURenderer();\nr.render(s, c);\n",
                                   encoding="utf-8")
    code, report = run(tmp_path)
    assert code == 0 and any("init()" in w for w in report["warnings"])


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing")[0] == 2
    assert run(tmp_path)[0] == 2
