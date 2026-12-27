"""The work orders of a plan: the guide of each model, who does each step, what a judge reads."""

import json
import re
import subprocess
import sys
from pathlib import Path

import plan_files
import pytest
import task_accept
import work_order
from gate_runs import SCOPE, accept, add, good_report, plan_of, project, verdict, write
from plan_runs import SCRIPT, brief_of, load, put, run, task
from run_models import guide_of


@pytest.fixture
def game(tmp_path):
    """A project whose plan was made by `init`, so its checks are enforced."""
    return project(tmp_path, {**brief_of(SCOPE), "scope": "indie"})


def test_the_guide_follows_the_tier_and_an_unknown_model_gets_the_standard_one():
    job = {"role": "programmer", "attempts": 0}
    plan = {"budget": "balanced", "max_attempts": 3}
    assert guide_of(plan, job)[0] == "standard"
    assert [guide_of(plan, job, tier=t)[0] for t in ("strongest", "strong", "fast", "cheap")] == [
        "open", "open", "standard", "closed"]
    for host in ("claude-code", "codex", "gemini-cli"):
        assert guide_of(plan, job, host)[0] == "open"
        assert guide_of({**plan, "budget": "min"}, {**job, "role": "qa"}, host)[0] == "closed"
    sent_back = {**job, "attempts": 1}
    assert [guide_of(plan, sent_back, tier=t)[0] for t in ("strong", "fast", "cheap")] == [
        "standard", "closed", "closed"]
    assert guide_of(plan, sent_back)[0] == "standard"  # still unknown: nothing changes
    assert guide_of({**plan, "guidance": "closed"}, job, tier="strongest")[0] == "closed"


def test_every_guide_gives_the_same_task_checks_and_report(game):
    texts = {}
    for tier in ("strong", "fast", "cheap"):
        code, out = run("order", plan_of(game), "core-loop", "--tier", tier)
        assert code == 0, out
        texts[out["data"]["guide"]] = out["data"]["order"]
    assert set(texts) == {"open", "standard", "closed"}
    job = task(plan_of(game), "core-loop")
    for text in texts.values():
        for needed in (*job["owns"], *job["skills"], ".forjia/reports/core-loop",
                       "orchestrate.py verify", *(a.replace(
                           "<skills>", task_accept.SKILLS.as_posix()) for a in job["accept"])):
            assert needed in text
        said = text.replace(task_accept.SKILLS.as_posix(), "").lower()
        assert "claude" not in said and "gpt" not in said
    steps = texts["closed"].split("## Steps")[1]
    places = [steps.index(f"Load the skill `{s}`") for s in job["skills"]]
    assert places == sorted(places)
    assert "## Steps" not in texts["open"] and "## Steps" not in texts["standard"]


@pytest.mark.parametrize("tier", ["strong", "fast", "cheap"])
def test_a_fix_round_loads_only_the_skills_its_fixes_need(game, tier):
    put(plan_of(game), "core-loop", "todo", attempts=1, notes=["reviewer: the jump is late"])
    text = run("order", plan_of(game), "core-loop", "--tier", tier)[1]["data"]["order"]
    assert "Load a skill only when a fix needs it" in text and "the jump is late" in text
    assert "Load the skill `" not in text and "Load the skills in order" not in text
    assert '"cause"' in text and "## Accept" in text


def test_a_work_order_names_scripts_by_a_path_that_can_be_pasted():
    line = "run python <skills>/a/scripts/b.py x.json exits 0."
    full = work_order.real_paths
    assert "python /opt/skills/a/scripts/b.py x.json" in full(line, Path("/opt/skills"))
    assert '"/my games/a/scripts/b.py" x.json' in full(line, Path("/my games"))


def test_a_brief_with_an_unknown_guidance_is_refused(tmp_path):
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief_of(SCOPE) | {"guidance": "strict"}), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1 and any("'guidance' must be" in p for p in out["data"]["problems"])


def test_every_step_of_a_task_names_the_subagent_that_does_it(game):
    code, out = run("next", plan_of(game), "--max", "4")
    assert code == 0 and out["data"]["batch"]
    for item in out["data"]["batch"]:
        assert f"{item['id']} -> game-{item['role']}" in out["next"]
    assert "all in one message" in out["next"]
    first = out["data"]["batch"][0]
    code, out = run("set", plan_of(game), first["id"], "doing")
    assert code == 0 and f"game-{first['role']}" in out["next"]
    code, out = run("order", plan_of(game), first["id"])
    assert code == 0 and f"For the subagent `game-{first['role']}`" in out["data"]["order"]
    plain = subprocess.run([sys.executable, str(SCRIPT), "next", str(plan_of(game))],
                           capture_output=True, text=True, encoding="utf-8")
    assert "next: start one subagent per task" in plain.stdout  # also without --json


def test_a_phase_stop_is_never_given_to_a_subagent():
    assert work_order.dispatch([{"id": "ask-design", "role": "orchestrator"}]) is None
    assert work_order.dispatch([]) is None


def test_a_line_left_to_the_reviewer_is_accepted_only_when_the_reviewer_proves_it(game):
    add(game)
    good_report(game, evidence=[{"accept": 2, "for": "reviewer", "why": "only fresh eyes can"}])
    assert run("set", plan_of(game), "extra", "review")[0] == 0
    order = run("order", plan_of(game), "extra", "--for", "reviewer")[1]["data"]["order"]
    assert "left accept 2 to you: only fresh eyes can" in order
    code, out = verdict(game, "reviewer", accept())
    assert code == 2 and "left accept 2 to you" in json.dumps(out)
    assert verdict(game, "guardian", accept())[0] == 0  # it is not the guardian's line
    answer = {**accept(), "evidence": ["Accept 2: opened the capture, it shows the part"]}
    assert verdict(game, "reviewer", answer)[0] == 0


def test_the_first_order_of_the_guardian_carries_no_note_of_the_worker(game):
    add(game, notes=["the idea of the worker"])
    good_report(game)

    def order(judge):
        return run("order", plan_of(game), "extra", "--for", judge)[1]["data"]["order"]

    first = order("guardian")
    assert "the idea of the worker" not in first and "blind.md" in first
    assert "the idea of the worker" in order("reviewer")
    plan = load(plan_of(game))
    next(t for t in plan["tasks"] if t["id"] == "extra")["attempts"] = 1
    plan_of(game).write_text(json.dumps(plan), encoding="utf-8")
    assert "the idea of the worker" in order("guardian")


def test_every_review_gate_the_plan_asks_for_exists():
    template = json.loads(plan_files.TEMPLATE.read_text(encoding="utf-8"))
    skills = SCRIPT.parents[2]
    for row in template["tasks"]:
        for line in row["accept"]:
            text = line if isinstance(line, str) else line["text"]
            named = re.match(r"([a-z0-9-]+) review gate passes", text)
            if named:
                page = (skills / named[1] / "SKILL.md").read_text(encoding="utf-8")
                assert "\n## Review gate" in page, (row["id"], named[1])


def test_a_screen_task_is_judged_on_its_own_screens_and_dialogue_before_the_wiring(game):
    template = json.loads(plan_files.TEMPLATE.read_text(encoding="utf-8"))
    rows = {t["id"]: json.dumps(t["accept"]) for t in template["tasks"]}
    for tid in ("hud", "menus", "touch-controls"):
        assert "check_platform.py" in rows[tid] and "--screens" in rows[tid], tid
    assert "test scene of its own" in rows["dialogue"]


def test_the_order_says_how_to_report_what_is_not_plain_work(game):
    """A removed file, a line only a judge can score and a path the plan has not granted yet."""
    add(game, accept=["a capture of the extra part", "forjia review visual-verdict "
                      ".forjia/visual/extra/review.json exits 0: judged against the concept art"])
    text = run("order", plan_of(game), "extra")[1]["data"]["order"]
    assert '"deleted": []' in text and "until the plan holds its `grant`" in text
    assert "2. forjia review visual-verdict" in text and "a judge scores it after your work" in text
    write(game, "other/old.txt")
    code, out = run("grant", plan_of(game), "extra", "other/old.txt", "--note", "it is replaced")
    assert code == 0, out
    (game / "other/old.txt").unlink()
    evidence = [{"accept": 1, "artifact": "extra/debt.md", "passed": True}]
    good_report(game, evidence=evidence, changed=["other/old.txt"])
    code, out = run("verify", plan_of(game), "extra")
    assert code == 1 and "goes in 'deleted'" in out["data"]["problems"][0], out
    good_report(game, evidence=evidence, deleted=["other/old.txt"])
    code, out = run("verify", plan_of(game), "extra")
    assert code == 0, out


def test_paths_the_notes_name_are_asked_for_before_the_work_not_after_it(game):
    ask = "request from other: old/part.js: delete it. See docs/style.md, not extra/a.js"
    add(game, notes=[ask, "see https://example.com/pages/a.html and .forjia/evidence/other/b.png"])
    put(plan_of(game), "extra", "todo")
    code, out = run("set", plan_of(game), "extra", "doing")
    said = " ".join(out["warnings"])
    assert code == 0 and "old/part.js, docs/style.md. When" in said and "grant PLAN extra" in said
    text = run("order", plan_of(game), "extra")[1]["data"]["order"]
    assert "paths you do not own: `old/part.js`, `docs/style.md`." in text
    assert run("grant", plan_of(game), "extra", "old/part.js", "--note", "replaced")[0] == 0
    text = run("order", plan_of(game), "extra")[1]["data"]["order"]
    assert "paths you do not own: `docs/style.md`." in text


def test_the_guardian_reads_the_notes_without_opening_the_plan(game):
    add(game, notes=["the idea of the worker"])
    good_report(game)
    first = run("order", plan_of(game), "extra", "--for", "guardian")[1]["data"]["order"]
    assert f"orchestrate.py notes {plan_of(game)} extra" in first.replace('"', "")
    code, out = run("notes", plan_of(game), "extra")
    assert code == 0 and out["data"]["notes"] == ["the idea of the worker"]


def test_the_rules_only_the_orchestrator_acts_on_stay_in_its_own_file():
    pages = Path(task_accept.SKILLS) / "game-orchestrator/references"
    contract = (pages / "autonomy-contract.md").read_text(encoding="utf-8")
    rules = (pages / "run-rules.md").read_text(encoding="utf-8")
    for title in ("Tokens", "Blockers", "Milestones", "Scope", "The delivery gate",
                  "The enforced flow"):
        assert f"## {title}\n" in rules and f"## {title}\n" not in contract
    assert "Never write your own check script" in contract
    skill = (Path(task_accept.SKILLS) / "game-orchestrator/SKILL.md").read_text(encoding="utf-8")
    assert "references/run-rules.md" in skill
