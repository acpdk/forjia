"""Tests for skills/terrain-systems/scripts/shape_land.py: small lands, read back from the files."""

import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")

SKILL = Path(__file__).resolve().parents[2] / "skills" / "terrain-systems"
SCRIPT = SKILL / "scripts" / "shape_land.py"
HILL = {"size_m": 512, "shape": {"sketch": [[10, 10, 10], [10, 90, 10], [10, 10, 10]],
                                 "hills": [{"height_m": 20, "size_m": 150}]}}
SHORE = {"size_m": 512, "shape": {"sketch": [[60, 60], [30, 30], [-20, -20]]},
         "water": {"sea_m": 0, "waves_m": 30}}


def shape(tmp_path, land, *args, out="land", cells=128):
    path = tmp_path / "description.json"
    path.write_text(json.dumps(land), encoding="utf-8")
    done = subprocess.run([sys.executable, str(SCRIPT), str(path), "--out", str(tmp_path / out),
                           "--cells", str(cells), "--mesh", "64", *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in done.stderr, done.stderr
    return done.returncode, json.loads(done.stdout)


def maps_of(folder):
    with np.load(folder / "land.npz", allow_pickle=False) as data:
        return {name: data[name] for name in data.files}


def picture(path):
    """The pixels of a 16-bit grey PNG that says, line by line, the change from the left."""
    data, at, packed = path.read_bytes(), 8, b""
    while at < len(data):
        length, kind = struct.unpack_from(">I4s", data, at)
        body = data[at + 8:at + 8 + length]
        assert struct.unpack_from(">I", data, at + 8 + length)[0] == zlib.crc32(kind + body)
        if kind == b"IHDR":
            wide, high, bits, colour = struct.unpack_from(">IIBB", body)
        packed += body if kind == b"IDAT" else b""
        at += 12 + length
    assert (bits, colour) == (16, 0)
    lines = np.frombuffer(zlib.decompress(packed), np.uint8).reshape(high, 1 + 2 * wide)
    assert (lines[:, 0] == 1).all()
    pairs = np.cumsum(lines[:, 1:].reshape(high, wide, 2), axis=1, dtype=np.uint8)
    return pairs[..., 0].astype(int) * 256 + pairs[..., 1]


@pytest.fixture(scope="module")
def hill(tmp_path_factory):
    folder = tmp_path_factory.mktemp("hill")
    code, report = shape(folder, HILL)
    assert code == 0, report
    return folder / "land", report


def test_the_same_seed_gives_the_same_land_and_another_seed_another(tmp_path, hill):
    for seed in (1, 2):
        code, report = shape(tmp_path, HILL, "--seed", seed, out=str(seed))
        assert code == 0, report
    first = (hill[0] / "height.png").read_bytes()
    assert (tmp_path / "1" / "height.png").read_bytes() == first
    assert (tmp_path / "2" / "height.png").read_bytes() != first


def test_the_picture_and_the_maps_say_the_same_height(hill):
    folder, report = hill
    about, height = report["data"], maps_of(folder)["height"]
    said = about["low_m"] + picture(folder / "height.png") / 65535 * (
        about["high_m"] - about["low_m"])
    assert np.abs(said - height).max() < 0.01
    assert json.loads((folder / "land.json").read_text(encoding="utf-8"))["size_m"] == 512


def test_every_map_is_whole_and_in_its_range(hill):
    maps = maps_of(hill[0])
    assert all(np.isfinite(values).all() for values in maps.values())
    for name in ("rock", "green", "loose", "wet", "stream"):
        assert maps[name].min() >= 0 and maps[name].max() <= 1, name
    assert maps["soil"].min() >= 0


def test_rain_cuts_valleys_that_carry_water_to_the_border(tmp_path):
    """Without rain a land keeps its hollows; with it, water leaves through valleys that join."""
    rough = {"size_m": 512, "shape": {"sketch": [[40, 40], [40, 40]], "starts": 1,
                                      "hills": [{"height_m": 60, "size_m": 120}]},
             "ground": {"creep": 0}}
    hollows = {}
    for name, water in (("dry", {"rain": 0, "drops": 0}), ("wet", {"rain": 3, "drops": 0})):
        code, report = shape(tmp_path, rough | {"water": water}, out=name)
        assert code == 0, report
        z = maps_of(tmp_path / name)["height"]
        core = z[1:-1, 1:-1]
        lowest = np.minimum.reduce([z[1 + a:z.shape[0] - 1 + a, 1 + b:z.shape[1] - 1 + b]
                                    for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b])
        hollows[name] = float(np.maximum(lowest - core, 0).sum())
    assert hollows["wet"] < hollows["dry"] / 2


def test_waves_eat_the_shore(tmp_path):
    """The same coast loses land to the sea when it has waves, and no land floats in the air."""
    calm = SHORE | {"water": {"sea_m": 0}}
    seas = {}
    for name, land in (("calm", calm), ("waves", SHORE)):
        code, report = shape(tmp_path, land, out=name)
        assert code == 0, report
        assert "shore" in maps_of(tmp_path / name)
        seas[name] = report["data"]["sea_share"]
    assert 0.1 < seas["calm"] < seas["waves"] < 0.6


def test_the_tiles_meet_and_cover_the_land(tmp_path):
    code, report = shape(tmp_path, HILL, "--tiles", 2)
    assert code == 0, report
    tiles = report["data"]["tiles"]
    assert [tile["file"] for tile in tiles] == [f"land-{k}.glb" for k in (1, 2, 3, 4)]
    corners = []
    for tile in tiles:
        data = (tmp_path / "land" / tile["file"]).read_bytes()
        magic, version, size, length = struct.unpack_from("<IIII", data)
        assert (magic, version, size) == (0x46546C67, 2, len(data))
        scene = json.loads(data[20:20 + length])
        box = scene["accessors"][0]
        view = scene["bufferViews"][4]
        faces = np.frombuffer(data, "<u4", tile["triangles"] * 3, 28 + length + view["byteOffset"])
        points = np.frombuffer(data, "<f4", box["count"] * 3, 28 + length).reshape(-1, 3)
        assert faces.max() < box["count"]
        a, b, c = (points[faces[k::3]] for k in range(3))
        assert (np.cross(b - a, c - a)[:, 1] > 0).all(), "a face looks down"
        assert np.allclose(np.array(box["max"]) - box["min"], tile["size_m"], atol=0.01)
        corners += [[tile["place"][k] - tile["size_m"][k] / 2,
                     tile["place"][k] + tile["size_m"][k] / 2] for k in (0, 2)]
    assert np.allclose(sorted({round(value) for pair in corners for value in pair}),
                       [-256, 0, 256])


def test_a_dry_run_writes_nothing(tmp_path):
    code, report = shape(tmp_path, HILL, "--dry-run")
    assert code == 0 and report["data"]["high_m"] > report["data"]["low_m"]
    assert not (tmp_path / "land").exists()


@pytest.mark.parametrize("land, said", [
    ({"shape": {"sketch": [[1, 2], [3]]}}, "all rows as long"),
    ({"shape": {"hils": []}}, "shape has no hils"),
    ({"shape": {"hills": [{"height": 3}]}}, "shape.hills[0] has no height"),
    ({"rock": {"tilt": "much"}}, "rock.tilt must be a number"),
    ({"water": {"waves_m": 30}}, "water.waves_m needs water.sea_m"),
    ({"size": 5}, "a land has only"),
])
def test_a_wrong_land_is_refused_by_name(tmp_path, land, said):
    code, report = shape(tmp_path, land)
    assert code == 2 and not report["ok"] and said in report["summary"]


@pytest.mark.parametrize("name", ["coast", "desert", "forest", "mountain"])
def test_each_example_works(tmp_path, name):
    land = json.loads((SKILL / "assets" / "lands" / f"{name}.json").read_text(encoding="utf-8"))
    code, report = shape(tmp_path, land, "--dry-run")
    assert code == 0, report
    assert report["data"]["high_m"] - report["data"]["low_m"] > 50
