"""Tests for skills/free-assets/scripts/fetch_free_assets.py with a fake network."""

import csv
import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/free-assets/scripts/fetch_free_assets.py"


def load():
    spec = importlib.util.spec_from_file_location("fetch_free_assets", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def opener_for(routes: dict):
    calls = []

    def opener(url: str) -> bytes:
        calls.append(url)
        for prefix, body in routes.items():
            if url.startswith(prefix):
                return body if isinstance(body, bytes) else json.dumps(body).encode()
        raise OSError(f"no route for {url}")
    opener.calls = calls
    return opener


POLYHAVEN_ASSETS = {
    "rock_wall": {"name": "Rock Wall", "type": 1, "tags": ["stone", "wall"],
                  "categories": ["rock"], "authors": {"Rob": "All"}, "download_count": 5},
    "red_brick": {"name": "Red Brick", "type": 1, "tags": ["brick", "wall"],
                  "categories": ["man made"], "authors": {"Ann": "All"}, "download_count": 9},
}
POLYHAVEN_FILES = {
    "Diffuse": {"2k": {"png": {"url": "https://dl.polyhaven.org/rock_wall_diff_2k.png"}}},
    "Rough": {"2k": {"png": {"url": "https://dl.polyhaven.org/rock_wall_rough_2k.png"}}},
    "blend": {"2k": {"blend": {"url": "https://dl.polyhaven.org/rock_wall_2k.blend"}}},
}


def test_polyhaven_search_matches_every_word_and_sorts_by_downloads(capsys):
    module = load()
    opener = opener_for({"https://api.polyhaven.com/assets": POLYHAVEN_ASSETS})
    assert module.main(["search", "polyhaven", "wall", "--type", "textures"], opener) == 0
    report = json.loads(capsys.readouterr().out)
    assert [hit["id"] for hit in report["data"]["results"]] == ["red_brick", "rock_wall"]
    assert all(hit["licence"] == "CC0-1.0" for hit in report["data"]["results"])


def test_only_cc0_results_reach_the_ledger(tmp_path, capsys, monkeypatch):
    module = load()
    ledger = tmp_path / "docs" / "assets.csv"
    opener = opener_for({
        "https://api.polyhaven.com/info/rock_wall": {"name": "Rock Wall", "type": 1,
                                                     "authors": {"Rob": "All"}},
        "https://api.polyhaven.com/files/rock_wall": POLYHAVEN_FILES,
        "https://dl.polyhaven.org/": b"\x89PNG fake",
    })
    code = module.main(["get", "polyhaven", "rock_wall", "--out", str(tmp_path / "art"),
                        "--ledger", str(ledger)], opener)
    assert code == 0, capsys.readouterr().out
    saved = sorted(p.name for p in (tmp_path / "art" / "polyhaven-rock_wall").iterdir())
    assert saved == ["rock_wall_diff_2k.png", "rock_wall_rough_2k.png"]
    rows = list(csv.DictReader(ledger.open(encoding="utf-8")))
    assert len(rows) == 1
    assert rows[0]["source"] == "external" and rows[0]["licence"] == "CC0-1.0"
    assert rows[0]["author"] == "Rob" and rows[0]["url"] == "https://polyhaven.com/a/rock_wall"
    # fetching again does not add a second row
    module.main(["get", "polyhaven", "rock_wall", "--out", str(tmp_path / "art"),
                 "--ledger", str(ledger)], opener)
    assert len(list(csv.DictReader(ledger.open(encoding="utf-8")))) == 1

    capsys.readouterr()
    monkeypatch.setenv("FREESOUND_API_KEY", "test-key")
    not_cc0 = opener_for({"https://freesound.org/apiv2/sounds/42/": {
        "id": 42, "name": "boom.wav", "username": "x",
        "license": "http://creativecommons.org/licenses/by/4.0/",
        "previews": {"preview-hq-mp3": "https://cdn.freesound.org/42.mp3"}}})
    assert module.main(["get", "freesound", "42", "--out", str(tmp_path / "sfx"),
                        "--ledger", str(ledger)], not_cc0) == 1
    assert "not CC0" in json.loads(capsys.readouterr().out)["summary"]
    assert not (tmp_path / "sfx").exists()
    assert len(list(csv.DictReader(ledger.open(encoding="utf-8")))) == 1


def test_freesound_without_key_says_so(capsys, monkeypatch):
    module = load()
    monkeypatch.delenv("FREESOUND_API_KEY", raising=False)
    opener = opener_for({})
    assert module.main(["search", "freesound", "coin"], opener) == 3
    assert "FREESOUND_API_KEY" in json.loads(capsys.readouterr().out)["summary"]
    assert opener.calls == []


def test_freesound_search_asks_for_cc0_only(capsys, monkeypatch):
    module = load()
    monkeypatch.setenv("FREESOUND_API_KEY", "test-key")
    opener = opener_for({"https://freesound.org/apiv2/search/": {"results": [
        {"id": 7, "name": "coin.wav", "username": "a", "duration": 0.4}]}})
    assert module.main(["search", "freesound", "coin"], opener) == 0
    assert "Creative+Commons+0" in opener.calls[0]
    assert json.loads(capsys.readouterr().out)["data"]["results"][0]["id"] == "7"


def test_files_cannot_escape_the_asset_folder(tmp_path, capsys):
    module = load()
    opener = opener_for({
        "https://api.polyhaven.com/info/chair": {"name": "Chair", "type": 2},
        "https://api.polyhaven.com/files/chair": {"gltf": {"2k": {"gltf": {
            "url": "https://dl.polyhaven.org/chair.gltf",
            "include": {"../../evil.bin": {"url": "https://dl.polyhaven.org/evil.bin"}}}}}},
        "https://dl.polyhaven.org/": b"x",
    })
    assert module.main(["get", "polyhaven", "chair", "--out", str(tmp_path / "art"),
                        "--ledger", str(tmp_path / "a.csv")], opener) == 1
    assert "outside" in json.loads(capsys.readouterr().out)["summary"]
    assert not (tmp_path / "evil.bin").exists()
    assert not (tmp_path / "art").exists()
    assert not (tmp_path / "a.csv").exists()


def test_dry_run_downloads_nothing(tmp_path, capsys):
    module = load()
    opener = opener_for({
        "https://api.polyhaven.com/info/rock_wall": {"name": "Rock Wall", "type": 1},
        "https://api.polyhaven.com/files/rock_wall": POLYHAVEN_FILES,
    })
    assert module.main(["get", "polyhaven", "rock_wall", "--out", str(tmp_path / "art"),
                        "--dry-run"], opener) == 0
    assert not any(url.startswith("https://dl.") for url in opener.calls)
    assert not (tmp_path / "art").exists()


REGISTRY = "https://raw.githubusercontent.com/ToxSam/open-source-3d-assets/main/data"
REGISTRY_PROJECTS = [
    {"id": "pm-park", "name": "Park", "creator_id": "Studio A", "license": "CC0",
     "is_public": True, "github_url": "https://github.com/example/park",
     "asset_data_file": "assets/pm-park.json"},
    {"id": "x-paid", "name": "Paid", "creator_id": "Studio B", "license": "CC-BY-NC",
     "is_public": True, "asset_data_file": "assets/x-paid.json"},
]
REGISTRY_PARK = [
    {"id": "park-001", "name": "Bench_01", "description": "3D model", "format": "GLB",
     "is_public": True, "is_draft": False,
     "model_file_url": "https://raw.githubusercontent.com/example/park/Bench_01.glb",
     "metadata": {"attributes": [{"trait_type": "Type", "value": "Bench"}]}},
    {"id": "park-002", "name": "Lamp_01", "description": "3D model", "format": "GLB",
     "is_public": True, "is_draft": True,
     "model_file_url": "https://raw.githubusercontent.com/example/park/Lamp_01.glb"},
]
REGISTRY_PAID = [
    {"id": "paid-001", "name": "Bench_NC", "description": "bench", "format": "GLB",
     "is_public": True, "model_file_url": "https://example.com/bench.glb"},
]


def registry_opener():
    return opener_for({
        f"{REGISTRY}/projects.json": REGISTRY_PROJECTS,
        f"{REGISTRY}/assets/pm-park.json": REGISTRY_PARK,
        f"{REGISTRY}/assets/x-paid.json": REGISTRY_PAID,
        "https://raw.githubusercontent.com/example/park/": b"glTF fake",
    })


def test_registry_search_offers_only_public_cc0_glb_models(capsys):
    module = load()
    opener = registry_opener()
    assert module.main(["search", "registry", "bench"], opener) == 0
    hits = json.loads(capsys.readouterr().out)["data"]["results"]
    assert [hit["id"] for hit in hits] == ["park-001"]
    assert hits[0]["licence"] == "CC0-1.0" and hits[0]["authors"] == ["Studio A"]
    assert not any("x-paid" in url for url in opener.calls)


def test_registry_get_saves_the_glb_and_the_ledger_row(tmp_path, capsys):
    module = load()
    ledger = tmp_path / "assets.csv"
    code = module.main(["get", "registry", "park-001", "--out", str(tmp_path / "art"),
                        "--ledger", str(ledger)], registry_opener())
    assert code == 0, capsys.readouterr().out
    assert (tmp_path / "art" / "registry-park-001" / "Bench_01.glb").read_bytes() == b"glTF fake"
    row = next(csv.DictReader(ledger.open(encoding="utf-8")))
    assert row["type"] == "mesh" and row["licence"] == "CC0-1.0"
    assert row["author"] == "Studio A" and row["url"] == "https://github.com/example/park"
    capsys.readouterr()
    assert module.main(["get", "registry", "paid-001", "--out", str(tmp_path / "art"),
                        "--ledger", str(ledger)], registry_opener()) == 1
    assert "no CC0 asset" in json.loads(capsys.readouterr().out)["summary"]


def test_ledger_rows_pass_the_asset_list_check(tmp_path, capsys):
    import subprocess
    import sys
    module = load()
    ledger = tmp_path / "assets.csv"
    assert module.main(["get", "registry", "park-001", "--out", str(tmp_path / "art"),
                        "--ledger", str(ledger)], registry_opener()) == 0
    checker = SCRIPT.parents[2] / "asset-production-plan/scripts/check_asset_list.py"
    done = subprocess.run([sys.executable, str(checker), str(ledger), "--commercial"],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    assert module.LEDGER_TYPE["sound"] == "sfx"
