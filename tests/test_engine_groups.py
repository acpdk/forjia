"""Skills of engines other than ForjIA Engine stay out of the agent's list until someone asks."""

import json
from pathlib import Path

import pytest

from conftest import write_skill
from forjia.install import manifest
from forjia.skills import engine_groups

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def source(isolated_home, tmp_path):
    (isolated_home / ".codex").mkdir()
    folder = tmp_path / "src-skills"
    for name in ("level-design", "engine-forjia", "engine-optimization", "engine-godot",
                 "godot-physics", "unity-physics", "threejs-physics"):
        write_skill(folder, name)
    return folder


def installed(home):
    return {p.name for p in (home / ".agents" / "skills").iterdir()}


ALWAYS = {"level-design", "engine-forjia", "engine-optimization"}


def install(forjia, source, *flags):
    code, envelope = forjia("install", "--agents", "codex", "--source", source, "--no-mcp",
                            *flags)
    assert code == 0, envelope
    return envelope


def test_install_lists_other_engines_only_when_asked(isolated_home, source, forjia):
    envelope = install(forjia, source)
    assert installed(isolated_home) == ALWAYS
    assert envelope["data"]["on_demand"] == 4 and "--engines" in envelope["summary"]
    block = (isolated_home / ".codex" / "AGENTS.md").read_text()
    assert f"{source.as_posix()}/<name>/SKILL.md" in block
    install(forjia, source, "--engines", "godot")
    assert installed(isolated_home) == ALWAYS | {"engine-godot", "godot-physics"}
    install(forjia, source, "--engines", "none")
    assert installed(isolated_home) == ALWAYS


def test_an_update_removes_unasked_engines_and_keeps_the_chosen(isolated_home, source, forjia):
    install(forjia, source, "--engines", "all")
    # An install made before engines were optional has no `engine` on its entries.
    manifest.write([{k: v for k, v in e.items() if k != "engine" or v == "unity"}
                    for e in manifest.read()])
    install(forjia, source)
    assert installed(isolated_home) == ALWAYS | {"unity-physics"}
    forjia("uninstall")
    assert installed(isolated_home) == set()


def test_unknown_engine_is_bad_input(source, forjia):
    code, envelope = forjia("install", "--agents", "codex", "--source", source, "--engines",
                            "gamemaker")
    assert code == 2 and "gamemaker" in envelope["summary"]


def test_skills_list_counts_other_engines_until_game_yaml_names_one(source, forjia, tmp_path,
                                                                    monkeypatch):
    game = tmp_path / "game"
    game.mkdir()
    monkeypatch.chdir(game)

    def names(*flags):
        _, envelope = forjia("skills", "list", "--dir", source, *flags)
        return {s["name"] for s in envelope["data"]["skills"]}, envelope["data"]["on_demand"]

    assert names() == (ALWAYS, {"godot": 2, "threejs": 1, "unity": 1})
    assert names("--engines", "unity")[0] == ALWAYS | {"unity-physics"}
    (game / "game.yaml").write_text("engine:\n  name: godot\n", encoding="utf-8")
    assert names() == (ALWAYS | {"engine-godot", "godot-physics"}, {"threejs": 1, "unity": 1})


def test_a_hidden_skill_can_still_be_found_and_read(source, forjia):
    code, envelope = forjia("skills", "path", "godot-physics", "--dir", source)
    assert code == 0 and Path(envelope["data"]["file"]).is_file()
    assert forjia("skills", "path", "../secret", "--dir", source)[0] == 2


def test_the_plugin_lists_the_same_skills_as_install():
    """A marketplace entry whose source is the root loads only the skills it names
    (https://code.claude.com/docs/en/plugins-reference)."""
    entry = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())["plugins"][0]
    wanted = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")
                    if engine_groups.listed(p.parent.name, ()))
    assert entry["source"] == "./"
    assert entry["skills"] == [f"./skills/{name}" for name in wanted]
