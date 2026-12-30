"""Tests for skills/vegetation-foliage/scripts/place_plants.py, on a made-up land."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")

SKILLS = Path(__file__).resolve().parents[2] / "skills"
SKILL = SKILLS / "vegetation-foliage"
SCRIPT = SKILL / "scripts" / "place_plants.py"
SIZE, CELLS = 200, 100
TREE = {"name": "tree", "height_m": 12, "crown_radius_m": 3, "water": 0.5, "water_range": 2}


@pytest.fixture
def land(tmp_path):
    """Dry in the west and wet in the east, a cliff in the north and a stream in the middle."""
    flat = np.zeros((CELLS, CELLS), np.float32)
    maps = {name: flat.copy() for name in ("slope", "stream", "rock", "loose")}
    maps |= {"height": flat + 5, "sun": flat + 1,
             "wet": np.tile(np.linspace(0, 1, CELLS, dtype=np.float32), (CELLS, 1))}
    maps["slope"][:20] = 3
    maps["stream"][:, 48:52] = 1
    folder = tmp_path / "land"
    folder.mkdir()
    np.savez(folder / "land.npz", size_m=np.float32(SIZE), **maps)
    return folder


def place(land, species, *args, out="plants.json"):
    path = land.parent / "species.json"
    path.write_text(json.dumps({"species": species}), encoding="utf-8")
    done = subprocess.run([sys.executable, str(SCRIPT), str(path), "--land", str(land), "--out",
                           str(land.parent / out), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in done.stderr, done.stderr
    return done.returncode, json.loads(done.stdout)


def placed(land, name="plants.json"):
    return json.loads((land.parent / name).read_text(encoding="utf-8"))


def test_the_same_seed_gives_the_same_plants_and_another_seed_others(land):
    for name, seed in (("a.json", 1), ("b.json", 1), ("c.json", 2)):
        code, report = place(land, [TREE], "--seed", seed, out=name)
        assert code == 0 and report["data"]["written"] > 50, report
    assert placed(land, "a.json") == placed(land, "b.json") != placed(land, "c.json")


def test_no_plant_on_a_cliff_or_in_a_stream(land):
    assert place(land, [TREE])[0] == 0
    for plant in placed(land):
        x, y, z = plant["place"]
        assert z > -62 and not -3.9 < x < 3.9
        assert y == 5 and 0 <= plant["turn"] <= 360 and 0 < plant["scale"] < 1.2


def test_each_species_keeps_to_its_water(land):
    kinds = [TREE | {"name": "dry", "water": 0.1, "water_range": 0.2},
             TREE | {"name": "wet", "water": 0.9, "water_range": 0.2}]
    assert place(land, kinds)[0] == 0
    middle = {name: np.mean([p["place"][0] for p in placed(land) if p["species"] == name])
              for name in ("dry", "wet")}
    assert middle["dry"] < -40 and middle["wet"] > 40


def test_a_plant_that_needs_light_does_not_live_under_the_trees(land):
    """Alone, the bush fills the land; with trees, one that bears no shade loses more."""
    bush = {"name": "bush", "height_m": 1, "crown_radius_m": 1, "water_range": 2}
    left = {}
    for shade in (0, 1):
        code, report = place(land, [TREE, bush | {"shade": shade}], "--dry-run")
        assert code == 0
        left[shade] = report["data"]["species"]["bush"]
    assert left[0] < left[1] / 2


def test_most_keeps_the_biggest_and_says_so(land):
    place(land, [TREE], out="all.json")
    code, report = place(land, [TREE], "--most", 20, out="few.json")
    assert code == 0 and "left out" in report["warnings"][0]
    few = [plant["scale"] for plant in placed(land, "few.json")]
    every = [plant["scale"] for plant in placed(land, "all.json")]
    assert len(few) == 20 and np.mean(few) > np.mean(every)


def test_area_and_models(land):
    code, _ = place(land, [TREE | {"models": ["a.glb", "b.glb"]}], "--area=20,20,80,80")
    assert code == 0
    plants = placed(land)
    assert {plant["model"] for plant in plants} == {"a.glb", "b.glb"}
    assert all(20 <= plant["place"][k] <= 80 for plant in plants for k in (0, 2))


@pytest.mark.parametrize("species, said", [
    ([{"name": "tree", "height_m": 3}], "tree needs crown_radius_m"),
    ([TREE | {"watter": 1}], "tree has no watter"),
    ([TREE | {"shade": 3}], "tree.shade must be a number from 0 to 1"),
    ([TREE, TREE], "the same name"),
    ([], "1 to 24"),
])
def test_wrong_species_are_refused_by_name(land, species, said):
    code, report = place(land, species)
    assert code == 2 and said in report["summary"]


def test_a_folder_without_a_land_is_refused(tmp_path):
    (tmp_path / "land").mkdir()
    code, report = place(tmp_path / "land", [TREE])
    assert code == 2 and "shape_land.py" in report["summary"]


def test_it_reads_what_shape_land_writes(tmp_path):
    land = tmp_path / "land"
    done = subprocess.run([sys.executable, str(SKILLS / "terrain-systems/scripts/shape_land.py"),
                           str(SKILLS / "terrain-systems/assets/lands/coast.json"), "--out",
                           str(land), "--cells", "128", "--mesh", "0"], capture_output=True,
                          text=True, encoding="utf-8")
    assert done.returncode == 0, done.stdout
    kinds = json.loads((SKILL / "assets/plants/coast.json").read_text(encoding="utf-8"))
    code, report = place(land, kinds["species"])
    assert code == 0 and all(report["data"]["species"].values()), report
    assert min(plant["place"][1] for plant in placed(land)) > 0   # none in the sea
