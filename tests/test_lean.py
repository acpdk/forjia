"""Token-saving tools: log and test digests, reduced captures, project map, cached checks and
the token meter."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from forjia.lean.estimate import image_tokens

JUNIT = """<?xml version="1.0"?>
<testsuites><testsuite name="player">
 <testcase classname="player" name="jumps" time="0.2"/>
 <testcase classname="player" name="lands" time="1.5">
  <failure message="expected 0 got 3">at res://tests/test_player.gd:42</failure></testcase>
 <testcase classname="player" name="later"><skipped/></testcase>
</testsuite></testsuites>"""
NUNIT = """<test-run><test-suite><test-case fullname="Game.Door.Opens" result="Passed"
 duration="0.1"/><test-case fullname="Game.Door.Locks" result="Failed" duration="0.3">
 <failure><message>Expected True</message><stack-trace>at Door.cs:17</stack-trace></failure>
 </test-case></test-suite></test-run>"""


def project(tmp_path: Path) -> Path:
    root = tmp_path / "game"
    root.mkdir()
    (root / "game.yaml").write_text("game:\n  name: lantern-keeper\n", encoding="utf-8")
    return root


def test_log_digest_groups_repeats_and_keeps_context(tmp_path, forjia):
    log = tmp_path / "godot.log"
    lines = []
    for i in range(300):
        lines += [f"[2026.12.19-10.00.{i:02d}:001][{i:3d}]LogTemp: Error: Null at 0x7f{i:04x}",
                  "ERROR: Cannot load res://missing.png", f"   at: load (main.gd:{i})",
                  f"frame {i}"]
    lines.append("WARNING: deprecated call")
    log.write_text("\n".join(lines), encoding="utf-8")
    code, envelope = forjia("digest", "log", log)
    data = envelope["data"]
    assert code == 1 and data["unique_errors"] == 2 and data["unique_warnings"] == 1
    assert [g["count"] for g in data["groups"]] == [300, 300, 1]
    assert data["groups"][1]["context"].startswith("at: load")
    assert "lines" not in data["groups"][0]
    assert data["tokens"]["saved_share"] > 0.9
    code, envelope = forjia("digest", "log", log, "--full")
    assert len(envelope["data"]["groups"][0]["lines"]) == 300


def test_log_digest_clean_log_passes(tmp_path, forjia):
    log = tmp_path / "ok.log"
    log.write_text("Godot Engine v4.8\nLoaded scene\n", encoding="utf-8")
    code, envelope = forjia("digest", "log", log)
    assert code == 0 and envelope["data"]["groups"] == []


def test_tests_digest_reads_junit_nunit_and_unreal(tmp_path, forjia):
    (tmp_path / "junit.xml").write_text(JUNIT, encoding="utf-8")
    (tmp_path / "nunit.xml").write_text(NUNIT, encoding="utf-8")
    (tmp_path / "index.json").write_text(json.dumps({"tests": [
        {"fullTestPath": "Game.Quest.Finish", "state": "Fail", "entries": [
            {"event": {"type": "Error", "message": "Quest stuck"}, "filename": "Q.cpp",
             "lineNumber": 9}]},
        {"fullTestPath": "Game.Quest.Start", "state": "Success", "entries": []}]}),
        encoding="utf-8")
    code, envelope = forjia("digest", "tests", tmp_path / "junit.xml", tmp_path / "nunit.xml",
                            tmp_path / "index.json")
    data = envelope["data"]
    assert code == 1
    assert (data["passed"], data["failed"], data["skipped"]) == (3, 3, 1)
    assert data["formats"] == ["junit", "nunit", "unreal"]
    first = data["failures"][0]
    assert first == {"name": "player.lands", "message": "expected 0 got 3",
                     "location": "res://tests/test_player.gd:42"}
    assert data["slowest"][0]["name"] == "player.lands"


def test_tests_digest_zero_tests_and_dtd_are_refused(tmp_path, forjia):
    (tmp_path / "empty.xml").write_text("<testsuites/>", encoding="utf-8")
    code, envelope = forjia("digest", "tests", tmp_path / "empty.xml")
    assert code == 1 and "zero tests" in envelope["data"]["problems"][-1]
    (tmp_path / "dtd.xml").write_text('<!DOCTYPE x [<!ENTITY a "b">]><testsuites/>',
                                      encoding="utf-8")
    code, _ = forjia("digest", "tests", tmp_path / "dtd.xml")
    assert code == 2


def test_image_tokens_follow_the_patch_formula():
    assert image_tokens(1280, 720) == 46 * 26
    assert image_tokens(768, 432) == 28 * 16
    assert image_tokens(8000, 8000) <= 4784


def test_shot_reduce_skips_unchanged_and_flags_flat(tmp_path, forjia):
    Image = pytest.importorskip("PIL.Image")
    shots = tmp_path / "shots"
    shots.mkdir()
    gradient = Image.linear_gradient("L").resize((1280, 720)).convert("RGB")
    gradient.save(shots / "level-01.png")
    Image.new("RGB", (1280, 720), (0, 0, 0)).save(shots / "black.png")
    out = tmp_path / "small"
    code, envelope = forjia("shot", "reduce", shots, "--out", out)
    data = envelope["data"]
    assert code == 1 and data["flat"] == ["black.png"]
    kept = {k["name"]: k for k in data["kept"]}
    assert kept["level-01.png"]["size"] == [768, 432]
    assert data["tokens"]["sent_est"] < data["tokens"]["full_size_est"]
    code, envelope = forjia("shot", "reduce", shots / "level-01.png", "--out", out)
    assert code == 0 and envelope["data"]["skipped_unchanged"][0]["name"] == "level-01.png"
    gradient.rotate(90).save(shots / "level-01.png")
    code, envelope = forjia("shot", "reduce", shots / "level-01.png", "--out", out)
    assert envelope["data"]["kept"][0]["name"] == "level-01.png"


def test_shot_reduce_dry_run_writes_nothing(tmp_path, forjia):
    Image = pytest.importorskip("PIL.Image")
    Image.linear_gradient("L").save(tmp_path / "a.png")
    code, _ = forjia("shot", "reduce", tmp_path / "a.png", "--out", tmp_path / "o",
                            "--dry-run")
    assert code == 0 and not (tmp_path / "o").exists()


def test_map_indexes_symbols_refreshes_only_changes_and_finds(tmp_path, forjia, monkeypatch):
    root = project(tmp_path)
    (root / "scripts").mkdir()
    (root / "scripts" / "player.gd").write_text(
        "class_name Player\nextends CharacterBody2D\nsignal died\nfunc jump():\n\tpass\n",
        encoding="utf-8")
    (root / "levels").mkdir()
    (root / "levels" / "l1.tscn").write_text(
        '[ext_resource type="Script" path="res://scripts/player.gd" id="1"]\n'
        '[node name="Level1" type="Node2D"]\n[node name="Player" parent="."]\n',
        encoding="utf-8")
    (root / "node_modules").mkdir()
    (root / "node_modules" / "x.js").write_text("function hidden(){}", encoding="utf-8")
    monkeypatch.chdir(root)
    code, envelope = forjia("map", "--find", "jump")
    assert code == 0 and envelope["data"]["found"][0]["path"] == "scripts/player.gd"
    saved = json.loads((root / ".forjia" / "map.json").read_text(encoding="utf-8"))
    by_path = {f["path"]: f for f in saved["files"]}
    assert "node_modules/x.js" not in by_path
    assert by_path["scripts/player.gd"]["class"] == ["Player"]
    assert by_path["scripts/player.gd"]["signal"] == ["died"]
    assert by_path["levels/l1.tscn"]["root"] == "Level1:Node2D"
    assert by_path["levels/l1.tscn"]["uses"] == ["res://scripts/player.gd"]
    code, envelope = forjia("map")
    assert envelope["data"]["refreshed"] == 0


def test_map_dry_run_writes_nothing(tmp_path, forjia, monkeypatch):
    root = project(tmp_path)
    monkeypatch.chdir(root)
    code, _ = forjia("map", "--dry-run")
    assert code == 0 and not (root / ".forjia").exists()


def test_cache_run_reuses_a_pass_and_never_caches_a_failure(tmp_path, forjia, monkeypatch):
    root = project(tmp_path)
    monkeypatch.chdir(root)
    data_file = root / "input.txt"
    data_file.write_text("one", encoding="utf-8")
    counter = root / "count.txt"
    script = root / "check.py"
    script.write_text(
        "import pathlib, sys\np = pathlib.Path(sys.argv[1])\n"
        "p.write_text(str(int(p.read_text() or 0) + 1) if p.exists() else '1')\n"
        "sys.exit(int(pathlib.Path(sys.argv[2]).read_text() == 'bad'))\n", encoding="utf-8")
    command = ["--", sys.executable, script, counter, data_file]
    code, envelope = forjia("cache", "run", "demo", "--input", data_file, *command)
    assert code == 0 and envelope["data"]["cached"] is False
    code, envelope = forjia("cache", "run", "demo", "--input", data_file, *command)
    assert code == 0 and envelope["data"]["cached"] is True
    assert counter.read_text() == "1"
    data_file.write_text("bad", encoding="utf-8")
    code, _ = forjia("cache", "run", "demo", "--input", data_file, *command)
    code, _ = forjia("cache", "run", "demo", "--input", data_file, *command)
    assert code == 1 and counter.read_text() == "3"
    code, envelope = forjia("cache", "status")
    assert envelope["data"]["checks"][0]["tag"] == "demo"


def test_cache_run_needs_inputs_and_a_safe_tag(tmp_path, forjia):
    code, _ = forjia("cache", "run", "../x", "--input", tmp_path, "--", "echo")
    assert code == 2
    code, _ = forjia("cache", "run", "ok", "--", "echo")
    assert code == 2


def test_tokens_meter_compares_phases_with_the_budget(tmp_path, forjia, monkeypatch):
    root = project(tmp_path)
    monkeypatch.chdir(root)
    state = root / ".forjia"
    state.mkdir()
    (state / "brief.json").write_text(json.dumps({"budget": "min"}), encoding="utf-8")
    (state / "plan.json").write_text(json.dumps({"tasks": [
        {"id": "pillars", "phase": "design"}, {"id": "level-01", "phase": "production"},
        {"id": "level-02", "phase": "production"}]}), encoding="utf-8")
    code, envelope = forjia("tokens", "add", "--task", "pillars", "--input", "100000",
                            "--output", "20000", "--cache-read", "500000")
    assert code == 0 and envelope["data"]["entry"]["phase"] == "design"
    code, envelope = forjia("tokens", "report")
    assert code == 0 and envelope["data"]["phases"][0]["state"] == "warn"
    forjia("tokens", "add", "--task", "pillars", "--output", "100000", "--role", "reviewer")
    code, envelope = forjia("tokens", "report")
    assert code == 1 and envelope["data"]["over_tasks"][0]["task"] == "pillars"
    assert envelope["data"]["task_allowance"] == 200_000
    code, envelope = forjia("tokens", "report", "--budget", "max", "--full")
    assert code == 0 and len(envelope["data"]["log"]) == 2


def test_tokens_estimate_and_dry_run(tmp_path, forjia, monkeypatch):
    root = project(tmp_path)
    monkeypatch.chdir(root)
    prompt = root / "prompt.txt"
    prompt.write_text("x" * 4000, encoding="utf-8")
    code, envelope = forjia("tokens", "add", "--task", "t", "--estimate-from", prompt,
                            "--dry-run")
    assert code == 0 and envelope["data"]["entry"]["input"] == 1000
    assert envelope["data"]["entry"]["estimated"] is True
    assert not (root / ".forjia" / "tokens.jsonl").exists()
    code, _ = forjia("tokens", "add", "--task", "t")
    assert code == 2


AGENT = """import json, pathlib, sys
plan = pathlib.Path('.forjia/plan.json')
data = json.loads(plan.read_text())
for task in data['tasks']:
    if task['status'] == 'todo' and 'stall' not in sys.argv:
        task['status'] = 'done'
        break
plan.write_text(json.dumps(data))
sys.exit(1)  # a crash: the supervisor must start a new session anyway
"""


def _run_with_plan(tmp_path, monkeypatch, tasks: int) -> Path:
    root = project(tmp_path)
    monkeypatch.chdir(root)
    (root / ".forjia").mkdir()
    (root / ".forjia" / "plan.json").write_text(json.dumps({"tasks": [
        {"id": f"t{i}", "status": "todo"} for i in range(tasks)]}), encoding="utf-8")
    (root / "agent.py").write_text(AGENT, encoding="utf-8")
    return root


def test_supervise_restarts_until_the_plan_is_complete(tmp_path, monkeypatch):
    from forjia.lean.supervise import supervise

    root = _run_with_plan(tmp_path, monkeypatch, 3)
    pauses = []
    envelope = supervise(None, [sys.executable, "agent.py", "{prompt}"], sleep=pauses.append)
    assert envelope.ok and len(envelope.data["sessions"]) == 3
    assert pauses == [30, 30]
    assert len((root / ".forjia" / "supervisor.jsonl").read_text().splitlines()) == 3
    assert not (root / ".forjia" / "supervisor.lock").exists()


def test_supervise_stops_when_sessions_make_no_progress(tmp_path, monkeypatch):
    from forjia.lean.supervise import supervise

    _run_with_plan(tmp_path, monkeypatch, 2)
    pauses = []
    envelope = supervise(None, [sys.executable, "agent.py", "stall", "{prompt}"], stall=3,
                         sleep=pauses.append)
    assert not envelope.ok and len(envelope.data["sessions"]) == 3
    assert pauses == [30, 60]


def test_supervise_dry_run_lock_and_prompt_placeholder(tmp_path, monkeypatch, forjia):
    root = _run_with_plan(tmp_path, monkeypatch, 1)
    code, envelope = forjia("supervise", "--dry-run", "--", sys.executable, "agent.py",
                            "{prompt}")
    assert code == 0 and "game-orchestrator" in envelope["data"]["command"][-1]
    assert json.loads((root / ".forjia" / "plan.json").read_text())["tasks"][0]["status"] == \
        "todo"
    code, _ = forjia("supervise", "--dry-run", "--", sys.executable, "agent.py")
    assert code == 2
    import os

    (root / ".forjia" / "supervisor.lock").write_text(str(os.getpid()), encoding="utf-8")
    code, envelope = forjia("supervise", "--", sys.executable, "agent.py", "{prompt}")
    assert code == 2 and "Another supervisor" in envelope["summary"]


def test_cache_run_runs_again_when_its_script_or_its_record_changes(tmp_path, forjia,
                                                                    monkeypatch):
    root = project(tmp_path)
    monkeypatch.chdir(root)
    data_file, script = root / "input.txt", root / "check.py"
    data_file.write_text("one", encoding="utf-8")
    script.write_text("print('old rule')\n", encoding="utf-8")
    command = ("cache", "run", "rule", "--input", data_file, "--", sys.executable, script)
    assert forjia(*command)[1]["data"]["cached"] is False
    assert forjia(*command)[1]["data"]["cached"] is True
    script.write_text("import sys\nsys.exit(1)\n", encoding="utf-8")  # an updated skill
    assert forjia(*command)[0] == 1
    script.write_text("print('old rule')\n", encoding="utf-8")
    (root / ".forjia/cache/runs/rule.json").write_text('{"key": ', encoding="utf-8")
    code, envelope = forjia(*command)
    assert code == 0 and envelope["data"]["cached"] is False


def test_map_steps_over_a_broken_link(tmp_path, forjia, monkeypatch):
    root = project(tmp_path)
    monkeypatch.chdir(root)
    try:
        (root / "gone.png").symlink_to(root / "nowhere.png")
    except OSError:
        pytest.skip("symlinks are not available here")
    code, envelope = forjia("map")
    assert code == 0, envelope


def test_a_second_supervise_keeps_the_logs_of_the_first(tmp_path, monkeypatch):
    from forjia.lean.supervise import supervise

    root = _run_with_plan(tmp_path, monkeypatch, 4)
    command = [sys.executable, "agent.py", "{prompt}"]
    supervise(None, command, max_sessions=2, sleep=lambda _s: None)
    envelope = supervise(None, command, max_sessions=1, sleep=lambda _s: None)
    assert [s["session"] for s in envelope.data["sessions"]] == [3]
    assert len(list((root / ".forjia/logs").glob("session-*.log"))) == 3


def test_supervise_starts_the_program_that_was_found(tmp_path, monkeypatch):
    # Windows finds claude.cmd on the PATH but does not start it by the bare name.
    from forjia.lean import supervise as module

    _run_with_plan(tmp_path, monkeypatch, 1)
    monkeypatch.setattr(module, "which", lambda _name: sys.executable)
    envelope = module.supervise(None, ["someagent", "agent.py", "{prompt}"],
                                sleep=lambda _s: None)
    assert envelope.ok
