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
    warnings = " ".join(report["report"][(tmp_path / "enemy.gd").as_posix()]["warnings"])
    assert code == 0
    assert "node lookup" in warnings
    assert "over 40" in warnings
    assert run(tmp_path, "--strict")[0] == 1


def test_csharp_update_allocation_and_function_limit(tmp_path):
    body = ["        var list = new List<int>();"] + ["        x++;"] * 130
    source = ["class Enemy {", "    void Update()", "    {", *body, "    }", "}"]
    (tmp_path / "Enemy.cs").write_text("\n".join(source) + "\n")
    code, report = run(tmp_path)
    result = report["report"][(tmp_path / "Enemy.cs").as_posix()]
    assert code == 1
    assert "exceeds 120" in result["problems"][0]
    assert any("allocation" in w for w in result["warnings"])


def test_file_cap_and_baseline_ratchet(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    big = src / "Big.cpp"
    big.write_text("int x;\n" * 501)
    baseline = tmp_path / "baseline.json"
    assert run(src)[0] == 1
    subprocess.run([sys.executable, str(SCRIPT), str(src), "--baseline", str(baseline),
                    "--write-baseline"], check=True, capture_output=True)
    assert run(src, "--baseline", baseline)[0] == 0
    big.write_text("int x;\n" * 502)
    assert run(src, "--baseline", baseline)[0] == 1


def test_skips_vendor_folders_and_bad_input(tmp_path):
    vendor = tmp_path / "addons" / "gut"
    vendor.mkdir(parents=True)
    (vendor / "huge.gd").write_text("var x\n" * 2000)
    assert run(tmp_path)[0] == 0
    assert run(tmp_path / "missing")[0] == 2


def test_an_old_long_function_is_known_until_its_file_grows(tmp_path):
    old = tmp_path / "old.gd"
    old.write_text("\n".join(gd_function("move", 130)) + "\n")
    baseline = tmp_path / "baseline.json"
    assert run(old)[0] == 1
    subprocess.run([sys.executable, str(SCRIPT), str(old), "--baseline", str(baseline),
                    "--write-baseline"], check=True, capture_output=True)
    assert run(old, "--baseline", baseline)[0] == 0
    old.write_text("\n".join(gd_function("move", 131)) + "\n")
    assert run(old, "--baseline", baseline)[0] == 1


TS_MODULE = """import * as THREE from 'three';
export default function (node, game) {
  return {
    update(dt: number): void {
      const step = new THREE.Vector3();
      if (dt > 1) { step.set(1, 0, 0); }
    },
    dispose() {},
  };
}
class Pool extends Base {
  private async load<T>(path: string,
      retries = count()): Promise<Map<string, T>> {
    for (const item of this.items) { use(item); }
  }
  onHit = async (event) => {
    switch (event.kind) { case 1: { break; } }
  };
}
requestAnimationFrame(() => {
  scene.getObjectByName('hero');
});
"""


def found(source):
    sys.path.insert(0, str(SCRIPT.parent))
    try:
        from js_functions import functions_js
    finally:
        sys.path.pop(0)
    return {name: (first + 1, last + 1, own) for name, first, last, own in functions_js(source)[0]}


def test_javascript_and_typescript_are_measured(tmp_path):
    assert found(TS_MODULE) == {
        "default": (2, 10, 4), "update": (4, 7, 4), "dispose": (8, 8, 1), "load": (12, 15, 4),
        "onHit": (16, 18, 3), "requestAnimationFrame callback": (20, 22, 3)}
    (tmp_path / "player.ts").write_text(TS_MODULE)
    code, report = run(tmp_path)
    warnings = report["report"][(tmp_path / "player.ts").as_posix()]["warnings"]
    assert code == 0
    assert [w.split(":")[0] for w in warnings] == [
        "line 5 in update", "line 21 in requestAnimationFrame callback"]
    (tmp_path / "long.js").write_text("const run = () => {\n" + "  step();\n" * 119 + "};\n")
    code, report = run(tmp_path)
    assert code == 1
    assert "function run (line 1, 121 lines) exceeds 120" in \
        report["report"][(tmp_path / "long.js").as_posix()]["problems"]


def test_shaders_strings_and_regexes_are_not_code():
    source = """const glsl = `void main() { {{ ${ parts.map((p) => { return '}'; }) } {{`;
const odd = /[{/]"{/g; const half = a / b / c; // {{ it's
/* { */ const text = "a { \\" {";
function real() {
}
"""
    assert found(source) == {"map callback": (1, 1, 1), "real": (4, 5, 2)}


def test_generated_web_code_is_skipped_and_fast(tmp_path):
    for name in ("node_modules/three/three.js", "dist/index.js", ".claude/tool.js",
                 "src/lib.min.js", "src/types.d.ts"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("let x;\n" * 2000)
    code, report = run(tmp_path)
    assert (code, report["files"]) == (0, 0)
    (tmp_path / "src/bundle.js").write_text("function a(b){if(b){c()}}" * 20_000)
    assert run(tmp_path)[0] == 0
