"""Tests for skills/model-sourcing: make_model.py builds real models, check_model_map.py refuses
engine primitives in the map, in the model files and in the engine project."""

import itertools
import json
import math
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from forjia.assets import gltf
from forjia.review.asset_gates import gltf_problems, mesh_limits

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/model-sourcing/scripts"
MAKE, CHECK = SCRIPTS / "make_model.py", SCRIPTS / "check_model_map.py"
BIBLE = "# Bible\n\n## Palette\n\n- #2f4858 sea\n- #f6ae2d lamp\n- #e8c9a0 skin\n\n## Music\n"


def run(script, *args):
    result = subprocess.run([sys.executable, str(script), *map(str, args), "--json"],
                            capture_output=True, text=True, encoding="utf-8", timeout=120)
    return result.returncode, json.loads(result.stdout)


def make(tmp_path, kind, name=None, *extra):
    out = tmp_path / f"{name or kind}.glb"
    code, data = run(MAKE, kind, "--out", out, *extra)
    assert code == 0, data
    return out, data["data"]


def write_glb(path: Path, parts: list[list[tuple]]) -> Path:
    """A minimal glTF with one mesh per vertex list (triangles in order)."""
    blob, views, accessors, meshes = bytearray(), [], [], []
    for points in parts:
        data = b"".join(struct.pack("<3f", *p) for p in points)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        accessors.append({"bufferView": len(views) - 1, "componentType": 5126,
                          "count": len(points), "type": "VEC3",
                          "min": [min(c) for c in zip(*points)],
                          "max": [max(c) for c in zip(*points)]})
        meshes.append({"primitives": [{"attributes": {"POSITION": len(accessors) - 1}}]})
        blob += data
    doc = {"asset": {"version": "2.0"}, "scene": 0,
           "scenes": [{"nodes": list(range(len(parts)))}],
           "nodes": [{"mesh": i} for i in range(len(parts))], "meshes": meshes,
           "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    text = json.dumps(doc).encode()
    text += b" " * (-len(text) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob))
                     + struct.pack("<II", len(text), 0x4E4F534A) + text
                     + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    return path


def ring_mesh(rings: list[tuple[float, float]], sides=24) -> list[tuple]:
    """Triangles of a surface of revolution about Y: rings are (y, radius)."""
    loops = [[(r * math.cos(2 * math.pi * k / sides), y, r * math.sin(2 * math.pi * k / sides))
              for k in range(sides)] for y, r in rings]
    tris = []
    for a, b in itertools.pairwise(loops):
        for k in range(sides):
            n = (k + 1) % sides
            tris += [a[k], b[k], b[n], a[k], b[n], a[n]]
    return tris


def capsule(radius=0.3, height=1.8, base=0.0):
    rings = []
    for i in range(7):
        a = -math.pi / 2 + (math.pi / 2) * i / 6
        rings.append((base + radius + radius * math.sin(a), radius * math.cos(a)))
    for i in range(7):
        a = (math.pi / 2) * i / 6
        rings.append((base + height - radius + radius * math.sin(a), radius * math.cos(a)))
    return ring_mesh(rings)


def sphere(radius, centre_y):
    return ring_mesh([(centre_y + radius * math.sin(-math.pi / 2 + math.pi * i / 10),
                       radius * math.cos(-math.pi / 2 + math.pi * i / 10)) for i in range(11)])


def box(size=1.0):
    h = size / 2
    corners = [(x, y, z) for x in (-h, h) for y in (-h, h) for z in (-h, h)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return [corners[i] for a, b, c, d in faces for i in (a, b, c, a, c, d)]


def model_map(tmp_path, models, **extra) -> Path:
    path = tmp_path / "model-map.json"
    path.write_text(json.dumps({"models": models, **extra}), encoding="utf-8")
    return path


def player(model="characters/keeper.glb", **changes):
    entry = {"id": "keeper", "role": "player", "model": model, "source": "generated",
             "tool": "make_model.py humanoid", "tried": ["cc0: none fits", "blender: missing"]}
    entry.update(changes)
    return entry


@pytest.mark.parametrize("kind", ["humanoid", "quadruped", "barrel", "lantern", "bottle",
                                  "mushroom", "tree", "rock"])
def test_every_kind_is_a_game_ready_gltf(tmp_path, kind):
    out, data = make(tmp_path, kind)
    report = gltf.analyse(out)
    assert report["warnings"] == []
    assert gltf_problems(report, mesh_limits({})) == []
    assert report["meshes"] == 1 and report["materials"] == 1 and report["images"] == 1
    assert report["size_m"][1] == pytest.approx(data["height_m"], rel=0.15)
    if kind in ("humanoid", "quadruped"):
        assert report["skins"] == 1 and report["animations"] == 7
        assert data["animations"] == ["attack", "death", "hit", "idle", "jump", "run", "walk"]


def test_generated_models_follow_the_bible_and_the_seed(tmp_path):
    bible = tmp_path / "style-bible.md"
    bible.write_text(BIBLE, encoding="utf-8")
    first, data = make(tmp_path, "humanoid", "a", "--bible", bible, "--seed", "1",
                       "--name", "Keeper")
    assert data["palette"]["main"] == "#2f4858" and data["palette"]["skin"] == "#e8c9a0"
    second, _ = make(tmp_path, "humanoid", "b", "--bible", bible, "--seed", "1", "--name", "Keeper")
    third, _ = make(tmp_path, "humanoid", "c", "--bible", bible, "--seed", "2", "--name", "Keeper")
    assert first.read_bytes() == second.read_bytes()
    assert first.read_bytes() != third.read_bytes()


def test_generator_refuses_bad_input_and_dry_run_writes_nothing(tmp_path):
    assert run(MAKE, "humanoid", "--out", tmp_path / "x.fbx")[0] == 2
    assert run(MAKE, "humanoid", "--out", tmp_path / "x.glb", "--palette", "red")[0] == 2
    empty = tmp_path / "bible.md"
    empty.write_text("# Bible\n", encoding="utf-8")
    assert run(MAKE, "rock", "--out", tmp_path / "r.glb", "--bible", empty)[0] == 2
    code, data = run(MAKE, "tree", "--out", tmp_path / "t.glb", "--dry-run")
    assert code == 0 and not data["data"]["written"] and not (tmp_path / "t.glb").exists()


@pytest.mark.parametrize("parts,shape", [
    ([box()], "box"), ([sphere(0.5, 0.5)], "sphere"), ([capsule()], "capsule"),
    ([ring_mesh([(0, 0.4), (1, 0.4)])], "cylinder"),
    ([ring_mesh([(0, 0.4), (1, 0.0)])], "cone"),
])
def test_primitive_shapes_are_recognised(tmp_path, parts, shape):
    sys.path.insert(0, str(SCRIPTS))
    try:
        import check_model_map
    finally:
        sys.path.pop(0)
    report = check_model_map.model_report(write_glb(tmp_path / "p.glb", parts))
    assert report["shapes"] == [shape]


def test_files_refuses_a_capsule_character_and_accepts_a_generated_one(tmp_path):
    (tmp_path / "characters").mkdir()
    write_glb(tmp_path / "characters/keeper.glb", [capsule(), sphere(0.25, 2.0)])
    code, out = run(CHECK, "files", model_map(tmp_path, [player()]), "--root", tmp_path)
    assert code == 1
    assert any("only from primitive shapes" in p for p in out["data"]["problems"])
    assert any("rig and animations" in p for p in out["data"]["problems"])
    make(tmp_path / "characters", "humanoid", "keeper")
    code, out = run(CHECK, "files", model_map(tmp_path, [player()]), "--root", tmp_path)
    assert code == 0, out


def test_files_checks_objects_and_roles(tmp_path):
    (tmp_path / "props").mkdir()
    make(tmp_path / "characters", "humanoid", "keeper")
    write_glb(tmp_path / "props/crate.glb", [box()])
    crate = {"id": "crate", "role": "object", "model": "props/crate.glb", "source": "cc0",
             "url": "https://example.org/crate", "licence": "CC0-1.0"}
    path = model_map(tmp_path, [player(), crate])
    code, out = run(CHECK, "files", path, "--root", tmp_path)
    assert code == 1 and any(p.startswith("crate:") for p in out["data"]["problems"])
    code, _ = run(CHECK, "files", path, "--root", tmp_path, "--roles", "player,character")
    assert code == 0
    assert run(CHECK, "files", path, "--root", tmp_path, "--roles", "hero")[0] == 2


def test_placeholders_pass_the_prototype_and_fail_final(tmp_path):
    make(tmp_path / "characters", "humanoid", "keeper")
    crate = {"id": "crate", "role": "object", "source": "primitive", "placeholder": True,
             "tried": ["cc0: not searched yet"]}
    path = model_map(tmp_path, [player(), crate])
    assert run(CHECK, "plan", path)[0] == 0
    assert run(CHECK, "files", path, "--root", tmp_path)[0] == 0
    code, out = run(CHECK, "plan", path, "--final")
    assert code == 1 and any("still an engine primitive" in p for p in out["data"]["problems"])
    assert run(CHECK, "files", path, "--root", tmp_path, "--final")[0] == 1


@pytest.mark.parametrize("models,expected", [
    ([{"id": "fox", "role": "creature", "model": "a.glb", "source": "blender",
       "script": "b.py"}], "no model with role 'player'"),
    ([player(), player()], "listed twice"),
    ([player(source="bob", script="")], "needs 'script'"),
    ([player(source="generated", tried=[])], "needs 'tried'"),
    ([player(source="cc0", url="https://x", licence="CC-BY-4.0")], "needs 'author'"),
    ([player(source="primitive")], "only a placeholder"),
    ([player(model="keeper.fbx")], ".glb or .gltf"),
    ([player(role="hero")], "role must be"),
])
def test_plan_problems(tmp_path, models, expected):
    code, out = run(CHECK, "plan", model_map(tmp_path, models))
    assert code == 1 and any(expected in p for p in out["data"]["problems"]), out


def project(tmp_path, files: dict[str, str | bytes]) -> Path:
    make(tmp_path / "characters", "humanoid", "keeper")
    for name, content in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("name,content", [
    ("core/player.tscn", '[sub_resource type="CapsuleMesh" id="1"]\n'),
    ("core/level.tscn", "[node name=\"Wall\" type=\"CSGBox3D\" parent=\".\"]\n"),
    ("src/player.js", "const body = new THREE.CapsuleGeometry(0.3, 1.2);\n"),
    ("src/Player.tsx", "<mesh><boxGeometry args={[1, 1, 1]} /></mesh>\n"),
    ("Assets/_Game/Player.cs", "var go = GameObject.CreatePrimitive(PrimitiveType.Capsule);\n"),
    ("Assets/_Game/Main.unity",
     "  m_Mesh: {fileID: 10208, guid: 0000000000000000e000000000000000, type: 0}\n"),
    ("Content/Game/Maps/Main.umap", b"\x00\x01/Engine/BasicShapes/Cube\x00"),
])
def test_scenes_finds_engine_primitives_in_every_engine(tmp_path, name, content):
    root = project(tmp_path, {name: content, "main.txt": "keeper.glb"})
    code, out = run(CHECK, "scenes", model_map(root, [player()]), "--root", root)
    assert code == 1
    assert any(p.startswith(name) for p in out["data"]["problems"]), out


def test_scenes_passes_when_the_model_is_used_and_primitives_are_allowed(tmp_path):
    root = project(tmp_path, {
        "core/player.tscn": '[ext_resource path="res://characters/keeper.glb" type="PackedScene"]\n'
                            '[sub_resource type="CapsuleShape3D" id="1"]\n',
        "levels/walls.tscn": '[node name="Wall" type="CSGBox3D"]\n',
        "src/sky.js": "new THREE.SphereGeometry(500); // forjia:allow-primitive sky dome\n",
        "scenes/test/greybox.tscn": '[sub_resource type="BoxMesh" id="1"]\n',
        "tests/check.gd": "var m = BoxMesh.new()\n",
    })
    allowed = [{"path": "levels/walls.tscn", "reason": "bible: plain whitewashed blocks"}]
    code, out = run(CHECK, "scenes", model_map(root, [player()], allowed_primitives=allowed),
                    "--root", root)
    assert code == 0, out


def test_scenes_reports_a_model_that_nothing_uses(tmp_path):
    root = project(tmp_path, {"core/player.tscn": "[node name=\"Player\" type=\"Node3D\"]\n"})
    code, out = run(CHECK, "scenes", model_map(root, [player()]), "--root", root)
    assert code == 1 and any("never used" in p for p in out["data"]["problems"])


def test_unity_models_count_as_used_through_their_guid(tmp_path):
    guid = "0123456789abcdef0123456789abcdef"
    root = project(tmp_path, {
        "characters/keeper.glb.meta": f"fileFormatVersion: 2\nguid: {guid}\n",
        "Assets/_Game/Main.unity": f"  m_SourcePrefab: {{fileID: 100100000, guid: {guid}}}\n"})
    code, out = run(CHECK, "scenes", model_map(root, [player()]), "--root", root)
    assert code == 0, out


def test_bad_map_is_bad_input(tmp_path):
    bad = tmp_path / "map.json"
    bad.write_text("{\"models\": 3}", encoding="utf-8")
    assert run(CHECK, "plan", bad)[0] == 2
    assert run(CHECK, "plan", tmp_path / "missing.json")[0] == 2
    assert run(CHECK, "scenes", model_map(tmp_path, [player()]), "--root",
               tmp_path / "nowhere")[0] == 2
