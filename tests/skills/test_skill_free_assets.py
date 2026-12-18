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
