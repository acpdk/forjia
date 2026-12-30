"""New scenes of a game of ForjIA Engine are in the format that its engine reads."""

import json

import pytest

from forjia.engines.forjia import backend
from forjia_games import SCENE, engine_files, fake_game, new_game


def format_of(game, name):
    return json.loads((game / "scenes" / f"{name}.json").read_text())["format"]


@pytest.mark.parametrize(("there", "expected"), [(1, 1), (2, 2), (None, 2)])
def test_a_new_scene_has_the_format_of_the_scenes_of_the_game(
        tmp_path, forjia, monkeypatch, there, expected):
    fake_game(tmp_path, monkeypatch)
    game = new_game(tmp_path, engine_files(tmp_path))
    main = game / "scenes" / "main.json"
    if there:
        main.write_text(json.dumps({**SCENE, "format": there}))
    else:
        main.unlink()
    exit_code, said = forjia("engine", "scene.create", "--engine", "forjia", "--project", game,
                             "--name", "cave")
    assert exit_code == 0, said
    assert format_of(game, "cave") == expected


def test_a_flat_project_has_the_format_of_its_engine(tmp_path, forjia, monkeypatch):
    fake_game(tmp_path, monkeypatch)
    monkeypatch.setattr(backend, "cargo", lambda _: "cargo")
    engine = engine_files(tmp_path)
    (engine / "games" / "starter" / "scenes" / "main.json").write_text(
        json.dumps({**SCENE, "format": 1}))
    exit_code, said = forjia("engine", "project.create", "--engine", "forjia", "--path",
                             tmp_path / "flat", "--template", "2d", "--version", engine)
    assert exit_code == 0, said
    assert format_of(tmp_path / "flat", "main") == 1
