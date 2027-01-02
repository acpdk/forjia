"""The ForjIA Engine backend: what it writes, what it refuses and what it puts back.

Cargo and the program of the game are replaced, because compiling the engine takes minutes. The last
test uses the real engine where FORJIA_TEST_ENGINE names a commit or a copy of it.
"""

import json
import os
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

from forjia.engines.forjia import backend, code, game, playing, project
from forjia.env.system import os_name
from forjia.envelope import EXIT_BAD_INPUT, EXIT_TOOL_MISSING, BadInput
from forjia.lean.logdigest import severity
from forjia.play.player import with_open_menu
from forjia.proc import ProcResult
from forjia.services.scan import scan
from forjia_games import contents, engine_files, fake_game, new_game

WALKER = "pub fn step(world: &mut World<State>, input: &Input<Rules>) {}\n"
FIXTURE = Path(__file__).parent / "fixtures" / "forjia_engine"
REAL_ENGINE = os.environ.get("FORJIA_TEST_ENGINE")
# Read before the tests get a home of their own.
RUST_FOLDERS = {"CARGO_HOME": os.environ.get("CARGO_HOME") or str(Path.home() / ".cargo"),
                "RUSTUP_HOME": os.environ.get("RUSTUP_HOME") or str(Path.home() / ".rustup")}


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


def mistake(place):
    return [{"path": place, "message": "is wrong", "fix": "Change it."}]


# ------------------------------------------------------------------ project


def test_create_keeps_existing_files(tmp_path, engine):
    target = tmp_path / "mine"
    (target / "src").mkdir(parents=True)
    (target / "src" / "lib.rs").write_text("// mine\n")
    (target / ".gitignore").write_text("mine\n")
    kept = project.write_project(target, "Mine", project.engine_source(str(engine)), engine)
    assert sorted(kept) == [".gitignore", "src/lib.rs"]
    assert (target / "src" / "lib.rs").read_text() == "// mine\n"
    assert (target / ".gitignore").read_text() == "mine\n"
    assert (target / "Cargo.lock").is_file()


def test_create_refuses_a_folder_with_a_manifest(tmp_path, forjia, fake):
    (tmp_path / "Cargo.toml").write_text("[package]\n")
    code_, _ = forjia("engine", "project.create", "--engine", "forjia", "--path", tmp_path)
    assert code_ == EXIT_BAD_INPUT
    assert (tmp_path / "Cargo.toml").read_text() == "[package]\n"


def test_create_without_cargo_writes_nothing(tmp_path, forjia, monkeypatch):
    target = tmp_path / "new"
    create = ("engine", "project.create", "--engine", "forjia", "--path", target)
    assert forjia(*create, "--dry-run")[0] == 0
    monkeypatch.setattr(game, "require", lambda *_: (_ for _ in ()).throw(
        game.ToolMissing("cargo", "install it", "")))
    assert forjia(*create)[0] == EXIT_TOOL_MISSING
    assert not target.exists()


def test_a_folder_too_long_for_windows_is_refused_before_anything_is_written(
        tmp_path, forjia, fake, monkeypatch):
    monkeypatch.setattr(game, "os_name", lambda: "windows")
    monkeypatch.setattr(backend, "cargo", lambda purpose: "cargo")
    monkeypatch.delenv("CARGO_TARGET_DIR", raising=False)
    target = tmp_path / ("a" * 90)
    exit_code, said = forjia("engine", "project.create", "--engine", "forjia", "--path", target)
    assert exit_code == EXIT_BAD_INPUT and "CARGO_TARGET_DIR" in said["summary"]
    assert not target.exists()


def test_create_2d_starts_with_a_flat_scene(tmp_path, forjia, fake, engine, monkeypatch):
    monkeypatch.setattr(backend, "cargo", lambda _: "cargo")
    target = tmp_path / "flat"
    exit_code, _ = forjia("engine", "project.create", "--engine", "forjia", "--path", target,
                          "--template", "2d", "--version", engine)
    assert exit_code == 0
    assert json.loads((target / "scenes" / "main.json").read_text())["physics"]["space"] == "2d"


@pytest.mark.parametrize(("name", "crate"), [
    ("Lantern Keeper", "lantern-keeper"), ("2048", "game-2048"), ("test", "game-test"),
    ("forja-cli", "game-forja-cli"), ("¡!", "game")])
def test_crate_name_is_one_that_cargo_takes(name, crate):
    assert project.crate_name(name) == crate


def test_version_is_a_commit_or_a_copy_of_the_engine(engine):
    assert project.engine_source(None).commit == project.ENGINE_COMMIT
    assert project.engine_source("a" * 40).commit == "a" * 40
    assert project.engine_source(str(engine)).folder == engine
    with pytest.raises(BadInput):
        project.engine_source("9.9.9")


def test_info_reads_the_project_without_cargo(op, fake, lantern):
    exit_code, said = op("project.info")
    assert exit_code == 0 and not fake.compiled and not fake.asked
    assert said["data"]["name"] == "lantern" and said["data"]["scenes"] == ["main"]


def test_another_rust_project_is_refused(op, lantern):
    (lantern / "Cargo.toml").write_text('[package]\nname = "tool"\n[dependencies]\nserde = "1"\n')
    assert op("scene.add", "--primitive", "box")[0] == EXIT_BAD_INPUT


# ------------------------------------------------------------------ scenes and files


@pytest.mark.parametrize("args", [
    ("scene.add", "--primitive", "box"), ("scene.add", "--primitive", "camera"),
    ("scene.create", "--name", "cave"), ("script.add", "--name", "walker", "--code", WALKER),
    ("input.map", "--actions", '{"jump": ["space"]}'), ("build",)])
def test_dry_run_changes_and_compiles_nothing(op, lantern, fake, args):
    before = contents(lantern)
    assert op(*args, "--dry-run")[0] == 0
    assert contents(lantern) == before and not fake.compiled


def test_add_writes_the_entity_and_refuses_its_name_twice(op, lantern):
    exit_code, _ = op("scene.add", "--primitive", "sphere", "--name", "ball",
                      "--position", "1,2,3")
    entities = json.loads((lantern / "scenes" / "main.json").read_text())["entities"]
    assert exit_code == 0
    assert [(e["id"], e["shape"], e["position"]) for e in entities] == [("ball", "ball", [1, 2, 3])]
    assert op("scene.add", "--primitive", "box", "--name", "ball")[0] == EXIT_BAD_INPUT


def test_what_the_engine_refuses_leaves_the_scene_as_it_was(op, lantern, fake):
    before = contents(lantern)
    fake.mistakes = mistake("entities[0].size")
    exit_code, _ = op("scene.add", "--primitive", "box")
    assert exit_code == 1 and contents(lantern) == before


def test_a_mistake_that_was_already_there_is_only_a_warning(op, lantern, fake):
    fake.mistakes = mistake("entities")
    exit_code, said = op("scene.add", "--primitive", "box")
    assert exit_code == 0 and "is wrong" in " ".join(said["warnings"])
    assert json.loads((lantern / "scenes" / "main.json").read_text())["entities"]


def test_a_model_is_imported_then_added_with_its_own_size(op, lantern, tmp_path):
    model = tmp_path / "crate.glb"
    model.write_bytes(struct.pack("<4sII", b"glTF", 2, 12))
    assert op("asset.import", "--file", model)[1]["data"]["asset"] == "scenes/models/crate.glb"
    _, said = op("scene.add", "--asset", "scenes/models/crate.glb")
    assert said["data"]["entity"]["size"] == [1, 2, 0.5]
    assert not list(lantern.rglob(".forjia-*.json"))


def test_an_asset_that_the_engine_refuses_is_not_kept(op, lantern, fake, tmp_path):
    model = tmp_path / "crate.glb"
    model.write_bytes(b"new")
    kept = lantern / "scenes" / "models" / "crate.glb"
    kept.parent.mkdir(parents=True)
    kept.write_bytes(b"old")
    fake.mistakes = mistake(f"models.{backend.PROBE}")
    exit_code, said = op("asset.import", "--file", model)
    assert exit_code == 1 and kept.read_bytes() == b"old"
    assert "scene.add" not in (said["next"] or "")


@pytest.mark.parametrize("args", [
    ("--file", "missing.glb"), ("--file", "model.fbx"),
    ("--file", "model.glb", "--dest", "assets"), ("--file", "model.glb", "--dest", "../out")])
def test_import_refuses_what_the_engine_would_not_find(op, args):
    for name in ("model.fbx", "model.glb"):
        Path(name).write_bytes(b"x")
    assert op("asset.import", *args)[0] == EXIT_BAD_INPUT


# ------------------------------------------------------------------ rules and controls


def test_a_script_that_does_not_compile_is_taken_away(op, lantern, fake):
    before = contents(lantern)
    fake.compile_errors = ["src/scripts/walker.rs:1: expected item"]
    exit_code, _ = op("script.add", "--name", "walker", "--code", WALKER)
    assert exit_code == 1 and contents(lantern) == before


def test_scripts_run_in_the_order_they_were_added(op, lantern):
    for name in ("walker", "door"):
        assert op("script.add", "--name", name, "--code", WALKER)[0] == 0
    assert op("script.add", "--name", "walker", "--code", WALKER)[0] == 0
    modules, steps = code.scripts_in((lantern / "src" / "scripts.rs").read_text())
    assert modules == ["door", "helper", "walker"] and steps == ["walker", "door"]


def test_a_missing_package_of_sdl_is_named():
    log = ("error: failed to run custom build command for `sdl3-sys`\n"
           "  Couldn't find dependency package for XSCRNSAVER\n")
    said = game.last_errors(ProcResult(["cargo"], 101, "", log))
    assert "did not find: XSCRNSAVER" in said[0]


def test_controls_become_rust_and_the_words_of_the_engine():
    bindings = code.merge_controls({"format": 1}, {
        "jump": ["space", "joy:a", "ESC"], "steer": {"axis": ["joy:ls-right"]}})
    assert bindings["actions"] == {"jump": ["key:space", "gamepad:a", "key:escape"]}
    assert bindings["axes"] == {"steer": [{"source": "gamepad:leftx"}]}
    source = code.controls_source(bindings)
    assert '("jump", Action::Jump),' in source and '("steer", Axis::Steer),' in source
    assert code.merge_controls(bindings, {"jump": None})["actions"] == {}


@pytest.mark.parametrize("wanted", [
    {"Jump": ["space"]}, {"jump": ["rocket:a"]}, {"jump": [""]}, {"jump": {"buttons": []}},
    {"steer": {"axis": ["joy:ls-left"]}}])
def test_bad_controls_are_refused(wanted):
    with pytest.raises(BadInput):
        code.merge_controls({}, wanted)


def test_two_controls_cannot_share_a_name_in_rust():
    with pytest.raises(BadInput):
        code.controls_source({"actions": {"move_1": [], "move1": []}})


# ------------------------------------------------------------------ play and pack


def test_run_also_plays_it_again_to_compare(op, fake):
    assert op("run", "--seconds", "2")[0] == 0
    assert [c for c in fake.commands() if c != "schema"] == ["run", "verify"]


def test_a_game_that_says_nothing_is_a_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(game, "run", lambda args, **_: game.ProcResult(args, 101, "", "panicked"))
    answer = game.ask(tmp_path, tmp_path / "program", ["run"], "run")
    assert not answer.ok and "panicked" in answer.summary
    assert "ERROR: " in Path(answer.data["log"]).read_text()


def test_missing_system_packages_are_named_first(tmp_path, monkeypatch):
    monkeypatch.setenv("CARGO_TARGET_DIR", "t")  # the folder of a test is too long for Windows
    monkeypatch.setattr(game, "cargo", lambda _: "cargo")
    said = "error: failed to run custom build command for `sdl3-sys v0.7.4+SDL-3.4.22`\n"
    monkeypatch.setattr(game, "run", lambda args, **_: game.ProcResult(args, 101, "", said))
    problems = game.compile_game(tmp_path).problems
    assert "install-linux-packages.sh" in problems[0] and "sdl3-sys" in problems[1]


def test_no_graphics_driver_is_a_missing_tool(tmp_path, monkeypatch):
    said = json.dumps({"ok": False, "summary": "no adapter"})
    monkeypatch.setattr(game, "run",
                        lambda args, **_: game.ProcResult(args, EXIT_TOOL_MISSING, said, ""))
    with pytest.raises(game.ToolMissing):
        game.ask(tmp_path, tmp_path / "program", ["capture"])


def test_build_packs_the_game_with_what_it_opens(op, lantern, fake):
    exit_code, said = op("build")
    folder = Path(said["data"]["folder"])
    assert exit_code == 0 and fake.compiled == [("build", True)]
    assert (folder / "arguments.txt").read_text().splitlines() == [
        "play", "scenes/main.json", "--bindings", "bindings.json"]
    assert (folder / "lantern.exe").read_bytes() == b"program"
    assert op("build")[0] == 0, "an earlier build is replaced"


def test_build_never_empties_a_folder_of_somebody(op, lantern, tmp_path, fake):
    photos = tmp_path / "photos"
    photos.mkdir()
    (photos / "one.png").write_bytes(b"photo")
    before = contents(lantern)
    for out in ("src", ".", "..", photos, "Cargo.toml"):
        assert op("build", "--out", out)[0] == EXIT_BAD_INPUT
    assert contents(lantern) == before and (photos / "one.png").is_file()


def test_build_for_another_computer_says_where_to_make_it(op):
    other = "windows" if os_name() != "windows" else "linux"
    assert op("build", "--platform", other)[0] == EXIT_BAD_INPUT
    assert op("build", "--platform", "switch")[0] == EXIT_BAD_INPUT
    for phone in ("android", "ios"):
        exit_code, said = op("build", "--platform", phone)
        assert exit_code == 1 and f"package_{phone}.py" in " ".join(said["data"]["steps"])


def test_run_checks_the_promises_of_the_game_when_it_has_them(op, lantern, fake):
    op("run")
    (lantern / "promises.json").write_text('{"format": 1, "promises": {}}')
    op("run")
    asked = [arguments for arguments in fake.asked if arguments[0] == "run"]
    assert ["--promises" in arguments for arguments in asked] == [False, True]


def test_run_looks_at_the_physics_and_plays_a_game_whose_engine_cannot(op, fake, monkeypatch):
    assert op("run")[0] == 0 and "--physics" in fake.asked[-2]

    def older(folder, program, arguments, label=None):
        if "--physics" in arguments:
            return game.Answer(False, "error: unexpected argument '--physics' found", code=2)
        return fake.ask(folder, program, arguments, label)

    monkeypatch.setattr(playing, "ask", older)
    assert op("run")[0] == 0 and fake.asked[-2][0] == "run"


def test_the_scan_skips_what_cargo_compiles(lantern):
    target = lantern / "target"
    (target / "debug").mkdir(parents=True)
    (target / "CACHEDIR.TAG").write_text("Signature: 8a477f597d28d172789f06886806bc55\n")
    (target / "debug" / "game").write_bytes(b"tsk_" + b"a" * 30)
    assert scan([str(lantern)]).ok
    (lantern / "notes.txt").write_bytes(b"tsk_" + b"a" * 30)
    assert not scan([str(lantern)]).ok


# ------------------------------------------------------------------ the real engine


# ------------------------------------------------------------------ the playing bot


ROUTE = {"level": "main", "start": "main", "goal": {"level.complete": True},
         "controls": {"move": ["left", "right", "up", "down"], "interact": "interact"}}


def play_route(forjia, tmp_path, project_folder, name, *args, **route):
    """Plays it with everything saved, in the folder `name`."""
    path = tmp_path / f"{name}.json"
    path.write_text(json.dumps({**ROUTE, **route}), encoding="utf-8")
    return forjia("play", "run", path, "--engine", "forjia", "--project", project_folder,
                  "--out", tmp_path / name, "--record", *args)


def test_the_bot_starts_the_game_with_its_sounds_and_the_size_of_the_route(
        tmp_path, forjia, lantern, fake):
    (lantern / "sounds.json").write_text("{}")
    options = {"resolution": "800x600", "steps": [{"go": [1, 0, 0]}]}
    code_, said = play_route(forjia, tmp_path, lantern, "dry", "--dry-run", **options)
    command = " ".join(said["data"]["command"])
    assert code_ == 0 and not fake.compiled
    assert "bot scenes/main.json --address 127.0.0.1:" in command
    for expected in ("--fps 60", "--sounds sounds.json", "--width 800 --height 600",
                     "--save-inputs"):
        assert expected in command
    code_, said = play_route(forjia, tmp_path, lantern, "none", "--dry-run",
                             **{**options, "start": "cave"})
    assert code_ == EXIT_BAD_INPUT and said["data"]["scenes"] == ["main"]


def test_the_bot_does_not_start_a_game_that_does_not_compile(tmp_path, forjia, lantern, fake):
    fake.compile_errors = ["src/lib.rs:3: a type is missing"]
    code_, said = play_route(forjia, tmp_path, lantern, "broken", steps=[{"go": [1, 0, 0]}])
    assert code_ == 1 and "src/lib.rs:3" in said["data"]["problems"][0]


def test_an_open_menu_of_the_engine_is_the_screen_that_the_bot_sees():
    playing_ = {"ui.screen": "gameplay", "game.state": "playing"}
    assert with_open_menu(playing_) == playing_
    seen = with_open_menu({**playing_, "menu.name": "pause", "menu.chosen": "go_on"})
    assert (seen["ui.screen"], seen["ui.focus"]) == ("pause", "go_on")


def test_there_is_no_bridge_to_copy(forjia, lantern):
    before = contents(lantern)
    exit_code, said = forjia("play", "bridge", "--engine", "forjia", "--project", lantern)
    assert exit_code == 0 and "State" in said["next"] and contents(lantern) == before


@pytest.mark.parametrize("line, level", [
    ('{"data":null,"next":null,"ok":false,"summary":"the bot holds `fly`"}', "error"),
    ("thread 'main' (7) panicked at src/scripts/walk.rs:3:5:", "error"),
    ('{"data":{},"next":null,"ok":true,"summary":"You won"}', None)])
def test_a_game_that_stopped_is_an_error_of_the_log(line, level):
    assert severity(line) == level


# ------------------------------------------------------------------ the real engine


STATE = """    pub status: Status,
    pub dialogue: Dialogue,
    pub talked: bool,
    pub has_key: bool,
}

/// `dialogue.open` tells the bot that somebody is talking.
#[derive(Clone, Debug, Default, Deserialize, Serialize)]
pub struct Dialogue {
    pub open: bool,
}"""
START = """State {
            status: Status::Playing,
            dialogue: Dialogue::default(),
            talked: false,
            has_key: false,
        }"""


@pytest.mark.skipif(not REAL_ENGINE or not shutil.which("cargo"),
                    reason="FORJIA_TEST_ENGINE does not name an engine")
def test_the_real_engine_compiles_plays_and_tests_a_new_game(tmp_path, forjia, monkeypatch):
    for variable, folder in RUST_FOLDERS.items():
        monkeypatch.setenv(variable, folder)
    target = tmp_path / "small"

    def op(name, *args):
        exit_code, said = forjia("engine", name, "--engine", "forjia", "--project", target, *args)
        if exit_code:  # pytest shortens long values, and CI keeps no files
            log = Path(said["data"].get("log") or target / "no.log")
            text = log.read_text(encoding="utf-8")[-4000:] if log.is_file() else "no log"
            pytest.fail(f"{name}: {json.dumps(said, indent=1)}\n{text}", pytrace=False)
        return said["data"]

    op("project.create", "--path", target, "--version", REAL_ENGINE)
    op("scene.create", "--name", "second")
    op("scene.add", "--primitive", "sphere", "--name", "ball", "--position", "0,3,0")
    op("input.map", "--actions",
       '{"jump": ["space", "joy:a", "joy:ls-up", "joy:rt"], "steer": {"axis": ["joy:ls-right"]}}')
    op("script.add", "--name", "helper", "--code", "pub const SPEED: f32 = 1.0;\n")
    assert op("run", "--seconds", "1")["tick"] == 120
    assert op("test")["passed"]
    exit_code, _ = forjia("engine", "script.add", "--engine", "forjia", "--project", target,
                          "--name", "broken", "--code", "pub fn step(")
    assert exit_code == 1 and not (target / "src" / "scripts" / "broken.rs").exists()

    # A level that a bot finishes with the controls of the player, and can lose.
    for name, tag, position in (("player", None, "-4,0.5,0"), ("guide", "npc", "0,0.5,-3"),
                                ("key", "item", "4,0.5,0"), ("door", "exit", "0,0.5,4"),
                                ("pit", None, "-8,0.5,0")):
        op("scene.add", "--primitive", "box", "--name", name, f"--position={position}")
        if tag:
            scene = json.loads((target / "scenes" / "main.json").read_text(encoding="utf-8"))
            scene["entities"][-1]["tags"] = [tag]
            (target / "scenes" / "main.json").write_text(json.dumps(scene), encoding="utf-8")
    op("input.map", "--actions", '{"left": ["a"], "right": ["d"], "up": ["w"], "down": ["s"], '
                                 '"interact": ["e"]}')
    rules = target / "src" / "lib.rs"
    text = rules.read_text(encoding="utf-8")
    for old, new in (("    pub status: Status,\n}", STATE),
                     ("State { status: Status::Playing }", START)):
        assert old in text
        text = text.replace(old, new)
    rules.write_text(text, encoding="utf-8")
    op("script.add", "--name", "walk", "--code-file", FIXTURE / "walk.rs")
    first = json.loads((target / "scenes" / "main.json").read_text(encoding="utf-8"))
    for name, scene in (("cave", first), ("main", {**first, "levels": ["cave"]})):
        (target / "scenes" / f"{name}.json").write_text(json.dumps(scene), encoding="utf-8")
    steps = [{"talk": "npc:guide"}, {"go": "item:key"}, {"expect": {"has_key": True}},
             {"go": "exit:door"}, {"wait": {"level.name": "cave"}}, {"go": "exit:door"}]
    exit_code, won = play_route(forjia, tmp_path, target, "win", steps=steps)
    assert exit_code == 0, won
    exit_code, lost = play_route(forjia, tmp_path, target, "lose", steps=[{"go": [-8, 0.5, 0]}])
    assert exit_code == 1 and lost["data"]["outcome"] == "lose"
    # What the bot pressed is a proof that needs no bot.
    shutil.copy(won["data"]["input_log"], target / "inputs" / "win.json")
    assert op("run", "--inputs", "inputs/win.json")["status"] == "won"
    assert Path(op("capture", "--inputs", "inputs/win.json")["png"]).is_file()
    (target / "promises.json").write_text(json.dumps({"format": 1, "promises": {
        "the_player_stays_near": {"entity": "player", "value": "position.0", "at_most": 100}}}))
    played = op("run", "--inputs", "inputs/win.json")
    assert played["promises"]["the_player_stays_near"]["checked"]
    assert played["physics"]["faults_total"] == len(played["physics"]["faults"])
    opened = op("play")
    assert opened["play"][-3:] == ["--orders", "--save-inputs", opened["inputs"]]
    assert Path(op("build")["artifact"]).is_file()
    if os_name() == "linux":
        # What the build says that is missing is what makes it work.
        exit_code, said = forjia("engine", "build", "--engine", "forjia", "--project", target,
                                 "--platform", "web")
        if exit_code == EXIT_TOOL_MISSING:
            needed = said["data"]["install"].split(": ", 1)[1]
            subprocess.run(needed, shell=True, cwd=target, check=True)
        assert Path(op("build", "--platform", "web")["artifact"]).is_file()
