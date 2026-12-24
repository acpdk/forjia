"""Tests for the realistic finish of skills/model-sourcing model_kit.py: PBR materials with
relief on a valid file, downloaded texture folders, and bad materials refused."""

import json
import struct
import subprocess
import sys
from io import BytesIO
from pathlib import Path

import pytest

from forjia.assets import gltf
from forjia.review.asset_gates import gltf_problems, mesh_limits

SKILL = Path(__file__).resolve().parents[2] / "skills/model-sourcing"
KIT, PREVIEW = SKILL / "scripts/model_kit.py", SKILL / "scripts/model_preview.py"
sys.path.insert(0, str(SKILL / "scripts"))
import model_surface  # noqa: E402

CUBE = {"shape": "box", "size": [1, 1, 1], "at": [0, 0.5, 0], "colour": "wall"}
SPEC = {"name": "Cube", "height": 1, "finish": "realistic", "palette": {"wall": "#8a7a66"},
        "parts": [CUBE]}
LIMITS = {**mesh_limits({}), "triangles": 80000, "materials_per_mesh": 6}


def run(script, *args):
    result = subprocess.run([sys.executable, str(script), *map(str, args), "--json"],
                            capture_output=True, text=True, encoding="utf-8", timeout=180)
    return result.returncode, json.loads(result.stdout)


def build(tmp_path, body, *extra):
    spec, out = tmp_path / "spec.json", tmp_path / "spec.glb"
    spec.write_text(json.dumps(body), encoding="utf-8")
    code, data = run(KIT, "build", spec, "--out", out, "--texture", 128, *extra)
    return code, data, out


def document(path):
    data = path.read_bytes()
    return json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])


# one base of each family: a dressed biped, four legs, leaves, bump, a hinge and wheels
@pytest.mark.parametrize("name", ["human", "quadruped", "plant", "stone", "hinged", "vehicle"])
def test_a_realistic_model_has_pbr_materials(tmp_path, name):
    out = tmp_path / f"{name}.glb"
    code, data = run(KIT, "build", SKILL / f"assets/recipes/{name}.json", "--out", out,
                     "--finish", "realistic", "--texture", 128)
    assert code == 0, data
    report = gltf.analyse(out)
    assert report["warnings"] == [] and gltf_problems(report, LIMITS) == []
    assert data["data"]["finish"] == "realistic"
    doc = document(out)
    assert any("normalTexture" in m and "baseColorTexture" in m["pbrMetallicRoughness"]
               and "metallicRoughnessTexture" in m["pbrMetallicRoughness"]
               for m in doc["materials"])
    assert all("COLOR_0" in p["attributes"] for m in doc["meshes"] for p in m["primitives"])


def test_the_same_realistic_spec_gives_the_same_file_and_a_preview(tmp_path):
    first = build(tmp_path, SPEC)[2].read_bytes()
    code, data, out = build(tmp_path, SPEC)
    assert code == 0 and out.read_bytes() == first
    code, data = run(PREVIEW, out, "--out", tmp_path / "p.png", "--size", 48)
    assert code == 0, data
    assert (tmp_path / "p.png").read_bytes()[:4] == b"\x89PNG"


def test_the_finish_does_not_touch_the_stylised_model(tmp_path):
    plain = {"name": "Ball", "height": 1, "parts": [
        {"shape": "tube", "path": [[0, 0, 0, 0.3], [0, 1, 0, 0.2]], "colour": "main"}]}
    code, data, out = build(tmp_path, plain)
    assert code == 0 and data["data"]["finish"] == "stylised"
    assert len(document(out)["materials"]) == 1
    before = data["data"]["triangles"]
    assert build(tmp_path, plain, "--finish", "realistic")[1]["data"]["triangles"] > before


def test_colours_of_one_surface_share_one_material(tmp_path):
    body = {**SPEC, "palette": {"wall": "#8a7a66", "coat": "#2f4858"},
            "materials": {"wall": "cloth", "coat": "cloth"},
            "parts": [CUBE, {**CUBE, "at": [0, 1.5, 0], "colour": "coat"}]}
    code, data, out = build(tmp_path, body)
    assert code == 0, data
    assert len(document(out)["materials"]) == 1


@pytest.mark.parametrize("surface", [s for s in model_surface.SURFACES
                                     if s not in ("plain", "glass")])
def test_every_surface_tiles_and_has_relief(surface):
    found = model_surface.maps(surface, 128, 1)
    assert {"colour", "normal", "orm"} <= set(found)
    image = pytest.importorskip("PIL.Image")
    for kind in ("colour", "normal"):
        picture = image.open(BytesIO(found[kind][0])).convert("L")
        size = picture.width
        px = list(picture.tobytes())
        assert len(set(px)) > 1

        def step(a, b, px=px, size=size):  # mean change between two columns
            return sum(abs(px[y * size + a] - px[y * size + b]) for y in range(size)) / size
        inside = max(step(x, x + 1) for x in range(size - 1))
        assert step(size - 1, 0) <= inside * 1.25 + 2, (surface, kind)


def test_a_downloaded_texture_folder_is_used(tmp_path):
    folder = tmp_path / "castle"
    folder.mkdir()
    maps = model_surface.maps("brick", 64, 1)
    for kind, name in (("colour", "castle_diff_1k.png"), ("normal", "castle_nor_gl_1k.png"),
                       ("orm", "castle_arm_1k.png")):
        (folder / name).write_bytes(maps[kind][0])
    code, data, out = build(tmp_path, {**SPEC, "materials": {
        "wall": {"folder": "castle", "tile": 2}}})
    assert code == 0, data
    (material,) = document(out)["materials"]
    assert {"normalTexture", "occlusionTexture"} <= set(material)
    assert maps["colour"][0] in out.read_bytes()
    code, _, _ = build(tmp_path, {**SPEC, "materials": {"wall": {"folder": "missing"}}})
    assert code == 2


@pytest.mark.parametrize("material", [
    "jelly", {"surface": "stone", "shine": 1}, {"surface": "stone", "rough": 1.2},
    {"surface": "stone", "tile": 0}, {"surface": "stone", "bump": "high"}, {},
])
def test_a_bad_material_is_refused(tmp_path, material):
    code, data, out = build(tmp_path, {**SPEC, "materials": {"wall": material}})
    assert code == 2 and not data["ok"] and not out.exists()


def test_leaves_and_bump_shape_the_surface(tmp_path):
    crown = {"shape": "leaves", "radii": [0.6, 0.5, 0.6], "count": 60, "at": [0, 1.2, 0],
             "colour": "wall"}
    code, data, out = build(tmp_path, {**SPEC, "parts": [CUBE, crown]})
    assert code == 0, data
    assert build(tmp_path, {**SPEC, "parts": [{**crown, "count": 0}]})[0] == 2
    ball = {"shape": "blob", "radii": [0.5, 0.5, 0.5], "at": [0, 0.5, 0], "colour": "wall"}
    smooth = build(tmp_path, {**SPEC, "parts": [ball]})[2].read_bytes()
    code, _, out = build(tmp_path, {**SPEC, "parts": [{**ball, "bump": [0.05, 0.2]}]})
    assert code == 0 and out.read_bytes() != smooth
