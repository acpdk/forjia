"""The enforced flow: stages read from files, and the agent hooks that hold a model to them."""

import json

import pytest

from flow_games import fake_stages, game, hook
from forjia.envelope import ok
from forjia.flow import agent_hooks, checks, context, hooks, stages


def test_first_failing_stage_is_current_and_later_ones_wait(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"fun": ["fun gate not passed"], "delivery": ["no CREDITS"]})
    result = stages.evaluate(context.load_context(game(tmp_path / "g")))
    states = {row["id"]: row["state"] for row in result["stages"]}
    assert result["current"]["id"] == "fun"
    assert states["design"] == "passed" and states["delivery"] == "pending"
    assert result["code_unlocked"] is True
    every = stages.evaluate(context.load_context(tmp_path / "g"), every=True)
    assert {r["id"]: r["state"] for r in every["stages"]}["delivery"] == "failing"


def test_a_played_game_still_owes_code_that_can_be_changed(tmp_path, monkeypatch):
    folder = game(tmp_path / "g", "guided")
    (folder / "docs/levels").mkdir(parents=True)
    (folder / checks.LEVELS).write_text("{}", encoding="utf-8")
    (folder / checks.RUNS).mkdir(parents=True)
    (folder / "src").mkdir()
    (folder / "src/main.js").write_text("step();\n" * 501, encoding="utf-8")
    monkeypatch.setattr("forjia.play.check.check", lambda *_: ok("every level finished", {}))
    ctx = context.load_context(folder)
    assert checks.check_played(ctx) == ["src/main.js: 501 lines exceed the limit 500"]
    (folder / checks.CODE_BASELINE).write_text('{"src/main.js": 501}', encoding="utf-8")
    assert checks.check_played(ctx) == []


def test_guided_games_have_no_plan_or_report_stage(tmp_path):
    ids = [s.id for s in stages.stages_for("guided")]
    assert "plan" not in ids and "finished" not in ids and ids[0] == "kickoff"
    assert ids.index("design") < ids.index("fun") < ids.index("depth") < ids.index("delivery")


def test_kickoff_needs_game_yaml_and_a_checked_brief(tmp_path):
    folder = tmp_path / "g"
    folder.mkdir()
    assert hooks.mark(folder, "test")
    ctx = context.load_context(folder)
    assert ctx.tracked and checks.check_kickoff(ctx)[0].startswith("no game.yaml")
    game(folder)
    problems = checks.check_kickoff(context.load_context(folder))
    assert any(".forjia/brief.json is missing" in p for p in problems)


def test_code_stays_locked_until_design_passes(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"design": ["docs/core-loop.json is missing"]})
    result = stages.evaluate(context.load_context(game(tmp_path / "g")))
    assert result["code_unlocked"] is False and result["current"]["id"] == "design"


@pytest.mark.parametrize("mode, stage, told", [
    ("oneshot", "design", True), ("phased", "fun", True), ("oneshot", "plan", False),
    ("oneshot", "kickoff", False), ("guided", "design", False)])
def test_a_run_is_told_to_give_each_stage_to_subagents(tmp_path, monkeypatch, mode, stage, told):
    fake_stages(monkeypatch, {stage: ["a file is missing"]})
    text = stages.brief_text(stages.evaluate(context.load_context(game(tmp_path / "g", mode))))
    assert ("game-<role>" in text) is told


def test_flow_off_stops_tracking(tmp_path):
    folder = game(tmp_path / "g")
    (folder / ".forjia").mkdir()
    (folder / ".forjia/flow.json").write_text('{"enforce": false}', encoding="utf-8")
    assert context.load_context(folder).tracked is False


@pytest.mark.parametrize("agent,event,key", [("claude-code", "Stop", "decision"),
                                             ("codex", "Stop", "decision"),
                                             ("gemini-cli", "AfterAgent", "decision"),
                                             ("cursor", "stop", "followup_message")])
def test_a_one_shot_run_cannot_end_while_a_stage_fails(tmp_path, monkeypatch, agent, event,
                                                       key):
    fake_stages(monkeypatch, {"delivery": ["feature_qa: docs/qa/coverage.md is missing"]})
    folder = game(tmp_path / "g")
    answer = hook(agent, event, {"cwd": str(folder), "last_assistant_message": "Done!"})
    assert key in answer
    text = answer.get("reason") or answer.get("followup_message")
    assert "stage delivery" in text and "coverage.md" in text


def test_the_hold_ends_after_three_stops_with_no_progress(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"depth": ["progression step 'floor-2' never reached"]})
    folder = game(tmp_path / "g")
    payload = {"cwd": str(folder)}
    answers = [hook("claude-code", "Stop", payload) for _ in range(4)]
    assert all(a and a["decision"] == "block" for a in answers[:3])
    assert "last hold" in answers[2]["reason"]
    assert answers[3] is None
    assert hooks.read_state(folder)["stalled"]["stage"] == "depth"


def test_an_agent_stuck_on_the_same_problems_gets_only_the_first(tmp_path, monkeypatch):
    failing = {"depth": ["step a", "step b"]}
    fake_stages(monkeypatch, failing)
    payload = {"cwd": str(game(tmp_path / "g"))}
    first, second = (hook("claude-code", "Stop", payload)["reason"] for _ in range(2))
    assert "step a" in first and "step b" in first
    assert "step a" in second and "step b" not in second
    failing["depth"] = ["step b", "step c"]  # step a is fixed: the whole list again
    third = hook("claude-code", "Stop", payload)["reason"]
    assert "step b" in third and "step c" in third


def test_progress_resets_the_hold(tmp_path, monkeypatch):
    failing = {"depth": ["step a"]}
    fake_stages(monkeypatch, failing)
    folder = game(tmp_path / "g")
    for _ in range(3):
        hook("codex", "Stop", {"cwd": str(folder)})
    failing["depth"] = ["step b"]  # the agent changed something: a new problem list
    assert hook("codex", "Stop", {"cwd": str(folder)})["decision"] == "block"


def test_stopping_is_allowed_where_the_person_decides(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"delivery": ["no CREDITS"]})
    guided = game(tmp_path / "guided", "guided")
    assert hook("claude-code", "Stop", {"cwd": str(guided)}) is None
    assert hook("claude-code", "Stop", {"cwd": str(tmp_path)}) is None  # not a game


def test_the_kickoff_may_stop_to_ask_but_not_to_skip(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"kickoff": ["no game.yaml"]})
    folder = tmp_path / "g"
    folder.mkdir()
    hooks.mark(folder, "test")
    asked = {"cwd": str(folder), "last_assistant_message": "¿Qué estilo prefieres, 2D o 3D?"}
    assert hook("codex", "Stop", asked) is None
    skipped = {"cwd": str(folder), "last_assistant_message": "I made index.html, enjoy."}
    assert hook("codex", "Stop", skipped)["decision"] == "block"
    assert hook("cursor", "stop", {"workspace_roots": [str(folder)]}) == {}


def test_last_message_comes_from_the_transcript(tmp_path):
    transcript = tmp_path / "t.jsonl"
    lines = [{"message": {"role": "user", "content": "make a game"}},
             {"message": {"role": "assistant", "content": [{"type": "text",
                                                            "text": "Which engine?"}]}}]
    transcript.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
    assert hooks.last_message({"transcript_path": str(transcript)}) == "Which engine?"


def test_hooks_merge_with_the_persons_own_and_come_out_cleanly():
    mine = {"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command",
                                                         "command": "notify-send done"}]}]}}
    merged = agent_hooks.merged(mine, "claude-code", "/opt/forjia")
    assert len(merged["hooks"]["Stop"]) == 2
    assert merged["hooks"]["PreToolUse"][0]["matcher"] == agent_hooks.CLAUDE_TOOLS
    assert agent_hooks.merged(merged, "claude-code", "/opt/forjia") == merged  # idempotent
    assert agent_hooks.without(merged) == mine


def test_cursor_hooks_have_a_version_and_plain_commands():
    data = agent_hooks.merged({}, "cursor", "C:/Program Files/forjia.exe")
    assert data["version"] == 1
    assert data["hooks"]["stop"] == [
        {"command": '"C:/Program Files/forjia.exe" flow hook --agent cursor --event stop'}]
    assert agent_hooks.without(data) == {"version": 1}
