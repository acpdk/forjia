"""Install into a fake HOME for two agents, then uninstall and compare with the start."""

import json
import os
import shutil
from pathlib import Path

import pytest

from conftest import CODEX_CONFIG
from forjia.install import instructions, manifest


def snapshot(home):
    """Files and links (not folders), ignoring forjia's own state and backups."""
    return {str(p.relative_to(home)): "link" if p.is_symlink() else p.read_text()
            for p in sorted(home.rglob("*")) if (p.is_file() or p.is_symlink())
            and ".forjia" not in p.parts and not p.name.endswith(".bak")}


def test_install_and_uninstall_restore_state(agents_home, forjia):
    home, source = agents_home
    before = snapshot(home)
    code, envelope = forjia("install", "--agents", "codex,gemini-cli", "--source", source)
    assert code == 0, envelope
    assert (home / ".agents" / "skills" / "alpha" / "SKILL.md").is_file()
    assert (home / ".gemini" / "skills" / "beta" / "SKILL.md").is_file()
    codex = (home / ".codex" / "config.toml").read_text()
    # Codex ends a tool at 60 seconds, and compiling a game or recording one takes minutes.
    assert "[mcp_servers.forjia]" in codex and "tool_timeout_sec = 3600" in codex
    settings = json.loads((home / ".gemini" / "settings.json").read_text())
    assert settings["theme"] == "Dark"
    assert set(settings["mcpServers"]) == {"other", "forjia"}
    assert (home / ".gemini" / "settings.json.bak").is_file()
    assert "gamedev-start" in (home / ".codex" / "AGENTS.md").read_text()
    kinds = sorted(e["kind"] for e in manifest.read())
    assert kinds == ["flow-hooks"] * 2 + ["instructions", "mcp-json", "mcp-toml"] + ["skill"] * 4
    stop = settings["hooks"]["AfterAgent"][0]["hooks"][0]
    assert stop["command"].endswith("flow hook --agent gemini-cli --event AfterAgent")
    codex_hooks = json.loads((home / ".codex" / "hooks.json").read_text())
    assert set(codex_hooks["hooks"]) == {"Stop", "PreToolUse", "UserPromptSubmit",
                                         "SessionStart", "SubagentStop"}
    assert "trust" in " ".join(envelope["warnings"])

    code, envelope = forjia("install", "--agents", "codex,gemini-cli", "--source", source)
    assert code == 0  # idempotent
    assert envelope["data"]["agents"]["codex"]["skills"] == {"present": 2}

    code, envelope = forjia("uninstall")
    assert code == 0, envelope
    assert manifest.read() == []
    assert snapshot(home) == before
    assert (home / ".codex" / "config.toml").read_text() == CODEX_CONFIG
    assert not any((home / ".agents" / "skills").iterdir())


def test_foreign_skill_folder_is_never_replaced(agents_home, forjia):
    home, source = agents_home
    foreign = home / ".agents" / "skills" / "alpha"
    foreign.mkdir(parents=True)
    (foreign / "SKILL.md").write_text("mine")
    code, envelope = forjia("install", "--agents", "codex", "--source", source, "--no-mcp")
    assert code == 0
    assert (foreign / "SKILL.md").read_text() == "mine"
    assert any("not installed by forjia" in w for w in envelope["warnings"])
    forjia("uninstall")
    assert (foreign / "SKILL.md").read_text() == "mine"


def test_copy_mode_and_dry_run(agents_home, forjia):
    home, source = agents_home
    code, _ = forjia("install", "--agents", "codex", "--source", source, "--dry-run")
    assert code == 0
    assert not (home / ".agents" / "skills").exists()
    assert manifest.read() == []
    code, _ = forjia("install", "--agents", "codex", "--source", source, "--copy", "--no-mcp")
    assert code == 0
    copied = home / ".agents" / "skills" / "alpha"
    assert copied.is_dir() and not os.path.islink(copied)
    forjia("uninstall")
    assert not copied.exists()


def test_unverified_agent_warns_and_project_scope(agents_home, forjia, tmp_path):
    _, source = agents_home
    project = tmp_path / "game"
    project.mkdir()
    code, envelope = forjia("install", "--agents", "cursor", "--scope", "project",
                         "--project-dir", project, "--source", source)
    assert code == 0
    assert any("unverified" in w for w in envelope["warnings"])
    assert (project / ".cursor" / "skills" / "alpha").exists()
    assert "forjia" in json.loads((project / ".cursor" / "mcp.json").read_text())["mcpServers"]
    forjia("uninstall")
    assert not (project / ".cursor" / "mcp.json").exists()


def test_unknown_agent_is_bad_input(forjia):
    code, envelope = forjia("install", "--agents", "notepad", "--dry-run")
    assert code == 2
    assert "known" in envelope["data"]


def test_project_uninstall_keeps_user_scope_mcp(agents_home, forjia):
    home, source = agents_home
    code, _ = forjia("install", "--agents", "codex", "--source", source)
    assert code == 0
    code, envelope = forjia("uninstall", "--scope", "project")
    assert code == 0, envelope
    assert envelope["data"]["removed"] == []
    assert "[mcp_servers.forjia]" in (home / ".codex" / "config.toml").read_text()


def test_preexisting_link_is_not_owned(agents_home, forjia):
    home, source = agents_home
    dest = home / ".agents" / "skills"
    dest.mkdir(parents=True)
    os.symlink(source / "alpha", dest / "alpha", target_is_directory=True)
    code, _ = forjia("install", "--agents", "codex", "--source", source, "--no-mcp")
    assert code == 0
    forjia("uninstall")
    assert (dest / "alpha").is_symlink()
    assert not (dest / "beta").exists()


def test_damaged_manifest_is_bad_input(forjia):
    path = manifest.manifest_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json")
    code, envelope = forjia("uninstall")
    assert code == 2
    assert "damaged" in envelope["summary"]


USER_NOTES = "# My rules\n\nAlways answer briefly.\n"


def test_instructions_block_is_added_refreshed_and_removed(agents_home, forjia):
    home, source = agents_home
    claude_md = home / ".claude" / "CLAUDE.md"
    claude_md.parent.mkdir()
    claude_md.write_text(USER_NOTES, encoding="utf-8")
    for _ in range(2):  # the second install refreshes the block instead of adding another
        code, envelope = forjia("install", "--agents", "claude-code", "--source", source,
                                "--no-mcp")
        assert code == 0, envelope
    text = claude_md.read_text()
    assert text.startswith(USER_NOTES)
    assert text.count(instructions.START) == 1 and text.count(instructions.END) == 1
    assert "gamedev-start" in text and "gamedev-router" in text
    assert (home / ".claude" / "skills").as_posix() in text
    code, envelope = forjia("uninstall")
    assert code == 0, envelope
    assert claude_md.read_text() == USER_NOTES


def test_opencode_gets_the_block_and_never_hides_the_persons_claude_rules(agents_home, forjia):
    home, source = agents_home
    agents_md = home / ".config" / "opencode" / "AGENTS.md"
    args = ("--source", source, "--no-mcp", "--no-hooks")
    assert forjia("install", "--agents", "opencode", *args)[0] == 0
    assert "game-<role>" in agents_md.read_text()
    forjia("uninstall")
    assert not agents_md.exists()
    # OpenCode reads CLAUDE.md only while AGENTS.md does not exist.
    claude_md = home / ".claude" / "CLAUDE.md"
    claude_md.parent.mkdir(exist_ok=True)
    claude_md.write_text(USER_NOTES, encoding="utf-8")
    code, envelope = forjia("install", "--agents", "opencode", *args)
    assert code == 0 and any("would hide your rules" in w for w in envelope["warnings"])
    assert not agents_md.exists() and claude_md.read_text() == USER_NOTES
    code, envelope = forjia("install", "--agents", "claude-code,opencode", *args)
    assert code == 0 and not any("would hide" in w for w in envelope["warnings"])
    assert not agents_md.exists() and instructions.START in claude_md.read_text()


def test_no_instructions_flag_and_codex_override_warning(agents_home, forjia):
    home, source = agents_home
    code, _ = forjia("install", "--agents", "codex", "--source", source, "--no-mcp",
                     "--no-instructions")
    assert code == 0
    assert not (home / ".codex" / "AGENTS.md").exists()
    (home / ".codex" / "AGENTS.override.md").write_text("mine")
    code, envelope = forjia("install", "--agents", "codex", "--source", source, "--no-mcp")
    assert code == 0
    assert any("AGENTS.override.md" in w for w in envelope["warnings"])
    forjia("uninstall")
    assert not (home / ".codex" / "AGENTS.md").exists()
    assert (home / ".codex" / "AGENTS.override.md").read_text() == "mine"


def test_edited_copy_survives_uninstall_and_reinstall(agents_home, forjia):
    home, source = agents_home
    code, _ = forjia("install", "--agents", "codex", "--source", source, "--copy", "--no-mcp")
    assert code == 0
    alpha = home / ".agents" / "skills" / "alpha"
    beta = home / ".agents" / "skills" / "beta"
    assert all(e.get("hash") for e in manifest.read() if e["kind"] == "skill")
    (alpha / "SKILL.md").write_text("my notes", encoding="utf-8")
    (alpha / "extra.md").write_text("added by me", encoding="utf-8")

    code, envelope = forjia("install", "--agents", "codex", "--source", source, "--copy",
                            "--no-mcp")
    assert code == 0
    assert envelope["data"]["agents"]["codex"]["skills"].get("kept-edited") == 1
    assert (alpha / "SKILL.md").read_text() == "my notes"

    code, envelope = forjia("uninstall", "--dry-run")
    assert envelope["data"]["kept_edited"] == [str(alpha)]
    assert beta.is_dir()
    code, envelope = forjia("uninstall")
    assert code == 0, envelope
    assert envelope["data"]["kept_edited"] == [str(alpha)]
    assert (alpha / "extra.md").read_text() == "added by me"
    assert not beta.exists()
    assert manifest.read() == []


def test_copy_without_hash_is_compared_with_its_source(agents_home, forjia):
    home, source = agents_home
    forjia("install", "--agents", "codex", "--source", source, "--copy", "--no-mcp")
    entries = [{k: v for k, v in e.items() if k != "hash"} for e in manifest.read()]
    manifest.write(entries)  # an install made before hashes were recorded
    alpha = home / ".agents" / "skills" / "alpha"
    (alpha / "SKILL.md").write_text("my notes", encoding="utf-8")
    forjia("uninstall")
    assert (alpha / "SKILL.md").read_text() == "my notes"
    assert not (home / ".agents" / "skills" / "beta").exists()


def test_copy_fallback_and_empty_folder_edit_are_kept(agents_home, forjia, monkeypatch):
    home, source = agents_home

    def no_symlinks(*args, **kwargs):
        raise OSError("symlinks disabled")

    monkeypatch.setattr(os, "symlink", no_symlinks)
    code, envelope = forjia("install", "--agents", "codex", "--source", source, "--no-mcp")
    assert code == 0 and any("Symlinks are not available" in w for w in envelope["warnings"])
    assert all(e["mode"] == "copy" and e.get("hash") for e in manifest.read()
               if e["kind"] == "skill")
    alpha = home / ".agents" / "skills" / "alpha"
    (alpha / "notes").mkdir()  # only an empty folder added: still an edit
    code, envelope = forjia("uninstall")
    assert envelope["data"]["kept_edited"] == [str(alpha)]
    assert (alpha / "notes").is_dir()
    assert not (home / ".agents" / "skills" / "beta").exists()


def test_owned_skill_replaced_by_a_file_is_not_reported_refreshed(agents_home, forjia):
    home, source = agents_home
    forjia("install", "--agents", "codex", "--source", source, "--no-mcp")
    alpha = home / ".agents" / "skills" / "alpha"
    alpha.unlink()
    alpha.write_text("mine", encoding="utf-8")
    code, envelope = forjia("install", "--agents", "codex", "--source", source, "--no-mcp")
    assert code == 0
    assert envelope["data"]["agents"]["codex"]["skills"].get("skipped") == 1
    assert alpha.read_text() == "mine"


@pytest.mark.parametrize("flags", [(), ("--copy",)], ids=["link", "copy"])
def test_a_skill_removed_from_the_source_leaves_the_agents(agents_home, forjia, flags):
    home, source = agents_home
    args = ("install", "--agents", "codex", "--source", source, "--no-mcp", *flags)
    forjia(*args)
    root = home / ".agents" / "skills"
    shutil.rmtree(source / "beta")
    forjia(*args, "--dry-run")
    assert os.path.lexists(root / "beta")
    code, envelope = forjia(*args)
    assert code == 0
    assert envelope["data"]["agents"]["codex"]["skills"]["retired"] == 1
    assert not os.path.lexists(root / "beta") and (root / "alpha").exists()
    assert [Path(e["path"]).name for e in manifest.read() if e["kind"] == "skill"] == ["alpha"]


def test_an_edited_copy_or_foreign_link_of_a_removed_skill_stays(agents_home, forjia, tmp_path):
    home, source = agents_home
    args = ("install", "--agents", "codex", "--source", source, "--no-mcp", "--copy")
    forjia(*args)
    root = home / ".agents" / "skills"
    (root / "beta" / "SKILL.md").write_text("mine")
    shutil.rmtree(source / "beta")
    _, envelope = forjia(*args)
    assert (root / "beta" / "SKILL.md").read_text() == "mine"
    assert any("no longer installed by ForjIA" in w for w in envelope["warnings"])
    other = tmp_path / "other"
    other.mkdir()
    shutil.rmtree(root / "beta")
    (root / "beta").symlink_to(other)
    forjia(*args)
    assert (root / "beta").resolve() == other.resolve()


def test_a_copy_whose_scripts_ran_is_still_refreshed(agents_home, forjia):
    # Python leaves __pycache__ beside a script it runs: that is not an edit by the person.
    home, source = agents_home
    (source / "alpha" / "scripts" / "__pycache__").mkdir(parents=True)
    (source / "alpha" / "scripts" / "__pycache__" / "x.pyc").write_bytes(b"0")
    flags = ("install", "--agents", "codex", "--source", source, "--copy", "--no-mcp")
    assert forjia(*flags)[0] == 0
    alpha = home / ".agents" / "skills" / "alpha"
    assert not (alpha / "scripts" / "__pycache__").exists()
    (alpha / "scripts" / "__pycache__").mkdir(parents=True)
    (alpha / "scripts" / "__pycache__" / "check.pyc").write_bytes(b"1")
    text = (source / "alpha" / "SKILL.md").read_text(encoding="utf-8") + "\nA new rule.\n"
    (source / "alpha" / "SKILL.md").write_text(text, encoding="utf-8")
    code, envelope = forjia(*flags)
    assert code == 0 and "kept-edited" not in envelope["data"]["agents"]["codex"]["skills"]
    assert "A new rule." in (alpha / "SKILL.md").read_text(encoding="utf-8")
    forjia("uninstall")
    assert not alpha.exists()


def test_uninstall_refuses_an_agent_it_does_not_know(agents_home, forjia):
    _, source = agents_home
    forjia("install", "--agents", "codex", "--source", source, "--no-mcp")
    code, envelope = forjia("uninstall", "--agents", "codx")
    assert code == 2 and "codx" in envelope["summary"]
    code, envelope = forjia("uninstall", "--agents", "codex, claude-code")
    assert code == 0 and envelope["data"]["removed"]
