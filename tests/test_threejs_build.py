"""Building a three.js game: for the web, the desktop and phones."""

import json
import subprocess
from pathlib import Path

import pytest

from forjia.engines.threejs import files, packaging, scenes, vite
from forjia.envelope import EXIT_BAD_INPUT, EXIT_TOOL_MISSING
from forjia.proc import ProcResult
from threejs_games import engine, needs_node, scene


@pytest.fixture
def game(tmp_path):
    project = tmp_path / "lantern"
    scenes.write_template(project, "Lantern Keeper", "0.187.0")
    return project


def test_build_refuses_consoles_and_needs_packages(game, forjia):
    code, envelope = engine(forjia, game, "build", "--platform", "switch")
    assert code == EXIT_BAD_INPUT and "Consoles" in envelope["summary"]
    code, envelope = engine(forjia, game, "build")
    assert code == EXIT_TOOL_MISSING
    assert "bun install" in json.dumps(envelope)


@pytest.mark.parametrize(("platform", "tool"), [("windows", "Electron"), ("linux", "Electron"),
                                                ("macos", "Electron"), ("android", "Capacitor"),
                                                ("ios", "Capacitor")])
def test_a_platform_dry_run_names_its_wrapper_and_writes_nothing(game, forjia, platform, tool):
    before = sorted(game.rglob("*"))
    code, envelope = engine(forjia, game, "build", "--platform", platform, "--dry-run")
    assert code == 0 and tool in envelope["summary"]
    assert sorted(game.rglob("*")) == before


class FakeBun:
    """Stands in for Bun: records each call and makes what the real command would write."""

    def __init__(self, project, fail=None):
        self.project, self.fail, self.calls = project, fail, []

    def __call__(self, args, timeout=0, cwd=None):
        command = " ".join(args[1:])
        self.calls.append(command)
        if self.fail and self.fail in command:
            return ProcResult(args, 1, "\x1b[31m[fatal]\x1b[39m needs NodeJS >=24\n", "")
        if "electron-builder --" in command:
            app = self.project / "release" / "linux-unpacked"
            app.mkdir(parents=True)
            (app / "game").write_text("app")
        if "cap add" in command:
            (self.project / args[-1]).mkdir()
        return ProcResult(args, 0, "", "")


def pack(monkeypatch, project, platform, fail=None):
    bun = FakeBun(project, fail)
    monkeypatch.setattr(packaging, "run", bun)
    return packaging.package(project, platform, "bun", lambda label, text: label), bun


def test_a_desktop_build_wraps_dist_and_keeps_the_persons_files(game, monkeypatch):
    (game / "desktop").mkdir()
    (game / "desktop" / "main.cjs").write_text("// mine")
    envelope, bun = pack(monkeypatch, game, "linux")
    assert envelope.ok and envelope.data["artifact"].endswith("linux-unpacked")
    assert "electron@~" in bun.calls[0] and "electron-builder --linux" in bun.calls[1]
    config = json.loads((game / "electron-builder.json").read_text())
    assert config["appId"] == "com.example.lanternkeeper"
    assert (game / "desktop" / "main.cjs").read_text() == "// mine"


def test_a_phone_build_leaves_a_native_project_and_the_steps_to_compile(game, monkeypatch):
    envelope, bun = pack(monkeypatch, game, "android")
    assert not envelope.ok and "gradlew" in " ".join(envelope.data["steps"])
    assert [c.split("--no-install ")[-1] for c in bun.calls[1:]] == [
        "cap add android", "cap sync android"]
    assert json.loads((game / "capacitor.config.json").read_text())["webDir"] == "dist"


def test_a_failed_wrapper_says_why(game, monkeypatch):
    envelope, _ = pack(monkeypatch, game, "android", fail="cap add")
    assert not envelope.ok and "needs NodeJS >=24" in envelope.summary
    assert "\x1b" not in envelope.summary


@pytest.mark.parametrize("out", ["src", "public", "src/scenes", ".", "..", "tools", "MINE"])
def test_a_build_never_empties_a_folder_that_is_not_a_build(game, forjia, tmp_path, out):
    # Vite empties its output folder first: `--out src` deleted the game.
    mine = tmp_path / "mine"
    mine.mkdir()
    (mine / "thesis.txt").write_text("years of work", encoding="utf-8")
    for extra in ([], ["--dry-run"]):
        code, envelope = engine(forjia, game, "build", "--out", mine if out == "MINE" else out,
                                *extra)
        assert code == EXIT_BAD_INPUT and "empties its output folder" in envelope["summary"]
    assert (mine / "thesis.txt").is_file() and (game / "src/main.js").is_file()


def test_a_build_replaces_an_earlier_build_or_an_empty_folder(game, forjia, tmp_path):
    old, empty = tmp_path / "old", tmp_path / "empty"
    (old / "assets").mkdir(parents=True)
    (old / "index.html").write_text("<html>", encoding="utf-8")
    empty.mkdir()
    (game / "dist").mkdir()
    (game / "dist" / "notes.txt").write_text("x", encoding="utf-8")
    for out in (old, empty, tmp_path / "new", "dist", "builds/web"):
        code, _ = engine(forjia, game, "build", "--out", out, "--dry-run")
        assert code == 0, out


@needs_node
def test_the_code_of_the_game_is_built_into_one_file(game):
    """The runtime can load every script by name: ungrouped, each was a file and a request."""
    inside = ["src/scripts/hero.js", "src/core/player.js", "src/forjia-tools/x.js"]
    outside = ["src/main.js", "src/forjia/runtime.js", "tools/bot/forjia_bot.js",
               "node_modules/three/src/Three.js", "src/scenes/main.json"]
    code = """
const { default: config } = await import(process.argv[1]);
const { groups } = config.build.rolldownOptions.output.codeSplitting;
const names = process.argv.slice(2).map((id) => groups.find((g) => g.test(id))?.name ?? null);
console.log(JSON.stringify(names));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", code, (game / "vite.config.js").as_uri(),
         *[(game.resolve() / f).as_posix() for f in inside + outside]],
        capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    names = json.loads(result.stdout)
    assert len(set(names[:3])) == 1 and names[0]
    assert names[3:] == [None] * len(outside)


@needs_node
def test_a_build_holds_only_the_scripts_a_scene_names(game):
    """A page that shows work in progress was built into the game: its top-level await that never
    ended left the whole build black, with no error."""
    for file in ("scripts/hero.js", "core/player.js", "core/greybox.js", "look/preview.js"):
        out = game / "src" / file
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("export default () => {};\n", encoding="utf-8")
    main = scene(game)
    main["nodes"][0]["script"], main["scripts"] = "hero", ["core/player"]
    files.write_json(game / "src/scenes/main.json", main)
    files.write_json(game / "src/scenes/test/greybox.json",
                     {**main, "scripts": ["core/greybox"]})
    code = """
const { default: config } = await import(process.argv[1]);
const [src, ...asked] = process.argv.slice(2);
const kept = {};
for (const release of ['', '1']) {
  process.env.VITE_RELEASE = release;
  const plugin = config.plugins.find((p) => p.name === 'forjia-only-named');
  plugin.buildStart();
  const from = (who) => asked.filter((f) => plugin.resolveId(`../${f}`, `${src}/${who}`) === null);
  kept[release || 'debug'] = from('forjia/runtime.js');
  kept.imported = from('core/player.js');
}
console.log(JSON.stringify(kept));
"""
    asked = ["scripts/hero.js", "core/player.js", "scenes/main.json", "input-map.json",
             "core/greybox.js", "scenes/test/greybox.json", "look/preview.js"]
    done = subprocess.run(["node", "--input-type=module", "-e", code,
                           (game / "vite.config.js").as_uri(), (game / "src").as_posix(), *asked],
                          capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    kept = json.loads(done.stdout)
    assert kept["debug"] == asked[:6] and kept["1"] == asked[:4]
    assert kept["imported"] == asked  # what a module of the game imports is always built


@needs_node
def test_a_broken_json_of_the_game_is_named_by_the_build(game):
    (game / "src/look").mkdir()
    (game / "src/look/colours.json").write_text('{"sky": }', encoding="utf-8")
    code = "const { named } = await import(process.argv[1]); named(process.argv[2], false);"
    done = subprocess.run(["node", "--input-type=module", "-e", code,
                           (game / "vite.config.js").as_uri(), f"{(game / 'src').as_posix()}/"],
                          capture_output=True, text=True, check=False)
    assert done.returncode and "src/look/colours.json is not valid JSON" in done.stderr


def test_the_tests_of_the_runs_own_folder_are_not_the_games(game):
    assert "'.forjia/**'" in (game / "vite.config.js").read_text(encoding="utf-8")


@pytest.mark.parametrize("configuration, bot_kept, warns", [
    ("release", True, True), ("release", False, False), ("debug", True, False)])
def test_a_release_build_says_when_it_still_holds_the_bot(game, forjia, monkeypatch,
                                                         configuration, bot_kept, warns):
    tool = game.joinpath(*vite.VITE)
    tool.parent.mkdir(parents=True)
    tool.touch()
    asked = {}

    def fake_vite(args, timeout=0, cwd=None, env=None):
        asked.update(env or {})
        out = Path(args[args.index("--outDir") + 1])
        (out / "assets").mkdir(parents=True)
        (out / "index.html").touch()
        (out / "assets/hooks.js").write_text(
            "window.forjia_bot={}" if bot_kept else "", encoding="utf-8")
        return ProcResult(args, 0, "", "")

    monkeypatch.setattr(vite, "run", fake_vite)
    code, envelope = engine(forjia, game, "build", "--configuration", configuration)
    assert code == 0, envelope
    assert (asked.get("VITE_RELEASE") == "1") is (configuration == "release")
    assert any("hooks.js" in w for w in envelope["warnings"]) is warns


@pytest.mark.parametrize(("base", "warns"), [("/", True), ("./", False)])
def test_a_web_game_that_does_not_use_the_template_is_built_too(tmp_path, forjia, monkeypatch,
                                                              base, warns):
    (tmp_path / "package.json").write_text('{"devDependencies": {"vite": "*"}}', encoding="utf-8")
    code, envelope = engine(forjia, tmp_path, "build")
    assert code == EXIT_TOOL_MISSING and "bun install" in json.dumps(envelope)
    tool = tmp_path.joinpath(*vite.VITE)
    tool.parent.mkdir(parents=True)
    tool.touch()

    def fake_vite(args, timeout=0, cwd=None, env=None):
        out = Path(args[args.index("--outDir") + 1])
        out.mkdir()
        (out / "index.html").write_text(f'<script src="{base}assets/a.js"></script>',
                                        encoding="utf-8")
        return ProcResult(args, 0, "", "")

    monkeypatch.setattr(vite, "run", fake_vite)
    code, envelope = engine(forjia, tmp_path, "build")
    assert code == 0, envelope
    assert any("base: './'" in w for w in envelope["warnings"]) is warns
    code, envelope = engine(forjia, tmp_path, "run")  # the template's browser driver
    assert code == EXIT_BAD_INPUT and "runtime.js" in envelope["summary"]


def test_a_project_without_vite_is_told_so_and_not_to_install_it_again(tmp_path, forjia):
    (tmp_path / "package.json").write_text("{}", encoding="utf-8")
    code, envelope = engine(forjia, tmp_path, "build")
    assert code == EXIT_BAD_INPUT and "does not use vite" in envelope["summary"]
