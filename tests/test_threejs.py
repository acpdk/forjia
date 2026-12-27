"""The three.js engine backend: file operations, input bindings and refusals.

run, capture, test and build need Bun, npm packages and Chromium; they are proved by hand (see
skills/engine-threejs) and by the browser driver's own checks, not in the fast suite.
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
from forjia.engines.threejs import backend, packaging
from forjia.engines.threejs.backend import canonical_binding, write_template
from forjia.envelope import EXIT_BAD_INPUT, EXIT_TOOL_MISSING, BadInput
from forjia.proc import ProcResult

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
needs_bun = pytest.mark.skipif(not shutil.which("bun"), reason="bun is not installed")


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


def test_build_refuses_consoles_and_needs_packages(game, forjia):
    code, envelope = engine(forjia, game, "build", "--platform", "switch")
    assert code == EXIT_BAD_INPUT and "Consoles" in envelope["summary"]
    code, envelope = engine(forjia, game, "build")
    assert code == EXIT_TOOL_MISSING
    assert "bun install" in json.dumps(envelope)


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


class FakeBun:
    """Stands in for Bun: records each call and makes what the real command would write."""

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
    bun = FakeBun(project, fail)
    monkeypatch.setattr(packaging, "run", bun)
    return packaging.package(project, platform, "bun", lambda label, text: label), bun


def test_a_desktop_build_wraps_dist_and_keeps_the_persons_files(game, monkeypatch):
    (game / "desktop").mkdir()
    (game / "desktop" / "main.cjs").write_text("// mine")
    envelope, bun = pack(monkeypatch, game, "linux")
    assert envelope.ok and envelope.data["artifact"].endswith("linux-unpacked")
    assert "electron@~" in bun.calls[0] and "electron-builder --linux" in bun.calls[1]
    config = json.loads((game / "electron-builder.json").read_text())
    assert config["appId"] == "com.example.lanternkeeper"
    assert (game / "desktop" / "main.cjs").read_text() == "// mine"


def test_a_phone_build_leaves_a_native_project_and_the_steps_to_compile(game, monkeypatch):
    envelope, bun = pack(monkeypatch, game, "android")
    assert not envelope.ok and "gradlew" in " ".join(envelope.data["steps"])
    assert [c.split("--no-install ")[-1] for c in bun.calls[1:]] == [
        "cap add android", "cap sync android"]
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
def test_the_code_of_the_game_is_built_into_one_file(game):
    """The runtime can load every script by name: ungrouped, each was a file and a request."""
    inside = ["src/scripts/hero.js", "src/core/player.js", "src/forjia-tools/x.js"]
    outside = ["src/main.js", "src/forjia/runtime.js", "tools/bot/forjia_bot.js",
               "node_modules/three/src/Three.js", "src/scenes/main.json"]
    code = """
const { default: config } = await import(process.argv[1]);
const { groups } = config.build.rolldownOptions.output.codeSplitting;
const names = process.argv.slice(2).map((id) => groups.find((g) => g.test(id))?.name ?? null);
console.log(JSON.stringify(names));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", code, (game / "vite.config.js").as_uri(),
         *[(game.resolve() / f).as_posix() for f in inside + outside]],
        capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    names = json.loads(result.stdout)
    assert len(set(names[:3])) == 1 and names[0]
    assert names[3:] == [None] * len(outside)


@needs_node
def test_a_build_holds_only_the_scripts_a_scene_names(game):
    """A page that shows work in progress was built into the game: its top-level await that never
    ended left the whole build black, with no error."""
    for file in ("scripts/hero.js", "core/player.js", "core/greybox.js", "look/preview.js"):
        out = game / "src" / file
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("export default () => {};\n", encoding="utf-8")
    main = scene(game)
    main["nodes"][0]["script"], main["scripts"] = "hero", ["core/player"]
    backend.write_json(game / "src/scenes/main.json", main)
    backend.write_json(game / "src/scenes/test/greybox.json",
                       {**main, "scripts": ["core/greybox"]})
    code = """
const { default: config } = await import(process.argv[1]);
const [src, ...asked] = process.argv.slice(2);
const kept = {};
for (const release of ['', '1']) {
  process.env.VITE_RELEASE = release;
  const plugin = config.plugins.find((p) => p.name === 'forjia-only-named');
  plugin.buildStart();
  const from = (who) => asked.filter((f) => plugin.resolveId(`../${f}`, `${src}/${who}`) === null);
  kept[release || 'debug'] = from('forjia/runtime.js');
  kept.imported = from('core/player.js');
}
console.log(JSON.stringify(kept));
"""
    asked = ["scripts/hero.js", "core/player.js", "scenes/main.json", "input-map.json",
             "core/greybox.js", "scenes/test/greybox.json", "look/preview.js"]
    done = subprocess.run(["node", "--input-type=module", "-e", code,
                           (game / "vite.config.js").as_uri(), (game / "src").as_posix(), *asked],
                          capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    kept = json.loads(done.stdout)
    assert kept["debug"] == asked[:6] and kept["1"] == asked[:4]
    assert kept["imported"] == asked  # what a module of the game imports is always built


@needs_node
def test_a_broken_json_of_the_game_is_named_by_the_build(game):
    (game / "src/look").mkdir()
    (game / "src/look/colours.json").write_text('{"sky": }', encoding="utf-8")
    code = "const { named } = await import(process.argv[1]); named(process.argv[2], false);"
    done = subprocess.run(["node", "--input-type=module", "-e", code,
                           (game / "vite.config.js").as_uri(), f"{(game / 'src').as_posix()}/"],
                          capture_output=True, text=True, check=False)
    assert done.returncode and "src/look/colours.json is not valid JSON" in done.stderr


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


def test_the_tests_of_the_runs_own_folder_are_not_the_games(game):
    assert "'.forjia/**'" in (game / "vite.config.js").read_text(encoding="utf-8")


@pytest.mark.parametrize("configuration, bot_kept, warns", [
    ("release", True, True), ("release", False, False), ("debug", True, False)])
def test_a_release_build_says_when_it_still_holds_the_bot(game, forjia, monkeypatch,
                                                         configuration, bot_kept, warns):
    vite = game.joinpath(*backend.VITE)
    vite.parent.mkdir(parents=True)
    vite.touch()
    asked = {}

    def fake_vite(args, timeout=0, cwd=None, env=None):
        asked.update(env or {})
        out = Path(args[args.index("--outDir") + 1])
        (out / "assets").mkdir(parents=True)
        (out / "index.html").touch()
        (out / "assets/hooks.js").write_text(
            "window.forjia_bot={}" if bot_kept else "", encoding="utf-8")
        return ProcResult(args, 0, "", "")

    monkeypatch.setattr(backend, "run", fake_vite)
    code, envelope = engine(forjia, game, "build", "--configuration", configuration)
    assert code == 0, envelope
    assert (asked.get("VITE_RELEASE") == "1") is (configuration == "release")
    assert any("hooks.js" in w for w in envelope["warnings"]) is warns


@pytest.mark.parametrize(("base", "warns"), [("/", True), ("./", False)])
def test_a_web_game_that_does_not_use_the_template_is_built_too(tmp_path, forjia, monkeypatch,
                                                              base, warns):
    (tmp_path / "package.json").write_text('{"devDependencies": {"vite": "*"}}', encoding="utf-8")
    code, envelope = engine(forjia, tmp_path, "build")
    assert code == EXIT_TOOL_MISSING and "bun install" in json.dumps(envelope)
    vite = tmp_path.joinpath(*backend.VITE)
    vite.parent.mkdir(parents=True)
    vite.touch()

    def fake_vite(args, timeout=0, cwd=None, env=None):
        out = Path(args[args.index("--outDir") + 1])
        out.mkdir()
        (out / "index.html").write_text(f'<script src="{base}assets/a.js"></script>',
                                        encoding="utf-8")
        return ProcResult(args, 0, "", "")

    monkeypatch.setattr(backend, "run", fake_vite)
    code, envelope = engine(forjia, tmp_path, "build")
    assert code == 0, envelope
    assert any("base: './'" in w for w in envelope["warnings"]) is warns
    code, envelope = engine(forjia, tmp_path, "run")  # the template's browser driver
    assert code == EXIT_BAD_INPUT and "runtime.js" in envelope["summary"]


def test_a_project_without_vite_is_told_so_and_not_to_install_it_again(tmp_path, forjia):
    (tmp_path / "package.json").write_text("{}", encoding="utf-8")
    code, envelope = engine(forjia, tmp_path, "build")
    assert code == EXIT_BAD_INPUT and "does not use vite" in envelope["summary"]
