"""`forjia tokens report` reads what Claude Code spent from its own transcripts."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

PLAN = {"tasks": [{"id": "hud", "phase": "production", "role": "ui"},
                  {"id": "music", "phase": "production", "role": "audio"}]}
RUN = "forjia run game-orchestrator/orchestrate.py"


def reply(mid: str, output: int, command: str = "", **more) -> dict:
    content = [{"type": "tool_use", "name": "Bash", "input": {"command": command}}] \
        if command else [{"type": "text", "text": "SECRET WORDS"}]
    return {"type": "assistant", "timestamp": "2026-01-01T00:00:00Z", **more,
            "message": {"id": mid, "role": "assistant", "model": "m", "content": content,
                        "usage": {"input_tokens": 1, "output_tokens": output,
                                  "cache_read_input_tokens": 10,
                                  "cache_creation_input_tokens": 2}}}


def asked(text: str) -> dict:
    return {"type": "user", "message": {"role": "user", "content": text}}


@pytest.fixture
def game(tmp_path, monkeypatch) -> Path:
    root = tmp_path / "games" / "my_game"
    (root / ".forjia").mkdir(parents=True)
    (root / "game.yaml").write_text("schema_version: 1\n", encoding="utf-8")
    (root / ".forjia" / "plan.json").write_text(json.dumps(PLAN), encoding="utf-8")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    monkeypatch.delenv("CLAUDE_CODE_PROJECT_DIR_NAME", raising=False)
    monkeypatch.chdir(root)
    return root


def keep(folder: Path, entries: list[dict], name: str = "s1", agent: str | None = None) -> Path:
    """A transcript where Claude Code writes it for a session started in `folder`."""
    base = folder.resolve()
    while base.parent != base and base.name != "games":
        base = base.parent
    projects = base.parent / "claude" / "projects" / re.sub("[^A-Za-z0-9]", "-",
                                                            str(folder.resolve()))
    path = projects / name / "subagents" / f"agent-{agent}.jsonl" if agent else \
        projects / f"{name}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(e) + "\n" for e in entries) + '{"half a li',
                    encoding="utf-8")
    return path


def spent(envelope: dict) -> dict:
    return {row["task"]: row["spent"] for row in envelope["data"]["most"]}


def test_each_agent_counts_for_its_task_and_a_reply_counts_once(game, forjia):
    keep(game, [reply("a", 100), reply("a", 100), reply("b", 50)])
    keep(game, [asked(f"`Run {RUN} order .forjia/plan.json hud --host x and do what it prints.`"),
                reply("c", 1000), reply("c", 1000)], agent="1")
    keep(game, [asked("go"), reply("d", 500, f"{RUN} order .forjia/plan.json hud --host x "
                                             "--judge reviewer")], agent="2")
    keep(game, [asked("look around"), reply("e", 30)], agent="3")
    code, envelope = forjia("tokens", "report", "--full")
    assert code == 0 and envelope["data"]["entries"] == 4
    assert spent(envelope) == {"hud": 1508, "(main session)": 158, "(other agents)": 34}
    roles = {(r["task"], r["role"]) for r in envelope["data"]["log"]}
    assert {("hud", "ui"), ("hud", "reviewer")} < roles
    assert "SECRET" not in (game / ".forjia" / "tokens.jsonl").read_text(encoding="utf-8")


def test_a_task_done_in_the_main_session_is_its_own(game, forjia):
    keep(game, [reply("a", 10, f"{RUN} set .forjia/plan.json music doing"), reply("b", 700),
                reply("c", 5, f"{RUN} set .forjia/plan.json music review"), reply("d", 20)])
    seen = spent(forjia("tokens", "report")[1])
    assert seen["music"] == 713 and seen["(main session)"] == 38


def test_a_session_of_the_folder_above_counts_only_while_it_works_on_this_game(game, forjia):
    here = {"cwd": str(game)}
    other = {"cwd": str(game.parent / "my_game-2")}
    keep(game.parent, [reply("a", 1000, **other), reply("b", 7, **here), reply("c", 7),
                       reply("d", 7, **here), reply("e", 1000, **other)])
    keep(game.parent, [asked("x"), reply("f", 1000, **other)], agent="1")
    keep(game.parent, [asked(f"{RUN} order PLAN hud"), reply("g", 40, **here)], agent="2")
    assert spent(forjia("tokens", "report")[1]) == {"(main session)": 33, "hud": 44}


def test_reading_again_adds_nothing_and_a_deleted_transcript_keeps_its_rows(game, forjia):
    path = keep(game, [reply("a", 100)])
    log = game / ".forjia" / "tokens.jsonl"
    assert forjia("tokens", "report", "--dry-run")[0] == 0 and not log.exists()
    forjia("tokens", "report")
    first = log.read_text(encoding="utf-8")
    forjia("tokens", "report")
    assert log.read_text(encoding="utf-8") == first
    path.unlink()
    keep(game, [reply("z", 5)], name="s2")
    assert forjia("tokens", "report")[1]["data"]["total"] == 113


def test_a_row_added_by_hand_is_not_counted_twice(game, forjia):
    keep(game, [asked(f"{RUN} order PLAN hud"), reply("a", 100)], agent="1")
    keep(game, [reply("m", 1)])
    forjia("tokens", "add", "--task", "hud", "--role", "ui", "--output", "9000")
    forjia("tokens", "add", "--task", "music", "--role", "audio", "--output", "50")
    seen = spent(forjia("tokens", "report")[1])
    assert seen["hud"] == 104 and seen["music"] == 50
    kept = (game / ".forjia" / "tokens.jsonl").read_text(encoding="utf-8")
    assert "9000" in kept  # still in the log


def test_without_transcripts_the_report_is_the_log_as_before(game, forjia):
    forjia("tokens", "add", "--task", "hud", "--output", "50")
    data = forjia("tokens", "report")[1]["data"]
    assert data["total"] == 50 and data["read_from_claude_code"] == 0
