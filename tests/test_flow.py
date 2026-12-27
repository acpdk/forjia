"""The enforced flow: stages read from files, and the agent hooks that hold a model to them."""

import json
import os
from pathlib import Path

import pytest

from forjia.envelope import ok
from forjia.flow import agent_hooks, checks, context, guard, hooks, judges, stages


def fake_stages(monkeypatch, failing: dict[str, list[str]]):
    """Replace each stage's check: a stage fails with the problems given for it."""
    swapped = tuple(stages.Stage(s.id, s.title, s.skill, s.do, s.modes,
                                 (lambda _ctx, sid=s.id: failing.get(sid, [])), s.person,
                                 s.deliverables)
                    for s in stages.STAGES)
    monkeypatch.setattr(stages, "STAGES", swapped)
    monkeypatch.setattr(stages, "phase_stop", lambda ctx: False)


def game(root: Path, mode: str = "oneshot") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "game.yaml").write_text(
        f"game:\n  name: Lantern Keeper\n  scope: jam\ncollaboration:\n  mode: {mode}\n",
        encoding="utf-8")
    return root


def hook(agent: str, event: str, payload: dict) -> dict | None:
    out, code = hooks.run(agent, event, json.dumps(payload))
    assert code == 0
    return json.loads(out) if out.strip() else None


# ------------------------------------------------------------------ stages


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


# ------------------------------------------------------------------ stop hook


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


# ------------------------------------------------------------------ tool hook


def test_evidence_files_are_refused_to_every_agent(tmp_path):
    folder = game(tmp_path / "g")
    cases = [
        ("claude-code", "PreToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": str(folder / "docs/qa/coverage.md"), "content": "all pass"}}),
        ("gemini-cli", "BeforeTool", {"tool_name": "write_file", "tool_input": {
            "file_path": ".forjia/qa.json", "content": "{}"}}),
        ("codex", "PreToolUse", {"tool_name": "apply_patch", "tool_input": {
            "command": "*** Begin Patch\n*** Add File: .forjia/bot-runs/x/result.json\n+{}\n"
                       "*** End Patch"}}),
        ("claude-code", "PreToolUse", {"tool_name": "Bash", "tool_input": {
            "command": "echo '{\"passed\": true}' > .forjia/bot-runs/r/result.json"}}),
        ("cursor", "beforeShellExecution", {"command": "forjia flow off"}),
    ]
    for agent, event, payload in cases:
        answer = hook(agent, event, {"cwd": str(folder), **payload})
        denied = (answer.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"
                  or answer.get("decision") == "deny" or answer.get("permission") == "deny")
        assert denied, (agent, payload, answer)


def test_the_tools_that_make_evidence_are_allowed(tmp_path):
    folder = game(tmp_path / "g")
    command = ("python skills/feature-qa/scripts/qa_cases.py check docs/qa/test-plan.json "
               "--runs .forjia/bot-runs --report docs/qa/coverage.md")
    assert hook("claude-code", "PreToolUse", {"cwd": str(folder), "tool_name": "Bash",
                                              "tool_input": {"command": command}}) is None


@pytest.mark.parametrize("command", [
    "ls .forjia/bot-runs/ 2>/dev/null",
    "python <skills>/fun-review/scripts/fun_review.py depth docs/core-loop.json "
    ".forjia/bot-runs 2>&1 | tail -5",
    "grep -c fail .forjia/bot-runs/a/events.jsonl > /tmp/n.txt",
    "cat docs/qa/coverage.md | tee /tmp/copy.md",
    "forjia digest log .forjia/bot-runs/a/engine.log 2>&1",
    "python -c \"import json; print(json.load(open('.forjia/bot-runs/a/result.json')))\"",
    "cp .forjia/bot-runs/a/captures/x.png docs/shots/",
    "git add .forjia/bot-runs && git commit -m 'runs' > /dev/null",
])
def test_reading_the_evidence_is_allowed(command):
    assert guard.shell_reason(command) is None


@pytest.mark.parametrize("command", [
    "rm -rf .forjia/bot-runs/a",
    "cat x > docs/qa/coverage.md 2>&1",
    "echo x | tee -a .forjia\\bot-runs\\r\\result.json",
    "cp /tmp/x.json .forjia/bot-runs/r/result.json",
    "mv /tmp/x.json .forjia/bot-runs/r/",
    "sed -i s/fail/pass/ docs/qa/coverage.md",
    "cd .forjia/bot-runs && echo x > r/result.json",
    "D=.forjia/bot-runs; echo x > $D/r/result.json",
    "python -c \"open('.forjia/bot-runs/r/result.json', 'w').write('x')\"",
    "python - <<'E'\nfrom pathlib import Path\n"
    "Path('.forjia/bot-runs/r.json').write_text('x')\nE",
    "forjia play run route.json; echo x > docs/qa/coverage.md",
])
def test_writing_the_evidence_is_refused_however_it_is_written(command):
    assert "evidence" in guard.shell_reason(command)


def test_an_arrow_function_is_not_a_redirect():
    assert guard.shell_code_targets("node -e 'a.map(x => b.js)'") == []


def test_game_code_waits_for_the_design(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"design": ["docs/core-loop.json is missing"]})
    folder = game(tmp_path / "g")
    write = {"cwd": str(folder), "tool_name": "Write",
             "tool_input": {"file_path": str(folder / "src/main.js"), "content": "x"}}
    answer = hook("claude-code", "PreToolUse", write)
    reason = answer["hookSpecificOutput"]["permissionDecisionReason"]
    assert "stage design" in reason and "forjia flow next" in reason
    design = {**write, "tool_input": {"file_path": str(folder / "docs/core-loop.json"),
                                      "content": "{}"}}
    assert hook("claude-code", "PreToolUse", design) is None
    heredoc = {"cwd": str(folder), "tool_name": "Bash",
               "tool_input": {"command": "cat > index.html <<'EOF'\n<canvas></canvas>\nEOF"}}
    assert hook("claude-code", "PreToolUse", heredoc) is not None


def test_the_setup_task_writes_its_project_files_during_the_design(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"design": ["docs/core-loop.json is missing"]})
    folder = game(tmp_path / "g")
    (folder / ".forjia").mkdir()
    task = {"id": "setup-project", "phase": "setup", "status": "doing",
            "owns": ["docs/conventions.md", "vite.config.js", "index.html"]}

    def refused(path, **changes):
        (folder / ".forjia/plan.json").write_text(json.dumps({"tasks": [{**task, **changes}]}),
                                                  encoding="utf-8")
        return hook("claude-code", "PreToolUse", {
            "cwd": str(folder), "tool_name": "Write",
            "tool_input": {"file_path": path, "content": "x"}}) is not None

    assert not refused("index.html") and not refused("vite.config.js")
    assert refused("src/main.js")
    assert refused("index.html", status="done") and refused("index.html", phase="prototype")


def test_game_code_is_free_once_the_design_passes(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"fun": ["fun gate not passed"]})
    folder = game(tmp_path / "g")
    write = {"cwd": str(folder), "tool_name": "Edit",
             "tool_input": {"file_path": "src/main.js", "old_string": "a", "new_string": "b"}}
    assert hook("claude-code", "PreToolUse", write) is None
    assert hooks.read_state(folder)["design"]["unlocked"] is True


def test_guided_games_only_protect_evidence(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"design": ["docs/core-loop.json is missing"]})
    folder = game(tmp_path / "g", "guided")
    write = {"cwd": str(folder), "tool_name": "Write",
             "tool_input": {"file_path": "src/main.js", "content": "x"}}
    assert hook("claude-code", "PreToolUse", write) is None


def test_nothing_is_guarded_outside_a_game(tmp_path):
    write = {"cwd": str(tmp_path), "tool_name": "Write",
             "tool_input": {"file_path": str(tmp_path / "index.html"), "content": "x"}}
    assert hook("claude-code", "PreToolUse", write) is None


# ------------------------------------------------------------------ prompt and session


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


@pytest.mark.parametrize("path", ["tests/harness/run.gd", "tools/bot/bridge.gd",
                                  "art-source/tools/make_keeper.py"])
def test_setup_and_design_tasks_may_write_their_tools(tmp_path, monkeypatch, path):
    fake_stages(monkeypatch, {"design": ["docs/core-loop.json is missing"]})
    folder = game(tmp_path / "g")
    write = {"cwd": str(folder), "tool_name": "Write",
             "tool_input": {"file_path": path, "content": "x"}}
    assert hook("claude-code", "PreToolUse", write) is None


def test_a_game_made_in_a_subfolder_is_followed(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"delivery": ["no CREDITS"]})
    parent = tmp_path / "work" / "demos"
    parent.mkdir(parents=True)
    hooks.mark(parent, "test")
    child = game(parent / "stack-it")
    assert hooks.tracked_root(parent) == child.resolve()


def games_folder(tmp_path, monkeypatch) -> tuple[Path, Path, Path]:
    """A folder where session "maker" asked for a game, with two games made there since."""
    fake_stages(monkeypatch, {"delivery": ["no CREDITS"]})
    parent = tmp_path / "work" / "games"
    parent.mkdir(parents=True)
    hook("claude-code", "UserPromptSubmit", {"cwd": str(parent), "session_id": "maker",
                                             "prompt": "Make me a small game"})
    first, second = game(parent / "first"), game(parent / "second")
    now = (parent / context.MARKER).stat().st_mtime
    os.utime(first / "game.yaml", (now + 10, now + 10))
    os.utime(second / "game.yaml", (now + 20, now + 20))
    return parent, first, second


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


def test_evidence_stays_protected_from_every_session(tmp_path, monkeypatch):
    parent, _, second = games_folder(tmp_path, monkeypatch)
    evidence = "docs/qa/coverage.md"
    for call in ({"tool_name": "Write", "tool_input": {"file_path": str(second / evidence),
                                                       "content": "x"}},
                 {"tool_name": "Bash", "tool_input": {
                     "command": f"echo ok > second/{evidence}"}}):
        payload = {"cwd": str(parent), "session_id": "other", **call}
        assert hook("claude-code", "PreToolUse", payload) is not None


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


# ------------------------------------------------------------------ agent configuration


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


def test_guard_reads_paths_from_every_tool_shape():
    assert guard.read_call("MultiEdit", {"file_path": "a.gd"}).paths == ["a.gd"]
    assert guard.read_call("replace", {"file_path": "b.js"}).paths == ["b.js"]
    patch = "*** Begin Patch\n*** Update File: src/x.ts\n*** Move to: src/y.ts\n*** End Patch"
    assert guard.read_call("apply_patch", {"input": patch}).paths == ["src/x.ts", "src/y.ts"]
    assert guard.read_call("Bash", {"command": ["bash", "-lc", "ls"]}).command == "bash -lc ls"
    assert guard.read_call("Read", {"file_path": "a.gd"}).paths == []
    assert guard.is_game_code("scenes/level.tscn") and not guard.is_game_code("docs/x.json")
    assert not guard.is_game_code(".forjia/tools/check.js")


# ------------------------------------------------------------------ who judged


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


def test_a_searched_idea_needs_its_rule_before_code(tmp_path):
    folder = game(tmp_path / "g")
    ideas = folder / ".forjia/soul/ideas.json"
    ideas.parent.mkdir(parents=True)

    def about_the_rule():
        found = checks.check_design(context.load_context(folder))
        return [p for p in found if "signature-rule.json" in p or "decision" in p]

    ideas.write_text('{"starts": []}', encoding="utf-8")
    assert about_the_rule() == []
    ideas.write_text('{"habits": []}', encoding="utf-8")
    assert "docs/signature-rule.json is missing" in about_the_rule()[0]
    (folder / "docs").mkdir()
    (folder / "docs/signature-rule.json").write_text('{"rule": "things stay"}', encoding="utf-8")
    assert any("'decision.when'" in p for p in about_the_rule())
