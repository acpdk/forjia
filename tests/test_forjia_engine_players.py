"""What a final build of a ForjIA Engine game keeps from the players."""

from pathlib import Path

import pytest

from forjia.engines.forjia import packaging, playing
from forjia.envelope import EXIT_FAILED, EXIT_OK
from forjia.proc import ProcResult
from forjia_games import engine_files, fake_game, new_game


@pytest.fixture
def engine(tmp_path):
    return engine_files(tmp_path)


@pytest.fixture
def lantern(tmp_path, engine):
    return new_game(tmp_path, engine)


@pytest.fixture
def fake(tmp_path, monkeypatch):
    return fake_game(tmp_path, monkeypatch)


@pytest.fixture
def op(forjia, lantern, fake):
    return lambda name, *args: forjia("engine", name, "--engine", "forjia", "--project", lantern,
                                      *args)


def test_a_final_build_is_prepared_for_players_by_the_engine(op, lantern, engine, fake):
    exit_code, said = op("build")
    assert exit_code == 0 and "newer version" in said["warnings"][0]
    script = engine / packaging.PUBLISHED
    script.parent.mkdir()
    script.write_text("""import json, sys
from pathlib import Path
if sys.argv[1] == "options":
    print(json.dumps(["--config", "of " + Path(sys.argv[2]).name]))
else:
    (Path(sys.argv[2]) / "scenes" / "lava.wgsl").write_text("short")
""")
    (lantern / "scenes" / "lava.wgsl").write_text("// how it works")
    exit_code, said = op("build")
    folder = Path(said["data"]["folder"])
    assert exit_code == 0 and not said["warnings"], said
    assert fake.options == ("--config", "of lantern")
    assert (folder / "scenes" / "lava.wgsl").read_text() == "short"
    assert (lantern / "scenes" / "lava.wgsl").read_text() == "// how it works"
    op("build", "--configuration", "debug")
    assert fake.options == ()
    script.write_text("raise SystemExit('error: no engine')")
    exit_code, said = op("build")
    assert exit_code != 0 and "no engine" in said["summary"]


@pytest.mark.parametrize("options", ["--orders --save-inputs", "--ticks"])
def test_another_program_learns_how_to_open_the_game_for_a_person(op, lantern, fake, monkeypatch,
                                                                  options):
    (lantern / "sounds.json").write_text("{}")
    told = ProcResult(["play"], 0, options, "")
    monkeypatch.setattr(playing, "run", lambda *args, **more: told)
    exit_code, said = op("play")
    if "--orders" not in options:
        assert exit_code == EXIT_FAILED and "older" in said["summary"]
        assert not (lantern / ".forjia" / "plays").exists()
        return
    assert exit_code == EXIT_OK, said
    data = said["data"]
    files = ["scenes/main.json", "--bindings", "bindings.json", "--sounds", "sounds.json"]
    assert data["play"] == ["play", *files, "--orders", "--save-inputs", data["inputs"]]
    assert data["repeat"] == ["run", "scenes/main.json", "--inputs", data["inputs"]]
    assert (lantern / data["inputs"]).parent.is_dir() and Path(data["folder"]) == lantern
    assert fake.asked == [["check", *files]]
    fake.mistakes = [{"path": "bindings", "message": "no key", "fix": "Name one."}]
    exit_code, said = op("play")
    assert exit_code == EXIT_FAILED and said["data"]["problems"] == ["bindings: no key. Name one."]
