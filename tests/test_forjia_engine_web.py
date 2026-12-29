"""Packing a ForjIA Engine game for browsers. The real engine does it in test_forjia_engine.py."""

import json
from pathlib import Path

import pytest

from forjia.engines.forjia import game, web
from forjia.envelope import EXIT_BAD_INPUT
from forjia_games import contents, engine_files, fake_game, new_game


@pytest.fixture
def fake(tmp_path, monkeypatch):
    return fake_game(tmp_path, monkeypatch)


@pytest.fixture
def engine(tmp_path):
    return engine_files(tmp_path)


@pytest.fixture
def lantern(tmp_path, engine):
    return new_game(tmp_path, engine)


@pytest.fixture
def op(forjia, lantern, fake):
    return lambda name, *args: forjia("engine", name, "--engine", "forjia", "--project", lantern,
                                      *args)


@pytest.fixture
def packer(engine, monkeypatch):
    """The engine's script for browsers, which copies the whole project, and its tools."""
    script = engine / web.PACKER
    script.parent.mkdir()
    script.write_text("""import json, shutil, sys
from pathlib import Path
game, out = Path(sys.argv[1]), Path(sys.argv[3])
shutil.copytree(game, out / "files")
(out / "files" / "arguments.txt").write_text("\\n".join(sys.argv[sys.argv.index("--") + 1:]))
(out / "files.json").write_text("[]")
(out / "index.html").write_text("<html>")
""")
    monkeypatch.setattr(web, "_tools", lambda folder: {})
    monkeypatch.setattr(web, "_open", lambda *_: ([], []))


def test_a_build_for_browsers_publishes_only_what_the_game_reads(op, lantern, fake, packer):
    (lantern / "docs").mkdir()
    (lantern / "docs" / "story.md").write_text("the ending")
    (lantern / "notes.txt").write_text("private")
    for _ in range(2):  # an earlier build is replaced, and never packed inside the new one
        exit_code, said = op("build", "--platform", "web")
        assert exit_code == 0, said
    folder = Path(said["data"]["folder"])
    listed = json.loads((folder / "files.json").read_text())
    assert listed == ["arguments.txt", "bindings.json", "scenes/main.json"]
    assert sorted(contents(folder / "files")) == listed
    assert (folder / "files" / "arguments.txt").read_text().split() == [
        "play", "scenes/main.json", "--bindings", "bindings.json"]


def test_a_build_for_browsers_never_empties_a_folder_of_somebody(op, tmp_path, fake, packer):
    photos = tmp_path / "photos"
    photos.mkdir()
    (photos / "one.png").write_bytes(b"photo")
    assert op("build", "--platform", "web", "--out", photos)[0] == EXIT_BAD_INPUT
    assert (photos / "one.png").is_file()


def test_an_engine_without_browsers_is_said(op, fake):
    exit_code, said = op("build", "--platform", "web")
    assert exit_code == EXIT_BAD_INPUT and "newer version" in said["summary"]


def test_what_a_build_for_browsers_needs_is_named_with_its_version(lantern, monkeypatch):
    (lantern / "Cargo.lock").write_text(
        'version = 4\n[[package]]\nname = "wasm-bindgen"\nversion = "0.2.130"\n')
    monkeypatch.setattr(web, "cargo", lambda _: "/none/cargo")
    monkeypatch.setattr(web.shutil, "which", lambda *_, **__: None)
    monkeypatch.setattr(web, "run", lambda args, **_: game.ProcResult(args, 0, "/none/lib\n", ""))
    with pytest.raises(game.ToolMissing) as missing:
        web._tools(lantern)
    said = missing.value.data["install"]
    assert f"rustup target add {web.TARGET}" in said and "--version 0.2.130" in said
