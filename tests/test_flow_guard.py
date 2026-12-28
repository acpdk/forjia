"""The tool hook: evidence nobody writes by hand, and code that waits for the design."""

import json

import pytest

from flow_games import fake_stages, game, games_folder, hook
from forjia.flow import checks, context, guard, hooks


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


@pytest.mark.parametrize("path", ["tests/harness/run.gd", "tools/bot/bridge.gd",
                                  "art-source/tools/make_keeper.py"])
def test_setup_and_design_tasks_may_write_their_tools(tmp_path, monkeypatch, path):
    fake_stages(monkeypatch, {"design": ["docs/core-loop.json is missing"]})
    folder = game(tmp_path / "g")
    write = {"cwd": str(folder), "tool_name": "Write",
             "tool_input": {"file_path": path, "content": "x"}}
    assert hook("claude-code", "PreToolUse", write) is None


def test_evidence_stays_protected_from_every_session(tmp_path, monkeypatch):
    parent, _, second = games_folder(tmp_path, monkeypatch)
    evidence = "docs/qa/coverage.md"
    for call in ({"tool_name": "Write", "tool_input": {"file_path": str(second / evidence),
                                                       "content": "x"}},
                 {"tool_name": "Bash", "tool_input": {
                     "command": f"echo ok > second/{evidence}"}}):
        payload = {"cwd": str(parent), "session_id": "other", **call}
        assert hook("claude-code", "PreToolUse", payload) is not None


def test_guard_reads_paths_from_every_tool_shape():
    assert guard.read_call("MultiEdit", {"file_path": "a.gd"}).paths == ["a.gd"]
    assert guard.read_call("replace", {"file_path": "b.js"}).paths == ["b.js"]
    patch = "*** Begin Patch\n*** Update File: src/x.ts\n*** Move to: src/y.ts\n*** End Patch"
    assert guard.read_call("apply_patch", {"input": patch}).paths == ["src/x.ts", "src/y.ts"]
    assert guard.read_call("Bash", {"command": ["bash", "-lc", "ls"]}).command == "bash -lc ls"
    assert guard.read_call("Read", {"file_path": "a.gd"}).paths == []
    assert guard.is_game_code("scenes/level.tscn") and not guard.is_game_code("docs/x.json")
    assert not guard.is_game_code(".forjia/tools/check.js")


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
