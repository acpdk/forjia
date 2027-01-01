"""A program that sends requests one at a time: what ends with the request and what goes on."""

import json

import pytest

from flow_games import fake_stages, game, games_folder, hook
from forjia.flow import requests
from forjia.lean import supervise
from forjia.locations import forjia_home

EVENTS = [("claude-code", "UserPromptSubmit", "Stop"), ("codex", "UserPromptSubmit", "Stop"),
          ("gemini-cli", "BeforeAgent", "AfterAgent")]


@pytest.fixture
def one_by_one(monkeypatch):
    monkeypatch.setenv(requests.VARIABLE, "1")


@pytest.fixture
def folder(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"played": ["level-03: never run"]})
    return game(tmp_path / "g")


def ask(folder, prompt, agent="claude-code", event="UserPromptSubmit", session="s"):
    answer = hook(agent, event, {"cwd": str(folder), "session_id": session, "prompt": prompt})
    return answer["hookSpecificOutput"]["additionalContext"]


def stop(folder, agent="claude-code", event="Stop", session="s"):
    return hook(agent, event, {"cwd": str(folder), "session_id": session,
                               "last_assistant_message": "Done.", "prompt_response": "Done."})


@pytest.mark.parametrize("agent,prompt_event,stop_event", EVENTS)
def test_a_request_in_the_middle_of_a_run_may_end(folder, one_by_one, agent, prompt_event,
                                                  stop_event):
    text = ask(folder, "Make the jump higher", agent, prompt_event)
    assert "one request" in text and "Do now" not in text and "decisions.json" in text
    assert not stop(folder, agent, stop_event)
    # Another session of the same game is not covered by this request.
    assert stop(folder, agent, stop_event, session="other")["decision"] in ("block", "deny")


@pytest.mark.parametrize("prompt", ["Continue the ForjIA run.", supervise.PROMPT, "continue",
                                    "Keep going!", "Continue the run", "Sigue con el juego",
                                    "¡Continúa, por favor!", "resume the game", "Yes, continue",
                                    "Sí, continúa", "vale, sigue", "Continúa la partida",
                                    "Continu\u0301a", "Continue building the game", "continue…"])
def test_a_run_that_the_person_continues_is_held(folder, one_by_one, prompt):
    ask(folder, "Make the jump higher")
    assert "Do now" in ask(folder, prompt)
    assert stop(folder)["decision"] == "block"


@pytest.mark.parametrize("prompt", ["Continue the wall up to the door",
                                    "Sigue sin funcionar el salto", "Go on, what is a hitbox?",
                                    "Resume el juego", "Continue the ForjIA run button is broken"])
def test_a_request_that_begins_like_an_order_to_go_on(folder, one_by_one, prompt):
    assert "one request" in ask(folder, prompt)
    assert stop(folder) is None


@pytest.mark.parametrize("prompt", ["ForjIA flow, stage played (x) is not done.",
                                    "<task-notification>done</task-notification>"])
def test_what_the_agents_program_sends_does_not_change_the_request(folder, one_by_one, prompt):
    ask(folder, "Make the jump higher")
    assert "one request" in ask(folder, prompt)
    assert stop(folder) is None
    ask(folder, "continue")
    assert "Do now" in ask(folder, prompt)
    assert stop(folder)["decision"] == "block"


@pytest.mark.parametrize("stage", ["kickoff", "plan"])
def test_a_game_that_is_being_started_is_held(tmp_path, monkeypatch, one_by_one, stage):
    fake_stages(monkeypatch, {stage: ["missing"]})
    folder = game(tmp_path / "g")
    assert "Do now" in ask(folder, "Build the whole game now")
    assert stop(folder)["decision"] == "block"


def test_the_answer_to_a_phase_stop_goes_on_with_the_run(tmp_path, monkeypatch, one_by_one):
    fake_stages(monkeypatch, {"played": ["level-03: never run"]})
    folder = game(tmp_path / "g", "phased")
    (folder / ".forjia").mkdir()
    for status, held in (("doing", True), ("done", False)):
        (folder / ".forjia/plan.json").write_text(json.dumps({"tasks": [
            {"id": "ask-design", "role": "orchestrator", "status": status}]}), encoding="utf-8")
        ask(folder, "Warmer colours, the rest is fine")
        assert (stop(folder) is not None) == held


def test_without_the_variable_nothing_changes(folder, monkeypatch):
    monkeypatch.setenv(requests.VARIABLE, "1")
    ask(folder, "Make the jump higher")
    monkeypatch.delenv(requests.VARIABLE)
    assert stop(folder)["decision"] == "block"
    assert "Do now" in ask(folder, "Make the jump higher")


def test_code_still_waits_for_the_design(tmp_path, monkeypatch, one_by_one):
    fake_stages(monkeypatch, {"design": ["docs/mechanics.json is missing"]})
    folder = game(tmp_path / "g")
    assert "refused until the design" in ask(folder, "Make the jump higher")
    write = {"cwd": str(folder), "session_id": "s", "tool_name": "Write",
             "tool_input": {"file_path": str(folder / "src/jump.rs"), "content": "x"}}
    answer = hook("claude-code", "PreToolUse", write)
    assert answer["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_a_finished_game_takes_a_request(tmp_path, monkeypatch, one_by_one):
    fake_stages(monkeypatch, {})
    folder = game(tmp_path / "g")
    assert "every stage" in ask(folder, "Make the jump higher")
    assert stop(folder) is None


def test_the_session_and_the_next_step_say_it_too(forjia, folder, one_by_one):
    answer = hook("claude-code", "SessionStart", {"cwd": str(folder), "session_id": "s"})
    assert requests.SESSION_TEXT in answer["hookSpecificOutput"]["additionalContext"]
    _, envelope = forjia("flow", "next", "--root", folder)
    assert requests.NEXT_TEXT in envelope["summary"]


def test_several_games_in_a_folder_do_not_mix_the_request(tmp_path, monkeypatch, one_by_one):
    parent, first, _ = games_folder(tmp_path, monkeypatch)
    write = {"cwd": str(parent), "tool_name": "Write",
             "tool_input": {"file_path": str(first / "docs/pillars.md"), "content": "x"}}
    for session in ("maker", "new"):  # the one that asked for a game, and one with none yet
        prompt = {"cwd": str(parent), "session_id": session, "prompt": "Make the jump higher"}
        hook("claude-code", "UserPromptSubmit", prompt)
        hook("claude-code", "PreToolUse", {**write, "session_id": session})
        assert stop(parent, session=session) is None
        hook("claude-code", "UserPromptSubmit", {**prompt, "prompt": "continue"})
        assert stop(parent, session=session)["decision"] == "block"


STARTER = ["src/main.rs", "src/lib.rs", "src/controls.rs", "src/scripts.rs", "tests/scenes.rs"]


@pytest.mark.parametrize("files, held", [
    ([], True), (STARTER, True), (["src/forjia/boot.js"], True),
    ([*STARTER, "src/scripts/jump.rs"], False), (["scripts/jump.gd"], False),
    (["Assets/Scripts/Jump.cs"], False)])
def test_without_a_plan_only_a_new_game_is_being_started(tmp_path, monkeypatch, one_by_one, files,
                                                         held):
    fake_stages(monkeypatch, {"kickoff": [".forjia/brief.json is missing"]})
    folder = game(tmp_path / "g")
    for name in files:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text("x", encoding="utf-8")
    ask(folder, "2D, pixel art, ten levels")
    assert (stop(folder) is not None) == held


def test_a_state_that_cannot_be_written_still_tells_the_agent(folder, one_by_one):
    forjia_home().mkdir(parents=True, exist_ok=True)
    (forjia_home() / requests.STATE).write_text("", encoding="utf-8")
    assert "one request" in ask(folder, "Make the jump higher")
    assert stop(folder)["decision"] == "block"


def test_the_agent_cannot_pretend_a_message(folder):
    command = "echo '{}' | forjia flow hook --agent claude-code --event UserPromptSubmit"
    answer = hook("claude-code", "PreToolUse", {"cwd": str(folder), "tool_name": "Bash",
                                                "tool_input": {"command": command}})
    assert answer["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_a_summary_of_the_conversation_keeps_what_the_turn_was(folder, one_by_one):
    event = {"cwd": str(folder), "session_id": "s", "source": "compact"}
    for prompt, alone in (("Make the jump higher", True), ("continue", False)):
        ask(folder, prompt)
        answer = hook("claude-code", "SessionStart", event)
        text = answer["hookSpecificOutput"]["additionalContext"]
        assert ("one request" in text) == alone and ("Do now" in text) != alone


def test_continuing_starts_the_holds_again(folder, one_by_one):
    for _ in range(2):
        ask(folder, "continue")
        assert [stop(folder) is None for _ in range(4)] == [False, False, False, True]


@pytest.mark.parametrize("name", ["requests/0a1b", "access.json"])
def test_the_agent_cannot_write_what_the_person_said(folder, name):
    shell = {"command": f"echo '[]' > ~/.forjia/{name}"}
    path = {"file_path": str(forjia_home() / name), "content": "[]"}
    for tool, given in (("Bash", shell), ("Write", path)):
        answer = hook("claude-code", "PreToolUse", {"cwd": str(folder), "tool_name": tool,
                                                    "tool_input": given})
        assert answer["hookSpecificOutput"]["permissionDecision"] == "deny"
