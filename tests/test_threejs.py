"""The three.js engine backend: file operations, input bindings and refusals.

run, capture, test and build need Node, npm packages and Chromium; they are proved by hand (see
skills/engine-threejs) and by the browser driver's own checks, not in the fast suite.
"""

import json
import shutil
import struct
import subprocess

import pytest

from forjia.engines.threejs import packaging
from forjia.engines.threejs.backend import canonical_binding, write_template
from forjia.envelope import EXIT_BAD_INPUT, EXIT_TOOL_MISSING, BadInput
from forjia.proc import ProcResult

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


@pytest.fixture
def game(tmp_path):
    project = tmp_path / "lantern"
    write_template(project, "Lantern Keeper", "0.187.0")
    return project


def engine(forjia, project, *args):
    return forjia("engine", *args, "--engine", "threejs", "--project", project)


def scene(project, name="main"):
    return json.loads((project / "src" / "scenes" / f"{name}.json").read_text())


def make_glb(path):
    document = json.dumps({"asset": {"version": "2.0"}, "scenes": [{"nodes": []}]}).encode()
    document += b" " * (-len(document) % 4)
    chunk = struct.pack("<II", len(document), 0x4E4F534A) + document
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(chunk)) + chunk)
    return path


def test_template_has_runtime_scene_and_pinned_three(game):
    package = json.loads((game / "package.json").read_text())
    assert package["dependencies"]["three"] == "~0.187.0"
    assert package["name"] == "lantern-keeper"
    assert "Lantern Keeper" in (game / "index.html").read_text()
    assert (game / "src" / "forjia" / "runtime.js").is_file()
    kinds = {n["type"] for n in scene(game)["nodes"]}
    assert {"camera", "light"} <= kinds


def test_template_keeps_existing_files(tmp_path):
    project = tmp_path / "g"
    (project / "src").mkdir(parents=True)
    (project / "src" / "main.js").write_text("// mine\n")
    (project / ".gitignore").write_text("mine\n")
    write_template(project, "g", "0.187.0")
    assert (project / "src" / "main.js").read_text() == "// mine\n"
    assert (project / ".gitignore").read_text() == "mine\n"


def test_create_refuses_a_folder_with_package_json(tmp_path, forjia):
    (tmp_path / "package.json").write_text('{"name": "mine"}')
    code, _ = forjia("engine", "project.create", "--engine", "threejs", "--path", tmp_path)
    assert code == EXIT_BAD_INPUT
    assert json.loads((tmp_path / "package.json").read_text()) == {"name": "mine"}


def test_create_dry_run_and_missing_node(tmp_path, forjia, monkeypatch):
    target = tmp_path / "web"
    code, envelope = forjia("engine", "project.create", "--engine", "threejs", "--path", target,
                            "--version", "r187", "--dry-run")
    assert code == 0 and envelope["data"]["three"] == "0.187.0"
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    code, _ = forjia("engine", "project.create", "--engine", "threejs", "--path", target)
    assert code == EXIT_TOOL_MISSING
    assert not target.exists()


def test_scene_create_and_add(game, forjia):
    code, _ = engine(forjia, game, "scene.create", "--name", "level-01", "--kind", "2d")
    assert code == 0
    assert scene(game, "level-01")["kind"] == "2d"
    code, _ = engine(forjia, game, "scene.add", "--scene", "level-01", "--primitive", "box",
                     "--name", "crate", "--position", "1,2,3")
    assert code == 0
    code, _ = engine(forjia, game, "scene.add", "--scene", "level-01", "--primitive", "sphere",
                     "--name", "ball", "--parent", "crate")
    assert code == 0
    nodes = {n["name"]: n for n in scene(game, "level-01")["nodes"]}
    assert nodes["crate"]["position"] == [1.0, 2.0, 3.0]
    assert nodes["ball"]["parent"] == "crate"
    code, _ = engine(forjia, game, "scene.add", "--scene", "level-01", "--primitive", "box",
                     "--name", "crate")
    assert code == EXIT_BAD_INPUT  # duplicate name
    code, _ = engine(forjia, game, "scene.add", "--scene", "level-01", "--primitive", "box",
                     "--parent", "nowhere")
    assert code == EXIT_BAD_INPUT


def test_asset_import_checks_and_places_files(game, forjia, tmp_path):
    glb = make_glb(tmp_path / "hero.glb")
    code, envelope = engine(forjia, game, "asset.import", "--file", glb)
    assert code == 0
    assert envelope["data"]["asset"] == "src/assets/models/hero.glb"
    code, _ = engine(forjia, game, "scene.add", "--asset", "src/assets/models/hero.glb")
    assert code == 0
    assert scene(game)["nodes"][-1] == {"name": "hero", "type": "asset",
                                        "asset": "src/assets/models/hero.glb"}
    fake = tmp_path / "fake.png"
    fake.write_bytes(b"not a png")
    code, _ = engine(forjia, game, "asset.import", "--file", fake)
    assert code == 1
    assert not (game / "src" / "assets" / "textures" / "fake.png").exists()
    fbx = tmp_path / "hero.fbx"
    fbx.write_bytes(b"x")
    code, _ = engine(forjia, game, "asset.import", "--file", fbx)
    assert code == EXIT_BAD_INPUT
    code, _ = engine(forjia, game, "asset.import", "--file", glb, "--dest", "../outside")
    assert code == EXIT_BAD_INPUT


def test_input_map_writes_canonical_bindings(game, forjia):
    code, envelope = engine(forjia, game, "input.map", "--actions",
                            '{"jump": ["space", "joy:a"], "left": ["a", "left", "mouse:right"]}')
    assert code == 0
    saved = json.loads((game / "src" / "input-map.json").read_text())
    assert saved == {"jump": ["key:Space", "pad:0"],
                     "left": ["key:KeyA", "key:ArrowLeft", "mouse:2"]}
    code, envelope = engine(forjia, game, "project.info")
    assert envelope["data"]["actions"] == ["jump", "left"]
    assert envelope["data"]["installed"] is False


def test_canonical_binding_rejects_unknown_names():
    assert canonical_binding("KeyW") == "key:KeyW"
    assert canonical_binding("7") == "key:Digit7"
    assert canonical_binding("key:Space") == "key:Space"
    assert canonical_binding("joy:ls-left") == "pad:axis0-"
    assert canonical_binding("joy:rs-down") == "pad:axis3+"
    assert canonical_binding("pad:axis1-") == "pad:axis1-"
    with pytest.raises(BadInput):
        canonical_binding("joy:banana")
    with pytest.raises(BadInput):
        canonical_binding("key:Nonsense")


@needs_node
def test_script_add_attaches_and_keeps_last_good_file(game, forjia):
    engine(forjia, game, "scene.add", "--primitive", "box", "--name", "crate")
    good = ("export default function spin(node) {\n"
            "  return { update(dt) { node.rotation.y += dt; } };\n}\n")
    code, envelope = engine(forjia, game, "script.add", "--name", "spin", "--code", good,
                            "--scene", "main", "--parent", "crate")
    assert code == 0, envelope
    assert scene(game)["nodes"][-1]["script"] == "spin"
    code, envelope = engine(forjia, game, "script.add", "--name", "spin", "--code",
                            "export default function( {")
    assert code == 1
    assert (game / "src" / "scripts" / "spin.js").read_text() == good
    code, _ = engine(forjia, game, "script.add", "--name", "broken", "--code", "let x = ;")
    assert code == 1
    assert not (game / "src" / "scripts" / "broken.js").exists()


def test_build_refuses_consoles_and_needs_packages(game, forjia):
    code, envelope = engine(forjia, game, "build", "--platform", "switch")
    assert code == EXIT_BAD_INPUT and "Consoles" in envelope["summary"]
    code, envelope = engine(forjia, game, "build")
    assert code == EXIT_TOOL_MISSING
    assert "npm install" in json.dumps(envelope)


def test_threejs_dry_run_does_not_launch(game, forjia):
    code, envelope = engine(forjia, game, "run", "--dry-run")
    assert code == 0 and envelope["data"]["dry_run"] is True


def test_the_template_starts_on_webgpu_and_can_use_webgl(game):
    assert "renderer: 'webgpu'" in (game / "src" / "main.js").read_text()
    runtime = (game / "src" / "forjia" / "runtime.js").read_text()
    assert "import('three/webgpu')" in runtime and "await renderer.init()" in runtime
    assert "new THREE.WebGLRenderer" in runtime


@pytest.mark.parametrize(("platform", "tool"), [("windows", "Electron"), ("linux", "Electron"),
                                                ("macos", "Electron"), ("android", "Capacitor"),
                                                ("ios", "Capacitor")])
def test_a_platform_dry_run_names_its_wrapper_and_writes_nothing(game, forjia, platform, tool):
    before = sorted(game.rglob("*"))
    code, envelope = engine(forjia, game, "build", "--platform", platform, "--dry-run")
    assert code == 0 and tool in envelope["summary"]
    assert sorted(game.rglob("*")) == before


class FakeNpm:
    """Stands in for npm: records each call and makes what the real command would write."""

    def __init__(self, project, fail=None):
        self.project, self.fail, self.calls = project, fail, []

    def __call__(self, args, timeout=0, cwd=None):
        command = " ".join(args[1:])
        self.calls.append(command)
        if self.fail and self.fail in command:
            return ProcResult(args, 1, "\x1b[31m[fatal]\x1b[39m needs NodeJS >=24\n", "")
        if "electron-builder --" in command:
            app = self.project / "release" / "linux-unpacked"
            app.mkdir(parents=True)
            (app / "game").write_text("app")
        if "cap add" in command:
            (self.project / args[-1]).mkdir()
        return ProcResult(args, 0, "", "")


def pack(monkeypatch, project, platform, fail=None):
    npm = FakeNpm(project, fail)
    monkeypatch.setattr(packaging, "run", npm)
    return packaging.package(project, platform, "npm", lambda label, text: label), npm


def test_a_desktop_build_wraps_dist_and_keeps_the_persons_files(game, monkeypatch):
    (game / "desktop").mkdir()
    (game / "desktop" / "main.cjs").write_text("// mine")
    envelope, npm = pack(monkeypatch, game, "linux")
    assert envelope.ok and envelope.data["artifact"].endswith("linux-unpacked")
    assert "electron@~" in npm.calls[0] and "electron-builder --linux" in npm.calls[1]
    config = json.loads((game / "electron-builder.json").read_text())
    assert config["appId"] == "com.example.lanternkeeper"
    assert (game / "desktop" / "main.cjs").read_text() == "// mine"


def test_a_phone_build_leaves_a_native_project_and_the_steps_to_compile(game, monkeypatch):
    envelope, npm = pack(monkeypatch, game, "android")
    assert not envelope.ok and "gradlew" in " ".join(envelope.data["steps"])
    assert [c.split("-- ")[-1] for c in npm.calls[1:]] == ["cap add android", "cap sync android"]
    assert json.loads((game / "capacitor.config.json").read_text())["webDir"] == "dist"


def test_a_failed_wrapper_says_why(game, monkeypatch):
    envelope, _ = pack(monkeypatch, game, "android", fail="cap add")
    assert not envelope.ok and "needs NodeJS >=24" in envelope.summary
    assert "\x1b" not in envelope.summary


@needs_node
def test_the_runtime_waits_for_an_async_script(game):
    # An async script used to be stored as a promise: its update never ran and `run` said OK.
    runtime = (game / "src" / "forjia" / "runtime.js").read_text(encoding="utf-8")
    start = runtime.index("async function attachScript")
    attach = runtime[start:runtime.index("\n}\n", start) + 3]
    code = attach + """
    const SCRIPTS = { '../scripts/hero.js': async () => ({
      default: async () => ({ update: () => 'moved' }) }) };
    const game = { scripts: [] };
    attachScript('hero', {}, game).then(() => console.log(game.scripts[0].update?.()));
    """
    result = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=False)
    assert result.stdout.strip() == "moved", result.stderr


@needs_node
def test_the_runtime_draws_at_most_60_frames_a_second_on_any_screen(game):
    runtime = (game / "src/forjia/runtime.js").read_text(encoding="utf-8")
    assert "if (!due(now)) return;" in runtime
    cap = runtime.split("export function frameCap")[1].split("\nfunction ")[0]
    code = "function frameCap" + cap + """
const rate = (hz) => {
  const due = frameCap(60);
  let drawn = 0;
  for (let i = 0; i < hz * 10; i += 1) if (due(1000 + i * 1000 / hz)) drawn += 1;
  return drawn / 10;
};
console.log(JSON.stringify([30, 60, 75, 144, 240, 1000].map(rate)));
"""
    result = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    rates = json.loads(result.stdout)
    assert rates[0] == 30 and rates[1] == 60
    assert all(55 < rate <= 61 for rate in rates[2:]), rates


@pytest.mark.parametrize("out", ["src", "public", "src/scenes", ".", "..", "tools", "MINE"])
def test_a_build_never_empties_a_folder_that_is_not_a_build(game, forjia, tmp_path, out):
    # Vite empties its output folder first: `--out src` deleted the game.
    mine = tmp_path / "mine"
    mine.mkdir()
    (mine / "thesis.txt").write_text("years of work", encoding="utf-8")
    for extra in ([], ["--dry-run"]):
        code, envelope = engine(forjia, game, "build", "--out", mine if out == "MINE" else out,
                                *extra)
        assert code == EXIT_BAD_INPUT and "empties its output folder" in envelope["summary"]
    assert (mine / "thesis.txt").is_file() and (game / "src/main.js").is_file()


def test_a_build_replaces_an_earlier_build_or_an_empty_folder(game, forjia, tmp_path):
    old, empty = tmp_path / "old", tmp_path / "empty"
    (old / "assets").mkdir(parents=True)
    (old / "index.html").write_text("<html>", encoding="utf-8")
    empty.mkdir()
    (game / "dist").mkdir()
    (game / "dist" / "notes.txt").write_text("x", encoding="utf-8")
    for out in (old, empty, tmp_path / "new", "dist", "builds/web"):
        code, _ = engine(forjia, game, "build", "--out", out, "--dry-run")
        assert code == 0, out


@needs_node
def test_a_scene_left_frees_the_graphics_card(game):
    runtime = (game / "src/forjia/runtime.js").read_text(encoding="utf-8")
    assert "if (left) disposeScene(left);" in runtime
    start = runtime.index("function disposeScene")
    code = runtime[start:runtime.index("\n}\n", start) + 3] + """
const freed = [];
const thing = (name, more = {}) => ({ dispose: () => freed.push(name), ...more });
const map = thing('map', { isTexture: true });
const target = thing('target', { isTexture: true, isRenderTargetTexture: true });
const material = [thing('a', { map }), thing('b', { target })];
const nodes = [{ geometry: thing('geometry'), material }, thing('light'), {}];
const scene = { dispose: () => freed.push('scene'), traverse: (f) => [scene, ...nodes].forEach(f) };
disposeScene(scene);
console.log(freed.join(' '));
"""
    result = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=False)
    assert result.stdout.strip() == "geometry map a b light", result.stderr
