"""Install into a fake HOME for two agents, then uninstall and compare with the start."""

import json
import os

import pytest

from conftest import write_skill
from forjia.install import manifest

CODEX_CONFIG = 'model = "o3"\n\n[mcp_servers.other]\ncommand = "foo"\n'
GEMINI_SETTINGS = {"theme": "Dark", "mcpServers": {"other": {"command": "bar"}}}


@pytest.fixture
def agents_home(isolated_home, tmp_path):
    (isolated_home / ".codex").mkdir()
    (isolated_home / ".codex" / "config.toml").write_text(CODEX_CONFIG, encoding="utf-8")
    (isolated_home / ".gemini").mkdir()
    (isolated_home / ".gemini" / "settings.json").write_text(json.dumps(GEMINI_SETTINGS))
    source = tmp_path / "src-skills"
    write_skill(source, "alpha")
    write_skill(source, "beta")
    return isolated_home, source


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
    assert "[mcp_servers.forjia]" in (home / ".codex" / "config.toml").read_text()
    settings = json.loads((home / ".gemini" / "settings.json").read_text())
    assert settings["theme"] == "Dark"
    assert set(settings["mcpServers"]) == {"other", "forjia"}
    assert (home / ".gemini" / "settings.json.bak").is_file()
    kinds = sorted(e["kind"] for e in manifest.read())
    assert kinds == ["mcp-json", "mcp-toml"] + ["skill"] * 4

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
