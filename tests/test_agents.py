"""The plugin agents in agents/ are generated from the game-orchestrator role briefs."""

import importlib.util
import sys
from pathlib import Path

from forjia import yamlio
from forjia.project.game_file import schema
from forjia.project.schema_check import validate

ROOT = Path(__file__).resolve().parents[1]


def load_sync():
    spec = importlib.util.spec_from_file_location("sync_agents", ROOT / "scripts/sync_agents.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["sync_agents"] = module
    spec.loader.exec_module(module)
    return module


def test_agents_match_the_role_briefs():
    sync = load_sync()
    assert sync.problems(sync.expected()) == []


def test_every_agent_has_valid_frontmatter_and_never_asks():
    agents = sorted((ROOT / "agents").glob("game-*.md"))
    assert {a.stem for a in agents} == {"game-designer", "game-programmer", "game-artist",
                                         "game-audio", "game-ui", "game-qa", "game-reviewer",
                                         "game-guardian", "game-reader"}
    for path in agents:
        head = path.read_text(encoding="utf-8").split("---")[1]
        fields = yamlio.loads(head)
        assert fields["name"] == path.stem
        assert "one-shot" in str(fields["description"])
        assert "never ask" in path.read_text(encoding="utf-8")


def test_the_cold_reader_is_told_nothing_of_the_run_and_can_open_little():
    text = (ROOT / "agents/game-reader.md").read_text(encoding="utf-8")
    assert yamlio.loads(text.split("---")[1])["tools"] == "Read"
    for told in (".forjia/brief.json", "style-bible", "Every worker"):
        assert told not in text
    sync = load_sync()
    files = sync.role_agents.render_all(sync.ROLES_FILE.read_text(encoding="utf-8"), "opencode")
    assert "  read: deny" in files["game-reader.md"]
    assert "  read: deny" not in files["game-reviewer.md"]


def test_stale_agent_is_reported(tmp_path, monkeypatch):
    sync = load_sync()
    monkeypatch.setattr(sync, "AGENTS", tmp_path)
    monkeypatch.setattr(sync, "ROOT", tmp_path.parent)
    files = {tmp_path / name.name: text for name, text in sync.expected().items()}
    (tmp_path / "game-extra.md").write_text("x", encoding="utf-8")
    found = "\n".join(sync.problems(files))
    assert "missing" in found and "extra" in found


def test_game_yaml_accepts_the_one_shot_mode():
    game = {"game": {"name": "tide-tapper", "pitch": "Tap to keep a boat afloat.", "dims": "2d",
                     "scope": "jam"},
            "engine": {"name": "godot"}, "milestone": "concept",
            "collaboration": {"mode": "oneshot"}}
    assert validate(game, schema()) == []
    game["collaboration"]["mode"] = "autopilot"
    assert "$.collaboration.mode" in "\n".join(validate(game, schema()))


def test_every_agent_runs_on_the_model_its_role_needs():
    sync = load_sync()
    found = sync.sections(sync.ROLES_FILE.read_text(encoding="utf-8"))
    tables = sync.models_table(found[sync.MODELS])
    assert set(tables) == {"max", "balanced", "min"}
    aliases = {"strongest": "fable", "strong": "opus", "fast": "sonnet", "cheap": "haiku"}
    for role, (tier, effort) in tables["balanced"].items():
        fields = yamlio.loads((ROOT / f"agents/game-{role}.md").read_text(encoding="utf-8")
                              .split("---")[1])
        assert fields["model"] == aliases[tier]  # the plugin ships the balanced budget
        assert fields["effort"] == effort in {"low", "medium", "high", "xhigh", "max"}
    rank = list(aliases)
    for budget, table in tables.items():
        assert set(table) == set(sync.DESCRIPTIONS)
        # Design, code and taste never sit below any other role, in any budget.
        floor = max(rank.index(table[r][0]) for r in ("designer", "programmer", "guardian"))
        assert all(rank.index(t) >= floor for r, (t, _) in table.items()
                   if r != "reader"), budget
        # Whoever says what a player understands is never a weak model.
        assert rank.index(table["reader"][0]) <= rank.index("strong"), budget
        # Judgement keeps high effort or more, except the reviewer when tokens are scarce.
        assert table["guardian"][1] in {"high", "xhigh", "max"}, budget
    # A bigger budget never runs a role on a weaker tier or a lower effort.
    order = ["low", "medium", "high", "xhigh", "max"]
    for role in sync.DESCRIPTIONS:
        steps = [tables[b][role] for b in ("min", "balanced", "max")]
        assert [rank.index(t) for t, _ in steps] == sorted(
            (rank.index(t) for t, _ in steps), reverse=True), role
        assert [order.index(e) for _, e in steps] == sorted(order.index(e) for _, e in steps)


def test_missing_model_row_is_refused(tmp_path, monkeypatch):
    sync = load_sync()
    text = sync.ROLES_FILE.read_text(encoding="utf-8")
    roles = tmp_path / "roles.md"
    roles.write_text(text.replace("| qa | fast high |", "| qa-x | fast high |"),
                     encoding="utf-8")
    monkeypatch.setattr(sync, "ROLES_FILE", roles)
    try:
        sync.expected()
    except SystemExit as exc:
        assert "qa" in str(exc)
    else:
        raise AssertionError("a role without a model row must be refused")


def test_bad_model_cell_is_refused(tmp_path, monkeypatch):
    sync = load_sync()
    text = sync.ROLES_FILE.read_text(encoding="utf-8")
    roles = tmp_path / "roles.md"
    roles.write_text(text.replace("| qa | fast high | fast medium |", "| qa | fast high | gpt "
                                  "medium |"), encoding="utf-8")
    monkeypatch.setattr(sync, "ROLES_FILE", roles)
    try:
        sync.expected()
    except SystemExit as exc:
        assert "qa" in str(exc) and "<tier> <effort>" in str(exc)
    else:
        raise AssertionError("a cell with an unknown tier must be refused")


def test_orchestrator_dispatches_to_subagents_in_every_host():
    text = (ROOT / "skills/game-orchestrator/SKILL.md").read_text(encoding="utf-8")
    step = text[text.index("4. **Dispatch.**"):text.index("5. **Verify.**")]
    assert "Never build a task in your own session while the" in step
    for host in ("Claude Code", "OpenCode", "general subagent", "no subagent tool"):
        assert host in step
    assert "`task` tool" in step and "`subagent` tool" in step  # OpenCode V1 and V2


def test_tier_table_matches_the_installer_models():
    """roles.md (read by orchestrate.py) and models.json (read by forjia install) agree."""
    from forjia.install import role_agents
    text = (ROOT / "skills/game-orchestrator/references/roles.md").read_text(encoding="utf-8")
    rows = [[c.strip().strip("`") for c in line.strip().strip("|").split("|")]
            for line in text.splitlines() if line.startswith("| ")]
    head = next(r for r in rows if r[0] == "Tier")
    table = {r[0]: r for r in rows if r[0] in role_agents.tiers()}
    for host, column in (("claude-code", "Claude Code"), ("codex", "Codex"),
                         ("gemini-cli", "Gemini CLI")):
        index = head.index(column)
        assert {t: table[t][index] for t in role_agents.tiers()} == \
            role_agents.host_models(host), host
