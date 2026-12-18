"""The three.js engine backend: file operations, input bindings and refusals.

run, capture, test and build need Node, npm packages and Chromium; they are proved by hand (see
skills/engine-threejs) and by the browser driver's own checks, not in the fast suite.
"""

import json
import shutil
import struct

import pytest

from forjia.engines.threejs.backend import canonical_binding, write_template
from forjia.envelope import EXIT_BAD_INPUT, EXIT_TOOL_MISSING, BadInput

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


def test_build_is_web_only_and_needs_packages(game, forjia):
    code, _ = engine(forjia, game, "build", "--platform", "windows")
    assert code == EXIT_BAD_INPUT
    code, envelope = engine(forjia, game, "build")
    assert code == EXIT_TOOL_MISSING
    assert "npm install" in json.dumps(envelope)


def test_threejs_dry_run_does_not_launch(game, forjia):
    code, envelope = engine(forjia, game, "run", "--dry-run")
    assert code == 0 and envelope["data"]["dry_run"] is True
