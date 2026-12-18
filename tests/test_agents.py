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
                                         "game-guardian"}
    for path in agents:
        head = path.read_text(encoding="utf-8").split("---")[1]
        fields = yamlio.loads(head)
        assert fields["name"] == path.stem
        assert "one-shot" in str(fields["description"])
        assert "never ask" in path.read_text(encoding="utf-8")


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
    table = sync.models_table(found[sync.MODELS])
    assert set(table) == set(sync.DESCRIPTIONS)
    for role, (model, effort) in table.items():
        fields = yamlio.loads((ROOT / f"agents/game-{role}.md").read_text(encoding="utf-8")
                              .split("---")[1])
        assert fields["model"] == model in {"inherit", "sonnet", "opus", "haiku", "fable"}
        assert fields["effort"] == effort in {"low", "medium", "high", "xhigh", "max"}
    # Design, code and taste keep the strong tier; the rest follow written criteria.
    assert {r for r, (m, _) in table.items() if m in {"opus", "fable"}} == {
        "designer", "programmer", "guardian"}
    # Opus defaults to medium effort: every row names its effort, and judgement is high or more.
    assert table["reviewer"][1] in {"high", "xhigh"} and table["guardian"][1] in {"high", "xhigh"}


def test_missing_model_row_is_refused(tmp_path, monkeypatch):
    sync = load_sync()
    text = sync.ROLES_FILE.read_text(encoding="utf-8")
    roles = tmp_path / "roles.md"
    roles.write_text(text.replace("| qa | sonnet | medium |", "| qa-x | sonnet | medium |"),
                     encoding="utf-8")
    monkeypatch.setattr(sync, "ROLES_FILE", roles)
    try:
        sync.expected()
    except SystemExit as exc:
        assert "qa" in str(exc)
    else:
        raise AssertionError("a role without a model row must be refused")


def test_orchestrator_dispatches_to_subagents_in_every_host():
    text = (ROOT / "skills/game-orchestrator/SKILL.md").read_text(encoding="utf-8")
    step = text[text.index("4. **Dispatch.**"):text.index("5. **Verify.**")]
    assert "Never build a task in your own session while the" in step
    for host in ("Claude Code", "OpenCode", "general subagent", "no subagent tool"):
        assert host in step
    assert "`task` tool" in step and "`subagent` tool" in step  # OpenCode V1 and V2
