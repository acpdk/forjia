"""What the tests of ForjIA Engine share: an engine, a game of it, and a Cargo that compiles
nothing."""

import json
from pathlib import Path

from forjia.engines.forjia import backend, code, game, packaging, playing, project

SCENE = {"format": 2, "camera": {"position": [0, 4, 10], "target": [0, 1, 0]}, "entities": []}


class FakeGame:
    """Answers for Cargo and for the program of the game, and keeps what it was asked."""

    def __init__(self, program: Path):
        self.program, self.asked, self.compiled = program, [], []
        self.compile_errors, self.mistakes, self.options = [], [], ()

    def compile(self, folder, command="build", release=False, options=()):
        self.compiled.append((command, release))
        self.options = options
        return game.Compiled(list(self.compile_errors), [], "a.log",
                             None if self.compile_errors else self.program)

    def ask(self, folder, program, arguments, label=None):
        self.asked.append(arguments)
        data = {"diagnostics": self.mistakes} if self.mistakes else {
            "models": {backend.PROBE: {"size": [1, 2, 0.5]}}, "ticks_per_second": 120}
        return game.Answer(not self.mistakes, "played", data)

    def commands(self):
        return [arguments[0] for arguments in self.asked]


def fake_game(tmp_path, monkeypatch):
    program = tmp_path / "program.exe"
    program.write_bytes(b"program")
    found = FakeGame(program)
    monkeypatch.setenv("CARGO_TARGET_DIR", "t")  # the folders of the tests are long on Windows
    for module in (backend, game, packaging):
        monkeypatch.setattr(module, "compile_game", found.compile)
    for module in (backend, playing, packaging):
        monkeypatch.setattr(module, "ask", found.ask)
    return found


def engine_files(tmp_path):
    """A folder with the files that project.create takes from the engine."""
    folder = tmp_path / "engine"
    files = {"crates/forja-cli/Cargo.toml": "", "rust-toolchain.toml": "[toolchain]\n",
             "clippy.toml": "", "Cargo.lock": "version = 4\n",
             "games/starter/Cargo.toml": "[package]\n", "games/starter/src/lib.rs": "// rules\n",
             "games/starter/src/scripts.rs": code.with_script("", "helper", ""),
             "games/starter/bindings.json": '{"format": 1, "actions": {}, "axes": {}}',
             "games/starter/scenes/main.json": json.dumps(SCENE)}
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return folder


def new_game(tmp_path, engine):
    target = tmp_path / "lantern"
    project.write_project(target, "Lantern", project.engine_source(str(engine)), engine)
    return target


def contents(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes()
            for path in folder.rglob("*") if path.is_file()}
