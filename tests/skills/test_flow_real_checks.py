"""`forjia flow` runs the skills' real check scripts: a finished delivery fixture passes the
depth and delivery stages, and a wow demo with no progression fails depth."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from delivery_project import DESIGN, make_project, write

from forjia.flow import checks, context, hooks, stages


def every_stage(root):
    result = stages.evaluate(context.load_context(root), every=True)
    return {row["id"]: row for row in result["stages"]}


def test_depth_and_delivery_pass_on_a_finished_game(tmp_path):
    root = make_project(tmp_path / "game")
    rows = every_stage(root)
    assert rows["depth"]["state"] == "passed", rows["depth"]
    assert rows["delivery"]["state"] == "passed", rows["delivery"]
    assert rows["kickoff"]["state"] != "passed"  # the fixture has no brief: kickoff comes first


def test_a_wow_demo_fails_depth(tmp_path):
    root = make_project(tmp_path / "game")
    log = root / ".forjia/bot-runs/final-review/game/events.jsonl"
    kept = [line for line in log.read_text(encoding="utf-8").splitlines()
            if json.loads(line)["event"] != "context"]
    log.write_text("\n".join(kept) + "\n", encoding="utf-8")
    rows = every_stage(root)
    assert rows["depth"]["state"] == "failing"
    assert any("never appeared" in p for p in rows["depth"]["problems"])


def test_a_game_that_never_ends_is_held_at_the_ending_stage(tmp_path):
    root = make_project(tmp_path / "game")
    assert every_stage(root)["ending"]["state"] == "passed"
    log = root / ".forjia/bot-runs/final-review/game/events.jsonl"
    kept = [line for line in log.read_text(encoding="utf-8").splitlines()
            if json.loads(line)["event"] != "ending"]
    log.write_text("\n".join(kept) + "\n", encoding="utf-8")
    rows = every_stage(root)
    assert rows["depth"]["state"] == "passed" and rows["ending"]["state"] == "failing"
    assert rows["delivery"]["state"] == "failing"


def test_a_tech_demo_owes_only_what_it_shows(tmp_path):
    root = tmp_path / "g"
    (root / "docs").mkdir(parents=True)
    (root / "game.yaml").write_text("game:\n  name: water-test\n  deliverable: tech-demo\n"
                                    "collaboration:\n  mode: guided\n", encoding="utf-8")
    rows = every_stage(root)
    assert set(rows) == {"kickoff", "design", "ending", "delivery"}
    assert rows["design"]["problems"] == ["docs/completion.json is missing"]
    (root / "docs/completion.json").write_text(json.dumps(
        {"deliverable": "tech-demo", "shows": [
            {"id": "water", "what": "waves", "pass": "60 fps"}]}), encoding="utf-8")
    assert every_stage(root)["design"]["state"] == "passed"


# ------------------------------------------------------------------ a design older than a rule


def task(phase: str, status: str, **more) -> dict:
    return {"id": f"{phase}-task", "phase": phase, "status": status, "owns": [], **more}


@pytest.fixture
def older_design(tmp_path, monkeypatch) -> Path:
    """A phone browser game whose design passed before `browser_page`, the narrow reference phone
    and the states of the completion contract were asked for."""
    root = tmp_path / "g"
    plan = json.loads((DESIGN / "platform.json").read_text(encoding="utf-8"))
    phone = next(p for p in plan["profiles"] if p["device"] == "mobile")
    phone["resolutions"].remove(phone.pop("browser_page"))
    phone["reference_screen"] = {"resolution": "1080x2400", "dpi": 400}
    write(root / "docs/platform.json", {**plan, "profiles": [phone]})
    asked = {k: phone[k] for k in ("device", "orientation", "resolutions")}
    write(root / ".forjia/brief.json", {"targets": ["web"], "platform": {"profiles": [asked]}})
    write(root / "game.yaml", "game:\n  name: Lantern Keeper\n")
    write(root / "docs/completion.json", {"lose": {"screen": "lost"}})
    for name, key in (("mechanics", "mechanics"), ("menu-flow", "screens")):
        write(root / f"docs/{name}.json", {key: [{"id": "one"}]})
    for name in ("docs/core-loop.json", "docs/style-bible.md"):
        write(root / name, "{}")
    write(root / "docs/audio-map.json", {
        "states": [{"state": kind, "kind": kind, "music": f"{kind}.ogg"}
                   for kind in ("title", "play", "ending")],
        "events": [{"event": "jump", "sound": "jump.wav"}]})
    real, tried = checks.run_script, ("platform-profile", "audio-to-engine")
    monkeypatch.setattr(checks, "run_script", lambda ctx, skill, name, args:
                        real(ctx, skill, name, args) if skill in tried else [])
    monkeypatch.setattr(stages, "STAGES", tuple(
        replace(s, check=lambda _: []) if s.id in stages.BEFORE_TASKS else s
        for s in stages.STAGES))
    return root


def write_code(root: Path) -> dict | None:
    out, _ = hooks.run("claude-code", "PreToolUse", json.dumps(
        {"cwd": str(root), "tool_name": "Write",
         "tool_input": {"file_path": str(root / "src/scripts/player.js"), "content": "x"}}))
    return json.loads(out) if out else None


NEWER = ("browser_page", "432 dp wide", "lose.screen")


@pytest.mark.parametrize("tasks", [
    [task("design", "done"), task("production", "todo")],
    [task("design", "doing"), task("production", "done")]])  # a design task open again
def test_a_newer_design_rule_never_locks_the_code_of_a_game_being_built(older_design, tasks):
    write(older_design / ".forjia/plan.json", {"tasks": tasks})
    assert write_code(older_design) is None
    result = stages.evaluate(context.load_context(older_design))
    row = next(r for r in result["stages"] if r["id"] == "design")
    assert row["state"] == "passed" and result["current"]["id"] != "design"
    assert all(any(rule in w for w in result["later"]) for rule in NEWER), result["later"]
    assert "browser_page" in stages.brief_text(result)
    # a rule that the design did pass still locks
    write(older_design / "docs/audio-map.json", {"states": [], "events": []})
    assert write_code(older_design) is not None


def test_code_in_src_says_a_game_is_being_built_and_the_template_does_not(older_design):
    write(older_design / ".forjia/plan.json", {"tasks": [task("design", "todo")]})
    write(older_design / "src/main.js", "x")
    write(older_design / "src/forjia/runtime.js", "x")
    assert write_code(older_design) is not None
    write(older_design / "src/scripts/enemy.js", "x")
    assert write_code(older_design) is None


def test_a_new_plan_and_the_delivery_owe_every_design_rule(older_design):
    write(older_design / ".forjia/plan.json", {"tasks": [task("design", "doing"),
                                                         task("production", "todo")]})
    ctx = context.load_context(older_design)
    problems = " ".join(checks.check_design(ctx))
    assert all(rule in problems for rule in NEWER) and not ctx.warnings
    write(older_design / ".forjia/plan.json", {"tasks": [task("design", "done")]})
    assert "browser_page" in " ".join(checks.check_delivery(context.load_context(older_design)))
