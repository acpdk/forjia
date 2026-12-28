"""Which game a session is held to, and the answers of the judges it keeps."""

import json
from pathlib import Path

import pytest

from flow_games import fake_stages, game, games_folder, hook
from forjia.flow import agent_hooks, hooks, judges


@pytest.mark.parametrize("prompt", ["Make me a small game about a lighthouse keeper",
                                    "Hazme un juego de apilar bloques para el móvil",
                                    "crée un jeu de plateforme",
                                    "Quiero un juego de plataformas",
                                    "necesito que hagas un videojuego",
                                    "Genera un juego de coches",
                                    "I'd like a game about bees",
                                    "Make a platformer about a cat", "build me an RPG",
                                    "做一个游戏", "ゲームを作って", "게임 만들어줘"])
def test_a_game_request_marks_the_folder(tmp_path, prompt):
    folder = tmp_path / "work" / "new"
    folder.mkdir(parents=True)
    answer = hook("claude-code", "UserPromptSubmit", {"cwd": str(folder), "prompt": prompt})
    assert "gamedev-start" in answer["hookSpecificOutput"]["additionalContext"]
    assert (folder / ".forjia/flow.json").is_file()
    code = {"cwd": str(folder), "tool_name": "Write",
            "tool_input": {"file_path": str(folder / "index.html"), "content": "x"}}
    assert hook("claude-code", "PreToolUse", code) is not None


def test_other_prompts_leave_the_folder_alone(tmp_path):
    folder = tmp_path / "work" / "repo"
    folder.mkdir(parents=True)
    answer = hook("codex", "UserPromptSubmit", {"cwd": str(folder),
                                                "prompt": "Fix the failing unit test"})
    assert answer is None and not (folder / ".forjia").exists()


@pytest.mark.parametrize("prompt", ["Write a test for the game menu",
                                    "Haz que el juego cargue antes"])
def test_a_folder_with_code_is_never_locked_by_a_prompt(tmp_path, prompt):
    folder = tmp_path / "work" / "repo"
    (folder / "lib").mkdir(parents=True)
    (folder / "lib/menu.py").write_text("x = 1\n", encoding="utf-8")
    answer = hook("claude-code", "UserPromptSubmit", {"cwd": str(folder), "prompt": prompt})
    assert "gamedev-start" in answer["hookSpecificOutput"]["additionalContext"]
    assert not (folder / ".forjia").exists()
    code = {"cwd": str(folder), "tool_name": "Write",
            "tool_input": {"file_path": str(folder / "lib/menu.py"), "content": "x"}}
    assert hook("claude-code", "PreToolUse", code) is None


def test_a_game_made_in_a_subfolder_is_followed(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"delivery": ["no CREDITS"]})
    parent = tmp_path / "work" / "demos"
    parent.mkdir(parents=True)
    hooks.mark(parent, "test")
    child = game(parent / "stack-it")
    assert hooks.tracked_root(parent) == child.resolve()


@pytest.mark.parametrize("agent, key, events", [
    ("claude-code", "session_id", ("SessionStart", "UserPromptSubmit", "Stop")),
    ("codex", "session_id", ("SessionStart", "UserPromptSubmit", "Stop")),
    ("gemini-cli", "session_id", ("SessionStart", "BeforeAgent", "AfterAgent")),
    ("cursor", "conversation_id", ("stop",))])
def test_a_session_about_something_else_is_not_held_to_a_game_below(tmp_path, monkeypatch, agent,
                                                                    key, events):
    parent, _, _ = games_folder(tmp_path, monkeypatch)
    for event in events:
        payload = {"cwd": str(parent), key: "other", "prompt": "Update my tools",
                   "last_assistant_message": "Updated.", "prompt_response": "Updated."}
        assert not hook(agent, event, payload)


def test_the_session_that_asked_for_the_game_is_still_held(tmp_path, monkeypatch):
    parent, _, second = games_folder(tmp_path, monkeypatch)
    assert hooks.tracked_root(parent, "maker") == second.resolve()
    stop = {"cwd": str(parent), "session_id": "maker", "last_assistant_message": "Done."}
    assert hook("claude-code", "Stop", stop)["decision"] == "block"


def test_a_session_is_held_to_the_game_it_writes_in_not_to_the_newest(tmp_path, monkeypatch):
    parent, first, _ = games_folder(tmp_path, monkeypatch)
    write = {"cwd": str(parent), "session_id": "later", "tool_name": "Write",
             "tool_input": {"file_path": str(first / "docs/pillars.md"), "content": "x"}}
    assert hook("claude-code", "PreToolUse", write) is None
    assert hooks.tracked_root(parent, "later") == first.resolve()
    stop = {"cwd": str(parent), "session_id": "later", "last_assistant_message": "Done."}
    assert hook("claude-code", "Stop", stop)["decision"] == "block"


def test_session_start_gives_the_current_stage(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"played": ["level-1: the bot did not finish it"]})
    folder = game(tmp_path / "g")
    answer = hook("gemini-cli", "SessionStart", {"cwd": str(folder)})
    assert "stage played" in answer["hookSpecificOutput"]["additionalContext"]


def test_a_broken_event_fails_open(tmp_path):
    out, code = hooks.run("claude-code", "Stop", "not json")
    assert code == 0 and out == ""
    out, code = hooks.run("cursor", "stop", "not json")
    assert code == 0 and out == "{}"


ANSWER = {"task": "hud", "verdict": "accept", "evidence": ["opened it"], "fixes": []}
RECORD = {"tool_name": "Bash", "tool_input": {
    "command": "python x/orchestrate.py verdict .forjia/plan.json hud --by reviewer < a.json"}}


def kept(folder: Path) -> list[dict]:
    path = folder / judges.ANSWERS
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] \
        if path.is_file() else []


@pytest.mark.parametrize("agent", ["claude-code", "codex"])
def test_the_answer_of_a_judge_is_kept_as_it_gave_it(tmp_path, agent):
    folder = game(tmp_path / "g")
    text = f"I looked at {{it}}.\n```json\n{json.dumps(ANSWER)}\n```\nDone."
    end = {"cwd": str(folder), "agent_id": "a1", "agent_type": "game-reviewer"}
    assert hook(agent, "SubagentStop", {**end, "last_assistant_message": text}) is None
    row = kept(folder)[0]
    assert (row["judge"], row["id"], row["answer"]) == ("reviewer", "a1", ANSWER)
    hook(agent, "SubagentStop", {**end, "last_assistant_message": "It is fine."})
    assert kept(folder).pop()["kind"] == "unread"
    # the builder's own subagent, or a general one, is no judge whatever it says
    for other in ("game-programmer", "general-purpose", ""):
        hook(agent, "SubagentStop", {**end, "agent_type": other, "last_assistant_message": text})
    assert len(kept(folder)) == 2


def test_an_answer_handed_back_by_tool_is_kept_too(tmp_path):
    folder = game(tmp_path / "g")
    assert hook("claude-code", "PreToolUse", {
        "cwd": str(folder), "agent_id": "a2", "agent_type": "forjia:game-guardian",
        "tool_name": "SubagentHandback", "tool_input": {"message": json.dumps(ANSWER)}}) is None
    assert [row["judge"] for row in kept(folder)] == ["guardian"]


def test_a_program_is_said_to_show_its_judges_only_when_it_does(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    folder = game(tmp_path / "g")
    for agent in ("claude-code", "codex"):  # hooks from before this event existed
        assert hook(agent, "PreToolUse", {"cwd": str(folder), **RECORD}) is None
    assert kept(folder) == []
    hook("codex", "SubagentStop", {"cwd": str(folder), "agent_type": "game-artist"})
    hook("codex", "PreToolUse", {"cwd": str(folder), **RECORD})
    assert [(r["kind"], r["agent"]) for r in kept(folder)] == [("seen", "codex"),
                                                               ("asked", "codex")]
    settings = folder / ".claude/settings.json"
    settings.parent.mkdir()
    settings.write_text(json.dumps(agent_hooks.merged({}, "claude-code", "forjia")),
                        encoding="utf-8")
    hook("claude-code", "PreToolUse", {"cwd": str(folder), **RECORD})
    assert kept(folder)[-1]["agent"] == "claude-code"


def test_the_agent_cannot_write_a_judges_answer(tmp_path):
    folder = game(tmp_path / "g")
    for call in ({"tool_name": "Write", "tool_input": {"file_path": judges.ANSWERS,
                                                       "content": "{}"}},
                 {"tool_name": "Bash", "tool_input": {"command": f"echo x >> {judges.ANSWERS}"}}):
        answer = hook("claude-code", "PreToolUse", {"cwd": str(folder), **call})
        assert answer["hookSpecificOutput"]["permissionDecision"] == "deny"
