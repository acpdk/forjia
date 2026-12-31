"""Tests for skills/vegetation-foliage/scripts/grow_tree.py: small trees, read back from the GLB."""

import json
import struct
import subprocess
import sys
from array import array
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "vegetation-foliage"
SCRIPT = SKILL / "scripts" / "grow_tree.py"
SMALL = {"grow": {"height": 4, "years": 12, "bare_trunk": 0.8}, "wood": {"thick": 0.05}}
SIZES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
KINDS = {5126: "f", 5125: "I", 5121: "B"}


def grow(tmp_path, species, *args, out="tree.glb"):
    path = tmp_path / "species.json"
    path.write_text(json.dumps(species), encoding="utf-8")
    done = subprocess.run([sys.executable, str(SCRIPT), str(path), "--out", str(tmp_path / out),
                           *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in done.stderr, done.stderr
    return done.returncode, json.loads(done.stdout)


def read(path):
    """The JSON of a GLB, and a reader of its accessors."""
    data = path.read_bytes()
    magic, version, size = struct.unpack_from("<III", data)
    assert (magic, version, size) == (0x46546C67, 2, len(data))
    length = struct.unpack_from("<I", data, 12)[0]
    scene, blob = json.loads(data[20:20 + length]), data[28 + length:]
    assert scene["buffers"][0]["byteLength"] == len(blob)

    def values(index):
        entry = scene["accessors"][index]
        view = scene["bufferViews"][entry["bufferView"]]
        part = blob[view["byteOffset"]:view["byteOffset"] + view["byteLength"]]
        got = array(KINDS[entry["componentType"]], part)
        assert len(got) == entry["count"] * SIZES[entry["type"]]
        return got
    return scene, values


def test_the_same_seed_gives_the_same_tree_and_another_seed_another(tmp_path):
    for name, seed in (("a.glb", 4), ("b.glb", 4), ("c.glb", 5)):
        code, report = grow(tmp_path, SMALL, "--seed", seed, out=name)
        assert code == 0, report
    a, b, c = ((tmp_path / name).read_bytes() for name in ("a.glb", "b.glb", "c.glb"))
    assert a.replace(b'"a"', b'"b"') == b
    assert a.replace(b'"a"', b'"c"') != c


def test_every_number_of_the_glb_is_in_range(tmp_path):
    code, report = grow(tmp_path, SMALL)
    assert code == 0, report
    scene, values = read(tmp_path / "tree.glb")
    assert [m["name"] for m in scene["materials"]] == ["bark", "leaves"]
    faces = []
    for part in scene["meshes"][0]["primitives"]:
        places = part["attributes"]
        points, normals = values(places["POSITION"]), values(places["NORMAL"])
        for k in range(0, len(normals), 3):
            assert sum(v * v for v in normals[k:k + 3]) == pytest.approx(1, abs=1e-4)
        assert max(values(part["indices"])) < len(points) // 3
        box = scene["accessors"][places["POSITION"]]
        assert box["max"][1] < 5 and box["min"][1] > -1
        assert box["max"] == [max(points[k::3]) for k in range(3)]
        faces.append(len(values(part["indices"])) // 3)
    row = report["data"]["trees"][0]
    assert row["width_m"] / 2 - 0.1 <= row["crown_radius_m"] <= row["width_m"]
    assert faces == [row["wood_triangles"], row["leaf_triangles"]]


def test_faces_look_outwards(tmp_path):
    grow(tmp_path, SMALL)
    scene, values = read(tmp_path / "tree.glb")
    part = scene["meshes"][0]["primitives"][0]
    points, normals = (values(part["attributes"][name]) for name in ("POSITION", "NORMAL"))
    indices, right = values(part["indices"]), 0
    for k in range(0, len(indices), 3):
        a, b, c = (points[i * 3:i * 3 + 3] for i in indices[k:k + 3])
        u, v = [b[n] - a[n] for n in range(3)], [c[n] - a[n] for n in range(3)]
        face = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        out = [sum(normals[i * 3 + n] for i in indices[k:k + 3]) for n in range(3)]
        right += sum(p * q for p, q in zip(face, out, strict=True)) >= 0
    assert right > 0.97 * len(indices) / 3


def test_less_detail_is_the_same_tree_with_fewer_triangles(tmp_path):
    code, report = grow(tmp_path, SMALL, "--detail", "1,0.3")
    assert code == 0, report
    whole, less = report["data"]["trees"]
    assert Path(less["file"]).name == "tree-lod1.glb" and Path(less["file"]).is_file()
    assert whole["height_m"] == less["height_m"]
    for kind in ("wood_triangles", "leaf_triangles"):
        assert 0 < less[kind] < 0.5 * whole[kind]


@pytest.mark.parametrize("step", [0.05, 0.1])
def test_a_trunk_with_a_step_shorter_than_the_lowest_branch_grows(tmp_path, step):
    grown = {"grow": {"height": 2, "years": 10, "step": step}}
    code, report = grow(tmp_path, grown, "--seed", 1, "--dry-run")
    assert code == 0, report
    row = report["data"]["trees"][0]
    assert row["height_m"] > 1 and row["leaf_triangles"] > 0, row


def test_neighbours_take_the_light_of_each_other(tmp_path):
    def leaves(stand):
        code, report = grow(tmp_path, SMALL | {"stand": stand}, "--dry-run")
        assert code == 0, report
        return [row["leaf_triangles"] for row in report["data"]["trees"]]
    apart = leaves([[0, 0], [12, 0], [0, 12], [12, 12]])
    close = leaves([[0, 0], [0.6, 0], [0, 0.6], [0.6, 0.6]])
    assert sum(close) < 0.8 * sum(apart)


def test_a_trunk_without_side_buds_has_branches_only_in_tiers(tmp_path):
    fir = {"height": 5, "whorl": 4, "flat": 0.5, "lead_young": 0.75, "lead_old": 0.7}
    wood = [grow(tmp_path, SMALL | {"grow": fir | more}, "--dry-run")[1]["data"]["trees"][0]
            ["wood_triangles"] for more in ({}, {"trunk_buds": 0}, {"uneven": 0.5})]
    assert wood[1] < wood[0] != wood[2]


def test_a_stand_far_from_the_origin_is_the_same_stand(tmp_path):
    here = grow(tmp_path, SMALL | {"stand": [[0, 0], [2, 0]]}, "--dry-run")[1]["data"]["trees"]
    there = grow(tmp_path, SMALL | {"stand": [[64, 32], [66, 32]]}, "--dry-run")[1]["data"]["trees"]
    assert [row["leaf_triangles"] for row in here] == [row["leaf_triangles"] for row in there]
    assert there[1]["place"] == [66, 32] and there[1]["file"].endswith("tree-2.glb")


@pytest.mark.parametrize("name", ["broadleaf", "conifer", "city", "dead"])
def test_the_species_to_start_from_grow(tmp_path, name):
    species = json.loads((SKILL / "assets" / "trees" / f"{name}.json").read_text(encoding="utf-8"))
    species["grow"] |= {"height": 5, "bare_trunk": 1}   # small, to be quick
    code, report = grow(tmp_path, species, "--detail", 0.3)
    assert code == 0, report
    row = report["data"]["trees"][0]
    assert row["wood_triangles"] > 0
    assert (row["leaf_triangles"] == 0) == (name == "dead")


@pytest.mark.parametrize(("species", "said"), [
    ({"grow": {"heigth": 3}}, "heigth"),
    ({"grow": {"height": 400}}, "grow.height must be a number from 2 to 40"),
    ({"grow": {"height": True}}, "grow.height"),
    ({"grow": {"height": 5, "bare_trunk": 5}}, "bare_trunk"),
    ({"grow": []}, "grow must be an object"),
    ({"leaves": {"crossed": 1}}, "leaves.crossed"),
    ({"leaves": {"tint": [1, 2]}}, "leaves.tint"),
    ({"leaves": {"sheet": "none.json"}}, "none.json"),
    ({"bark": {"colour": "species.json"}}, "must be a PNG or a JPEG"),
    ({"stand": []}, "stand"),
    ({"stand": [[-100, -100], [100, 100]]}, "too big"),
    ({"trunk": {}}, "a species has only"),
])
def test_a_wrong_species_is_refused_by_name(tmp_path, species, said):
    code, report = grow(tmp_path, species)
    assert code == 2 and said in report["summary"], report
    assert not (tmp_path / "tree.glb").exists()


@pytest.mark.parametrize("args", [("--detail", "2"), ("--detail", "a"), ("--detail", "")])
def test_a_wrong_detail_is_refused(tmp_path, args):
    code, report = grow(tmp_path, SMALL, *args)
    assert code == 2 and "--detail" in report["summary"]


def test_pictures_go_in_the_glb_and_the_bark_comes_out(tmp_path):
    image = pytest.importorskip("PIL.Image")
    image.new("RGB", (8, 8), (90, 60, 40)).save(tmp_path / "bark.jpg")
    ridges = image.new("L", (64, 64))
    ridges.putdata([255 if x // 8 % 2 else 0 for _ in range(64) for x in range(64)])
    ridges.save(tmp_path / "high.png")
    image.new("RGBA", (16, 16), (20, 90, 10, 255)).save(tmp_path / "leaf.png")
    sheet = {"picture": "leaf.png", "cells": 1, "grid": 1, "widths": [0.5]}
    (tmp_path / "leaf.json").write_text(json.dumps(sheet), encoding="utf-8")
    plain = SMALL | {"bark": {"colour": "bark.jpg"}, "leaves": {"sheet": "leaf.json"}}
    code, report = grow(tmp_path, plain, out="plain.glb")
    assert code == 0 and report["warnings"] == [], report
    scene, flat = read(tmp_path / "plain.glb")
    assert [i["mimeType"] for i in scene["images"]] == ["image/jpeg", "image/png"]
    assert scene["materials"][1]["alphaMode"] == "MASK"
    code, report = grow(tmp_path, plain | {"bark": {"colour": "bark.jpg", "height": "high.png"}})
    assert code == 0, report
    _, deep = read(tmp_path / "tree.glb")
    place = scene["meshes"][0]["primitives"][0]["attributes"]["POSITION"]
    moved = max(abs(a - b) for a, b in zip(flat(place), deep(place), strict=True))
    assert 0.001 < moved < 0.03
