"""Tests for the people and creatures of skills/model-sourcing: the packs are checked before use,
a creature is resized, recoloured and animated, and every person recipe builds.

The tests that need the real packs (131 MB) are skipped when the cache has none."""

import base64
import hashlib
import importlib.util
import io
import json
import math
import os
import re
import struct
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

from forjia.assets import gltf
from forjia.review.asset_gates import gltf_problems, mesh_limits

SKILL = Path(__file__).resolve().parents[2] / "skills/model-sourcing"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
import human_body  # noqa: E402
import make_model  # noqa: E402
import model_math  # noqa: E402
import model_mesh  # noqa: E402
import model_packs  # noqa: E402
import model_skin  # noqa: E402

PEOPLE = sorted(p.stem for p in (SKILL / "assets/people").glob("*.json"))
LIMITS = {**mesh_limits({}), "triangles": 90000, "materials_per_mesh": 16}
HERE = all((model_packs.pack_folder(n) / p["check"]).is_file()
           for n, p in model_packs.PACKS.items())
needs_packs = pytest.mark.skipif(not HERE, reason="the free model packs are not in the cache")


needs_close = pytest.mark.skipif(
    not (HERE and importlib.util.find_spec("numpy") and importlib.util.find_spec("PIL")),
    reason="the close finish needs the model packs, Pillow and numpy")


def run(script, *args, cache=None):
    env = {**os.environ, **({"FORJIA_CACHE": str(cache)} if cache else {})}
    result = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args), "--json"],
                            capture_output=True, text=True, encoding="utf-8", timeout=180, env=env)
    return result.returncode, json.loads(result.stdout)


def document(path):
    data = path.read_bytes()
    return json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])


def tarball(files):
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w:gz") as tar:
        for name, body in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
    return raw.getvalue()


@pytest.fixture
def cache(tmp_path, monkeypatch):
    """A cache whose creature pack holds one animal, made by make_model.py, with plain colours."""
    monkeypatch.setenv("FORJIA_CACHE", str(tmp_path / "cache"))
    folder = model_packs.pack_folder("creatures") / "library/lowpoly"
    folder.mkdir(parents=True)
    (folder.parent / "index.json").write_text("{}", encoding="utf-8")
    source = tmp_path / "wolf.glb"
    assert make_model.main(["quadruped", "--height", "0.8", "--out", str(source)]) == 0
    data = source.read_bytes()
    size = struct.unpack("<I", data[12:16])[0]
    doc = json.loads(data[20:20 + size])
    doc["materials"] = [{"name": "Main", "pbrMetallicRoughness": {
        "baseColorFactor": [0.2, 0.15, 0.1, 1]}}]
    text = json.dumps(doc).encode()
    text += b" " * (-len(text) % 4)
    rest = data[20 + size:]
    (folder / "wolf.glb").write_bytes(
        struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(rest))
        + struct.pack("<II", len(text), 0x4E4F534A) + text + rest)
    return tmp_path / "cache"


# ---------------------------------------------------------------- packs

def test_a_changed_pack_is_refused(tmp_path):
    archive = tmp_path / "copy.tgz"
    archive.write_bytes(tarball({"package/assets/base.pack": b"other"}))
    code, data = run("model_packs.py", "humans", "--archive", archive, cache=tmp_path / "cache")
    assert code == 2 and "SHA-512" in data["summary"]
    assert not list((tmp_path / "cache").rglob("*.pack"))


def test_a_checked_copy_is_unpacked_once(tmp_path, monkeypatch):
    monkeypatch.setenv("FORJIA_CACHE", str(tmp_path / "cache"))
    body = tarball({"package/assets/base.pack": b"data", "package/readme.md": b"text"})
    archive = tmp_path / "copy.tgz"
    archive.write_bytes(body)
    monkeypatch.setitem(model_packs.PACKS["humans"], "sha512",
                        base64.b64encode(hashlib.sha512(body).digest()).decode())
    folder = model_packs.ensure("humans", str(archive))
    archive.unlink()
    assert model_packs.ensure("humans") == folder
    assert (folder / "assets/base.pack").read_bytes() == b"data"


@pytest.mark.parametrize("name", ["package/../../out.txt", "package/../out.txt"])
def test_a_pack_never_writes_outside_its_folder(tmp_path, name):
    folder = tmp_path / "in"
    folder.mkdir()
    with pytest.raises(model_math.InputError, match="unsafe path"):
        model_packs.unpack(tarball({name: b"x"}), folder)
    assert not list(tmp_path.rglob("out.txt"))


def test_no_network_is_a_clear_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("FORJIA_CACHE", str(tmp_path))

    def offline(*_, **__):
        raise OSError("no route")
    monkeypatch.setattr(model_packs.urllib.request, "urlopen", offline)
    assert model_packs.main(["creatures", "--json"]) == 2
    assert "make_model.py" in json.loads(capsys.readouterr().out)["summary"]


def test_compressed_buffers_decode():
    """Two real buffers; the digests are what the reference meshoptimizer decoder gives."""
    vertices = base64.b64decode("oAEAgMCAAwEAwEDA//0BAAAAQAEAAADA/gEAgAAAAQDAAAD9AAAAAAAAAAAAAAAAAA"
                                "AAAAAAAAAAAAAAAAAAAAAAAAAA/38AAA==")
    triangles = base64.b64decode(
        "4fAg8CDwEEAwABAAABDfMAjwIPAg8CDwIPAg8CDwIPAg8CDwIPAgEAD+IAAQ8CDwIPAg8CDwIPAgJAAAdodWZ3"
        "iphmWJaJgBaQAA")
    assert hashlib.sha256(model_packs.decode_vertices(vertices, 20, 8)).hexdigest() == \
        "5e2dc9612f6d1b9d716c0778b9a78bf680714738cb4ed4d15af65f860a4eaec0"
    order = struct.pack("<168H", *model_packs.decode_triangles(triangles, 168))
    assert hashlib.sha256(order).hexdigest() == \
        "9130a2ef68a938c74f5a2b99f94e579239e561ed2fae1d651330e84abcbf3b83"


# ---------------------------------------------------------------- creatures

def test_a_creature_is_resized_recoloured_and_animated(cache, tmp_path):
    out = tmp_path / "fang.glb"
    code, data = run("creature_model.py", "build", "wolf", "--out", out, "--height", 1.6,
                     "--colours", "Main=#ff0000", cache=cache)
    assert code == 0, data
    doc = document(out)
    assert "extensionsUsed" not in doc and doc["skins"][0]["joints"]
    assert {"idle", "walk", "run", "attack", "hit", "death"} <= {
        a["name"] for a in doc["animations"]}
    assert doc["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"][:3] == [1, 0, 0]
    rows = [doc["accessors"][p["attributes"]["POSITION"]] for p in doc["meshes"][0]["primitives"]]
    tall = max(r["max"][1] for r in rows) - min(r["min"][1] for r in rows)
    assert tall == pytest.approx(1.6, rel=0.1)
    assert gltf_problems(gltf.analyse(out), LIMITS) == []
    assert data["data"]["record"][0]["licence"] == "CC0-1.0"


def test_a_realistic_creature_has_fur(cache, tmp_path):
    out = tmp_path / "fang.glb"
    code, data = run("creature_model.py", "build", "wolf", "--out", out, "--finish", "realistic",
                     "--shells", 3, "--texture", 128, cache=cache)
    assert code == 0, data
    doc = document(out)
    fur, strands = doc["materials"][0], doc["materials"][-1]
    assert "normalTexture" in fur and strands["alphaMode"] == "MASK"
    counts = [doc["accessors"][p["indices"]]["count"] for p in doc["meshes"][0]["primitives"]]
    assert counts[-1] == 3 * counts[0]
    assert gltf_problems(gltf.analyse(out), LIMITS) == []


@pytest.mark.parametrize("extra, words", [
    (["cow"], "no creature"), (["../wolf"], "no creature"),
    (["wolf", "--colours", "Fur=#ffffff"], "Main"), (["wolf", "--colours", "Main=red"], "#rrggbb"),
    (["wolf", "--height", "0"], "metres"), (["wolf", "--clips", "dance"], "idle")])
def test_bad_creature_input_is_refused(cache, tmp_path, extra, words):
    code, data = run("creature_model.py", "build", *extra, "--out", tmp_path / "a.glb",
                     cache=cache)
    assert code == 2 and words in data["summary"] and not (tmp_path / "a.glb").exists()


def test_limits_and_dry_run_write_nothing(cache, tmp_path):
    out = tmp_path / "a.glb"
    code, _ = run("creature_model.py", "build", "wolf", "--out", out, "--max-triangles", 10,
                  cache=cache)
    assert code == 1 and not out.exists()
    code, data = run("creature_model.py", "build", "wolf", "--out", out, "--dry-run", cache=cache)
    assert code == 0 and not data["data"]["written"] and not out.exists()


# ---------------------------------------------------------------- clips

def test_a_clip_keeps_its_direction_on_another_skeleton(tmp_path):
    """An arm that hangs in the source and is held out in ours points the same way in the clip."""
    source = tmp_path / "man.glb"
    make_model.main(["humanoid", "--out", str(source)])
    player = model_skin.Player(model_packs.Glb(source))
    rig = model_mesh.Rig()
    for name, place, parent in (("hips", (0, 1, 0), None), ("arm", (0.2, 1.4, 0), "hips"),
                                ("fore", (0.5, 1.4, 0), "arm"), ("foot", (0.1, 0.1, 0), "hips")):
        rig.joint(name, place, parent)
    names = {n["name"]: i for i, n in enumerate(player.nodes)}
    clip = model_skin.retarget(player, "run", rig, {
        "hips": "hips", "arm": "upperarm_L", "foot": "foot_L"},
        {"arm": ("fore", "forearm_L")}, "hips", ["foot"])
    for k in (0, clip["keys"] // 2):
        pose = player.pose("run", clip["length"] * k / (clip["keys"] - 1))
        a, b = (pose[names[n]][12:15] for n in ("upperarm_L", "forearm_L"))
        want = model_math.norm(model_math.sub(b, a))
        whole = model_skin.model_clips.qmul(clip["rot"][rig["hips"]][k], clip["rot"][rig["arm"]][k])
        got = model_skin.model_clips.turn(whole, (1.0, 0.0, 0.0))
        assert math.dist(got, want) < 0.02


# ---------------------------------------------------------------- people

@needs_packs
@pytest.mark.parametrize("name", PEOPLE)
def test_every_person_recipe_is_a_valid_dressed_character(tmp_path, name):
    out = tmp_path / f"{name}.glb"
    code, data = run("human_model.py", "build", SKILL / f"assets/people/{name}.json", "--out", out,
                     "--texture", 128, "--finish", "plain")
    assert code == 0, data
    report, doc = gltf.analyse(out), document(out)
    assert gltf_problems(report, LIMITS) == []
    assert len(doc["skins"][0]["joints"]) == 54 and len(doc["animations"]) >= 5
    spec = json.loads((SKILL / f"assets/people/{name}.json").read_text(encoding="utf-8"))
    worn = {c["area"] for c in spec.get("covers", [])}
    assert spec.get("outfit") or worn & {"trousers", "shorts"}


@needs_packs
@pytest.mark.parametrize("age", [12, 30])
def test_a_person_with_no_clothes_gets_them(tmp_path, age):
    spec, out = tmp_path / "a.json", tmp_path / "a.glb"
    spec.write_text(json.dumps({"male": 0, "age": age}), encoding="utf-8")
    code, data = run("human_model.py", "build", spec, "--out", out, "--clips", "idle",
                     "--texture", 128, "--finish", "plain")
    assert code == 0, data
    names = " ".join(m["name"] for m in document(out)["materials"])
    assert "trousers" in names and "shirt" in names


@needs_packs
@pytest.mark.parametrize("spec, words", [
    ({"hair": "mullet"}, "bob01"), ({"shape": {"nose/none": 1}}, "nose"), ({"wings": 2}, "only"),
    ({"shape": {"nose/nose-hump": 9}}, "from -2 to 2"), ({"age": 4}, "age"),
    ({"age": 15, "shape": {"buttocks/buttocks-volume": 1}}, "adults"),
    ({"covers": [{"area": "shorts", "to": 0.01}]}, "0.25"),
    ({"covers": [{"area": "tail"}]}, "area"),
    ({"clips": ["dance"]}, "clip")])
def test_bad_person_specs_are_refused(tmp_path, spec, words):
    path = tmp_path / "a.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    code, data = run("human_model.py", "build", path, "--out", tmp_path / "a.glb",
                     "--finish", "plain")
    assert code == 2 and words in data["summary"] and not (tmp_path / "a.glb").exists()


@needs_close
def test_a_close_person_is_painted_shaded_and_blinks(tmp_path):
    out = tmp_path / "a.glb"
    spec = tmp_path / "a.json"  # an outfit with cloth, long hair, marks and an expression
    spec.write_text(json.dumps({
        "male": 0, "age": 34, "hair": "long01", "outfit": "wdg_mycenaean_tunic", "brows": False,
        "skin_marks": {"sockets": 1, "blood": 0.8}, "cloth": {"torn": 0.8, "loose": 1},
        "hair_style": {"veil": 0.4, "count": 750}, "faces": {"shout": {"mouth-open": 1}}}),
        encoding="utf-8")
    code, data = run("human_model.py", "build", spec, "--out", out,
                     "--clips", "idle", "--detail", 512)
    assert code == 0, data
    assert gltf_problems(gltf.analyse(out), LIMITS) == []
    doc = document(out)
    looks = {m["name"].split("_", 2)[2]: m for m in doc["materials"]}
    for name in ("face", "skin", "hair", "wdg_mycenaean_tunic"):
        assert "normalTexture" in looks[name] and "occlusionTexture" in looks[name], name
    body, face = doc["meshes"]
    assert face["extras"]["targetNames"] == ["blink", "talk", "shout"]
    assert all(len(p["targets"]) == 3 for p in face["primitives"])
    lids = doc["accessors"][face["primitives"][-1]["targets"][0]["POSITION"]]
    assert 0.002 < max(abs(v) for v in lids["min"] + lids["max"]) < 0.03  # metres a lid moves
    assert all("COLOR_0" in p["attributes"] for p in body["primitives"])


@needs_close
@pytest.mark.parametrize("spec, words", [
    ({"skin_marks": {"scars": 1}}, "sockets"), ({"cloth": {"torn": 9}}, "torn"),
    ({"hair_style": {"curl": 1}}, "length"), ({"faces": {"wink": 1}}, "wink"),
    ({"outfit": "male_casualsuit05", "outfit_colour": {"sleeve": "#fff"}}, "top")])
def test_bad_close_specs_are_refused(tmp_path, spec, words):
    path = tmp_path / "a.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    code, data = run("human_model.py", "build", path, "--out", tmp_path / "a.glb")
    assert code == 2 and words in data["summary"] and not (tmp_path / "a.glb").exists()


def test_without_its_libraries_the_close_finish_stops_and_says_how_to_run(monkeypatch):
    import model_close
    monkeypatch.setattr(model_close, "np", None)
    with pytest.raises(model_math.InputError, match="--with pillow --with numpy"):
        model_close.ready()


def test_the_joints_of_a_person_are_complete_without_the_command():
    joints = [name for name, _, _ in human_body.JOINTS]
    assert len(joints) == len(set(joints)) == 54
    assert all(parent is None or parent in joints for _, parent, _ in human_body.JOINTS)


def test_a_value_of_the_wrong_type_names_the_file_and_line_that_choked(tmp_path):
    spec = json.loads((SKILL / "assets/recipes/stone.json").read_text(encoding="utf-8"))
    spec["parts"][0]["paint"] = [{"axis": "q", "above": 0.5, "colour": "top"}]
    path = tmp_path / "stone.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    run = subprocess.run([sys.executable, str(SCRIPTS / "model_kit.py"), "build", str(path),
                          "--out", str(tmp_path / "stone.glb")], capture_output=True, text=True)
    assert run.returncode == 2, run.stderr
    assert re.search(r"\(line \d+ of kit_\w+\.py\)", run.stdout), run.stdout
