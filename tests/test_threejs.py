"""The three.js engine backend: file operations, input bindings and refusals.

Builds are in test_threejs_build.py. run, capture and test need Bun, npm packages and Chromium;
they are proved by hand (see skills/engine-threejs) and by the browser driver's own checks, not in
the fast suite.
"""

import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from forjia import play as bridges
from forjia.engines.godot.runtime import blank_check
from forjia.engines.threejs import scenes
from forjia.engines.threejs.bindings import canonical_binding
from forjia.envelope import EXIT_BAD_INPUT, EXIT_TOOL_MISSING, BadInput
from threejs_games import engine, needs_node, scene

needs_bun = pytest.mark.skipif(not shutil.which("bun"), reason="bun is not installed")


@pytest.fixture
def game(tmp_path):
    project = tmp_path / "lantern"
    scenes.write_template(project, "Lantern Keeper", "0.187.0")
    return project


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
    scenes.write_template(project, "g", "0.187.0")
    assert (project / "src" / "main.js").read_text() == "// mine\n"
    assert (project / ".gitignore").read_text() == "mine\n"


def test_create_refuses_a_folder_with_package_json(tmp_path, forjia):
    (tmp_path / "package.json").write_text('{"name": "mine"}')
    code, _ = forjia("engine", "project.create", "--engine", "threejs", "--path", tmp_path)
    assert code == EXIT_BAD_INPUT
    assert json.loads((tmp_path / "package.json").read_text()) == {"name": "mine"}


def test_create_dry_run_and_missing_bun(tmp_path, forjia, monkeypatch):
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


@needs_bun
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
    code, _ = engine(forjia, game, "script.add", "--name", "tag", "--code",
                     "export default () => <a/>;")
    assert code == 1, "JSX is not JavaScript"
    code, _ = engine(forjia, game, "script.add", "--name", "broken", "--code", "let x = ;")
    assert code == 1
    assert not (game / "src" / "scripts" / "broken.js").exists()


def test_the_template_starts_on_webgpu_and_can_use_webgl(game):
    assert "renderer: 'webgpu'" in (game / "src" / "main.js").read_text()
    runtime = (game / "src" / "forjia" / "runtime.js").read_text()
    assert "import('three/webgpu')" in runtime and "await renderer.init()" in runtime
    assert "new THREE.WebGLRenderer" in runtime


@needs_node
def test_the_runtime_waits_for_an_async_script(game):
    # An async script used to be stored as a promise: its update never ran and `run` said OK.
    runtime = (game / "src" / "forjia" / "runtime.js").read_text(encoding="utf-8")
    start = runtime.index("async function attachScript")
    attach = runtime[start:runtime.index("\n}\n", start) + 3]
    code = "const SLOW_MS = 10000;" + attach + """
    const SCRIPTS = { '../scripts/hero.js': async () => ({
      default: async () => ({ update: () => 'moved' }) }) };
    const game = { scripts: [] };
    attachScript('hero', {}, game).then(() => console.log(game.scripts[0].update?.()));
    """
    result = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=False)
    assert result.stdout.strip() == "moved", result.stderr


@needs_node
def test_a_gamepad_press_is_seen_in_the_frame_that_reads_it(game):
    # The pads were read at the end of a frame, so every press waited for the next one.
    runtime = (game / "src/forjia/runtime.js").read_text(encoding="utf-8")
    loop = runtime.split("renderer.setAnimationLoop")[1]
    assert loop.index("input.startFrame()") < loop.index("script.update") \
        < loop.index("input.endFrame()")
    source = (game / "src/forjia/input.js").read_text(encoding="utf-8")
    code = source.replace("export function", "function") + """
globalThis.window = { addEventListener() {} };
const button = { pressed: false };
const pads = [{ buttons: [button], axes: [] }];
Object.defineProperty(globalThis, 'navigator', { value: { getGamepads: () => pads } });
const input = createInput({ jump: ['pad:0'] }, { addEventListener() {} });
const frame = () => {
  input.startFrame();
  const seen = ['justPressed', 'isDown', 'justReleased'].map((ask) => input[ask]('jump'));
  input.endFrame();
  return seen;
};
const seen = [frame()];
button.pressed = true;
seen.push(frame(), frame());
button.pressed = false;
seen.push(frame(), frame());
console.log(JSON.stringify(seen));
"""
    result = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    no = [False, False, False]
    assert json.loads(result.stdout) == [no, [True, True, False], [False, True, False],
                                         [False, False, True], no]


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


def test_every_feature_folder_keeps_its_own_scenes_scripts_and_media(game, forjia, tmp_path):
    # The plan gives core-loop src/scenes/test/ and each level src/levels/level-NN/.
    def ok(*args):
        code, envelope = engine(forjia, game, *args)
        assert code == 0, envelope
        return envelope["data"]
    assert ok("scene.create", "--name", "test/greybox")["scene"] == "src/scenes/test/greybox.json"
    made = ok("scene.create", "--name", "src/levels/level-01/main")
    assert made == {"scene": "src/levels/level-01/main.json", "name": "levels/level-01/main"}
    model = make_glb(tmp_path / "SK_Placeholder.glb")
    asset = ok("asset.import", "--file", model, "--dest", "src/characters")["asset"]
    ok("scene.add", "--scene", "levels/level-01/main", "--asset", asset)
    saved = json.loads((game / made["scene"]).read_text(encoding="utf-8"))
    assert saved["nodes"][-1]["asset"] == "src/characters/SK_Placeholder.glb"
    (game / "src/core").mkdir()
    (game / "src/core/tuning.json").write_text('{"speed": 1}', encoding="utf-8")
    assert ok("project.info")["scenes"] == ["levels/level-01/main", "main", "test/greybox"]
    for name in ("../main", "src/forjia/main", "a//b"):
        assert engine(forjia, game, "scene.create", "--name", name)[0] == EXIT_BAD_INPUT


@needs_node
def test_a_script_of_a_feature_folder_is_attached_by_its_path(game, forjia):
    good = "export default function rules() {\n  return {};\n}\n"
    code, envelope = engine(forjia, game, "script.add", "--name", "src/levels/level-01/rules",
                            "--code", good, "--scene", "main")
    assert code == 0, envelope
    assert scene(game)["scripts"] == ["levels/level-01/rules"]
    assert (game / "src/levels/level-01/rules.js").read_text() == good
    runtime = (game / "src/forjia/runtime.js").read_text(encoding="utf-8")
    start = runtime.index("function sceneData")
    finder = runtime[start:runtime.index("\n}\n", start) + 3]
    code = finder + """
const SCENES = {'../scenes/a.json': 1, '../b/a.json': 2, '../b/c.json': 3};
console.log(sceneData('a'), sceneData('b/c'));
"""
    done = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=False)
    assert done.stdout.split() == ["1", "3"], done.stderr


@needs_node
def test_a_portrait_scene_keeps_its_width_on_any_phone(game):
    # The height was fixed, so a taller phone cut the sides of the scene.
    runtime = (game / "src/forjia/runtime.js").read_text(encoding="utf-8")
    start = runtime.index("function resize(")
    code = runtime[start:runtime.index("\n}\n", start) + 3] + """
const shown = (view, size, innerWidth, innerHeight) => {
  globalThis.window = { innerWidth, innerHeight };
  const camera = { isOrthographicCamera: true, top: size / 2, bottom: -size / 2,
                   userData: view ? { view } : {}, updateProjectionMatrix() {} };
  resize({ camera, renderer: { setSize() {} } });
  return [camera.right - camera.left, camera.top - camera.bottom].map((v) => +v.toFixed(3));
};
console.log(JSON.stringify([
  shown({ width: 9, height: 0 }, 10, 360, 640), shown({ width: 9, height: 0 }, 10, 360, 800),
  shown({ width: 9, height: 16 }, 16, 360, 800), shown({ width: 9, height: 16 }, 16, 1600, 800),
  shown(null, 10, 500, 1000)]));
"""
    done = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=False)
    assert json.loads(done.stdout) == [[9, 16], [9, 20], [9, 20], [32, 16], [5, 10]], done.stderr


def test_a_new_project_commits_its_plan_and_not_what_a_command_makes_again(game):
    subprocess.run(["git", "init", "-q"], cwd=game, check=True)
    kept = [".forjia/plan.json", ".forjia/decisions.json", ".forjia/soul/ideas.json",
            ".forjia/visual/review.json", ".forjia/reports/core-loop.json"]
    made = [".forjia/bot-runs/a/result.json", ".forjia/preview/index.html", ".forjia/map.json",
            ".forjia/visual/level-01/sheet-a.jpg",
            ".forjia/logs/a.log", ".claude/skills/verify", "node_modules/three/package.json"]
    done = subprocess.run(["git", "check-ignore", *kept, *made], cwd=game, capture_output=True,
                          text=True, check=False)
    assert done.stdout.splitlines() == made


def test_a_capture_nobody_could_check_says_so(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "PIL", None)
    blank, warnings = blank_check(tmp_path / "shot.png")
    assert blank is None and "Pillow is missing" in warnings[0] and "forjia[images]" in warnings[0]


@needs_node
def test_another_chromium_is_used_when_playwright_misses_its_own(tmp_path):
    launcher = Path(bridges.__file__).parent / "bridges/chromium.mjs"
    code = f"""
const {{ launchChromium }} = await import({json.dumps(launcher.as_uri())});
console.log = () => {{}};
const playwright = {{ chromium: {{ launch: async ({{ executablePath }}) => {{
  if (!executablePath) throw new Error("Executable doesn't exist at /own");
  return executablePath; }} }} }};
process.stdout.write(await launchChromium(playwright, {{}}, '/other'));
const say = (error) => process.stdout.write(' ' + error.message);
await launchChromium(playwright, {{}}, undefined).catch(say);
process.env.FORJIA_CHROMIUM = '/named';
process.stdout.write(' ' + await launchChromium(playwright, {{}}, '/other'));
"""
    env = {k: v for k, v in os.environ.items() if k != "FORJIA_CHROMIUM"}
    done = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True,
                          text=True, check=False, env=env)
    assert done.stdout == "/other Executable doesn't exist at /own /named", done.stderr


@needs_node
def test_a_script_that_never_loads_is_named_in_the_log(game):
    runtime = (game / "src/forjia/runtime.js").read_text(encoding="utf-8")
    start = runtime.index("async function attachScript")
    code = "const SLOW_MS = 20;" + runtime[start:runtime.index("\n}\n", start) + 3] + """
    const SCRIPTS = { '../scripts/hero.js': () => new Promise(() => {}) };
    attachScript('hero', {}, { scripts: [] });
    setTimeout(() => process.exit(0), 200);
    """
    result = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=False)
    assert "Script hero has not loaded" in result.stderr


def test_threejs_dry_run_does_not_launch(game, forjia):
    code, envelope = engine(forjia, game, "run", "--dry-run")
    assert code == 0 and envelope["data"]["dry_run"] is True
