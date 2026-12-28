"""The role agents that `forjia install` writes for each program."""

import shutil
from pathlib import Path

from conftest import write_skill
from forjia import yamlio
from forjia.install import manifest, role_agents


def roles_source(tmp_path):
    """A skills source with the real game-orchestrator role briefs."""
    root = Path(__file__).resolve().parents[1] / "skills" / "game-orchestrator"
    source = tmp_path / "src-roles"
    write_skill(source, "alpha")
    shutil.copytree(root, source / "game-orchestrator")
    return source


def frontmatter(path):
    return yamlio.loads(path.read_text(encoding="utf-8").split("---")[1])


def test_opencode_gets_the_role_agents_as_subagents(isolated_home, forjia, tmp_path):
    source = roles_source(tmp_path)
    code, envelope = forjia("install", "--agents", "opencode", "--source", source, "--no-mcp",
                            "--fast-model", "anthropic/claude-sonnet-5-5",
                            "--strong-model", "anthropic/claude-opus-5-5")
    assert code == 0, envelope
    folder = isolated_home / ".config" / "opencode" / "agents"
    assert sorted(p.stem for p in folder.glob("game-*.md")) == sorted(
        f"game-{r}" for r in role_agents.DESCRIPTIONS)
    for path in folder.glob("game-*.md"):
        fields = frontmatter(path)
        assert fields["mode"] == "subagent"
        assert fields["permission"]["task"] == "deny"  # workers never start subagents
        assert "name" not in fields and "effort" not in fields  # Claude Code only
    # Design, code, the guardian and the cold reader run on the strong model; the rest on the
    # faster one.
    for role in ("designer", "programmer", "guardian", "reader"):
        assert frontmatter(folder / f"game-{role}.md")["model"] == "anthropic/claude-opus-5-5"
    assert frontmatter(folder / "game-reviewer.md")["model"] == "anthropic/claude-sonnet-5-5"
    assert frontmatter(folder / "game-reviewer.md")["permission"]["edit"] == "deny"
    assert "edit" not in frontmatter(folder / "game-programmer.md")["permission"]
    assert envelope["data"]["agents"]["opencode"]["role_agents"]["models"] == {
        "strongest": "anthropic/claude-opus-5-5", "strong": "anthropic/claude-opus-5-5",
        "fast": "anthropic/claude-sonnet-5-5", "cheap": "anthropic/claude-sonnet-5-5"}
    assert envelope["data"]["agents"]["opencode"]["role_agents"]["agents"] == {"written": 9}

    code, envelope = forjia("install", "--agents", "opencode", "--source", source, "--no-mcp",
                            "--strong-model", "anthropic/claude-opus-5-5")
    # Only the five roles that lose --fast-model change; the strong four are already current.
    counts = envelope["data"]["agents"]["opencode"]["role_agents"]["agents"]
    assert counts == {"refreshed": 5, "present": 4}
    assert "model" not in frontmatter(folder / "game-reviewer.md")  # inherit without the flag
    forjia("uninstall")
    assert not any(folder.iterdir())


def test_claude_code_install_matches_the_plugin_agents(isolated_home, forjia, tmp_path):
    source = roles_source(tmp_path)
    code, _ = forjia("install", "--agents", "claude-code", "--source", source, "--no-mcp")
    assert code == 0
    plugin = Path(__file__).resolve().parents[1] / "agents"
    for path in (isolated_home / ".claude" / "agents").glob("game-*.md"):
        assert frontmatter(path) == frontmatter(plugin / path.name)


def test_foreign_role_agent_is_never_replaced(isolated_home, forjia, tmp_path):
    source = roles_source(tmp_path)
    mine = isolated_home / ".config" / "opencode" / "agents" / "game-qa.md"
    mine.parent.mkdir(parents=True)
    mine.write_text("my own qa agent")
    code, envelope = forjia("install", "--agents", "opencode", "--source", source, "--no-mcp")
    assert code == 0
    assert mine.read_text() == "my own qa agent"
    assert any("game-qa.md" in w and "not a forjia role agent" in w
               for w in envelope["warnings"])
    forjia("uninstall")
    assert mine.read_text() == "my own qa agent"
    assert [p.name for p in mine.parent.iterdir()] == ["game-qa.md"]


def test_role_agents_dry_run_writes_nothing(isolated_home, forjia, tmp_path):
    source = roles_source(tmp_path)
    code, envelope = forjia("install", "--agents", "opencode", "--source", source, "--no-mcp",
                            "--dry-run")
    assert code == 0
    assert envelope["data"]["agents"]["opencode"]["role_agents"]["agents"] == {"written": 9}
    assert not (isolated_home / ".config" / "opencode" / "agents").exists()


def test_source_without_role_briefs_warns(agents_home, forjia):
    _, source = agents_home
    code, envelope = forjia("install", "--agents", "opencode", "--source", source, "--no-mcp")
    assert code == 0
    assert any("role agents not installed" in w for w in envelope["warnings"])


def test_role_agent_replaced_by_the_user_survives_reinstall(isolated_home, forjia, tmp_path):
    source = roles_source(tmp_path)
    forjia("install", "--agents", "opencode", "--source", source, "--no-mcp")
    mine = isolated_home / ".config" / "opencode" / "agents" / "game-qa.md"
    mine.write_text("my own qa agent")
    code, envelope = forjia("install", "--agents", "opencode", "--source", source, "--no-mcp")
    assert code == 0
    assert mine.read_text() == "my own qa agent"
    assert envelope["data"]["agents"]["opencode"]["role_agents"]["agents"]["skipped"] == 1
    forjia("uninstall")
    assert mine.read_text() == "my own qa agent"


def test_broken_role_briefs_warn_and_keep_the_manifest(isolated_home, forjia, tmp_path):
    source = roles_source(tmp_path)
    roles = source / role_agents.ROLES_PATH
    roles.write_text(roles.read_text().replace("## guardian", "## guard"), encoding="utf-8")
    code, envelope = forjia("install", "--agents", "opencode", "--source", source, "--no-mcp")
    assert code == 0
    assert any("guardian" in w for w in envelope["warnings"])
    assert {e["kind"] for e in manifest.read()} == {"skill", "instructions"}  # all stay removable
    forjia("uninstall")
    assert not (isolated_home / ".config" / "opencode" / "skills" / "alpha").exists()


def test_codex_and_gemini_get_role_agents_for_the_chosen_budget(isolated_home, forjia,
                                                                tmp_path):
    import tomllib
    source = roles_source(tmp_path)
    code, envelope = forjia("install", "--agents", "codex,gemini-cli", "--source", source,
                            "--no-mcp", "--budget", "min", "--model", "codex:cheap=gpt-mini-x")
    assert code == 0, envelope
    codex = isolated_home / ".codex" / "agents"
    assert sorted(p.name for p in codex.glob("game-*.toml")) == sorted(
        f"game-{r}.toml" for r in role_agents.DESCRIPTIONS)
    qa = tomllib.loads((codex / "game-qa.toml").read_text(encoding="utf-8"))
    assert qa["name"] == "game-qa" and qa["model"] == "gpt-mini-x"  # min: qa on the cheap tier
    assert qa["model_reasoning_effort"] == "medium"
    assert "never ask them anything" in qa["developer_instructions"]
    programmer = tomllib.loads((codex / "game-programmer.toml").read_text(encoding="utf-8"))
    assert programmer["model"] == role_agents.host_models("codex")["fast"]
    assert programmer["model_reasoning_effort"] == "xhigh"
    gemini = isolated_home / ".gemini" / "agents"
    reviewer = frontmatter(gemini / "game-reviewer.md")
    assert reviewer["name"] == "game-reviewer" and reviewer["kind"] == "local"
    assert reviewer["model"] == role_agents.host_models("gemini-cli")["fast"]
    assert reviewer["max_turns"] > 30 and "effort" not in reviewer  # no effort field in Gemini
    assert envelope["data"]["agents"]["codex"]["role_agents"]["budget"] == "min"
    forjia("uninstall")
    assert not list(codex.glob("game-*")) and not list(gemini.glob("game-*"))


def test_max_budget_effort_is_capped_for_codex():
    text = role_agents.roles_file(Path(__file__).resolve().parents[1] / "skills").read_text(
        encoding="utf-8")
    files = role_agents.render_all(text, "codex", "max")
    assert all('model_reasoning_effort = "max"' not in t for t in files.values())
    assert role_agents.host_effort("codex", "max") == "xhigh"
    assert role_agents.host_effort("gemini-cli", "high") is None


def test_model_flag_needs_host_and_tier(forjia):
    for bad in ("fast=gpt-6.2-sol", "codex:fastest=gpt-6.2-sol", "cursor:fast=x"):
        code, _ = forjia("install", "--agents", "codex", "--model", bad, "--dry-run")
        assert code == 2, bad
    code, envelope = forjia("install", "--agents", "codex", "--model",
                            "gemini-cli:fast=gemini-x", "--dry-run", "--no-mcp")
    assert code == 0 and any("gemini-cli ignored" in w for w in envelope["warnings"])


def test_strong_model_must_name_a_provider(forjia):
    code, envelope = forjia("install", "--agents", "opencode", "--strong-model", "opus",
                            "--dry-run")
    assert code == 2
    assert "--strong-model" in envelope["summary"] and "provider/model" in envelope["summary"]


def test_fast_model_must_name_a_provider(forjia):
    code, envelope = forjia("install", "--agents", "opencode", "--fast-model", "sonnet",
                            "--dry-run")
    assert code == 2
    assert "provider/model" in envelope["summary"]
