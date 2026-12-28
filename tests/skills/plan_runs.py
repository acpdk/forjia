"""What the tests of the game plan share: making a plan from a brief and driving its tasks."""

import json
import subprocess
import sys
from pathlib import Path

from delivery_project import make_project
from plan_schedule import sibling_script

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills/game-orchestrator"
SCRIPT = SKILL / "scripts/orchestrate.py"
BRIEFS = sorted((ROOT / "evals/one-shot").glob("*.json"))
SKILL_NAMES = {p.name for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").is_file()}


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), "--json", *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, json.loads(result.stdout)


def brief_of(name="indie-3d-godot"):
    return json.loads((ROOT / f"evals/one-shot/{name}.json").read_text(encoding="utf-8"))


def with_limits_told(brief):
    """A test that only changes the size or asks for online play has already told their limits."""
    heavy = sibling_script("viability-check", "check_viability").heavy(brief)
    told = {row["about"] for row in brief.get("viability", [])}
    rows = [{"about": key, "ask": name, "verdict": "viable", "why": "a test says so"}
            for key, name in heavy.items() if key not in told]
    return {**brief, "viability": [*brief.get("viability", []), *rows]}


def init(tmp_path, brief):
    tmp_path.mkdir(parents=True, exist_ok=True)
    brief = with_limits_told(brief)
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    plan = tmp_path / "plan.json"
    code, out = run("init", "--brief", path, "--out", plan)
    assert code == 0, out
    data = load(plan)  # no game is built here, so the task gate has its own tests: test_task_gate
    assert data.pop("checks") == "enforced"
    plan.write_text(json.dumps(data), encoding="utf-8")
    return path, plan


def load(plan):
    return json.loads(plan.read_text(encoding="utf-8"))


def by_part(plan):
    """Every task by its id and by the ids of the parts it joins; `depends` names the parts of what
    it waits for, and its own, which it does in order."""
    tasks = load(plan)["tasks"]
    names = {t["id"]: {t["id"], *(p["id"] for p in t.get("parts", []))} for t in tasks}
    found = {}
    for task in tasks:
        wide = set().union(*(names[d] for d in task["depends"]), names[task["id"]])
        found |= {name: {**task, "depends": sorted(wide)} for name in names[task["id"]]}
    return found


def finish(plan, task):
    """Drive one task through the whole state machine, as the orchestrator does."""
    root = plan.parent.parent if plan.parent.name == ".forjia" else plan.parent
    if task.get("gate") == "delivery" and not (root / "CREDITS.md").exists():
        make_project(root)  # the game the workers built passes the delivery gate
    if task["human"]:
        assert run("set", plan, task["id"], "handoff", "--note", "upload is the person's")[0] == 0
        return
    if task["role"] == "orchestrator":  # a phase stop: the orchestrator asks, no review
        assert run("set", plan, task["id"], "doing")[0] == 0
        code, out = run("set", plan, task["id"], "done", "--note", "keep going as it is")
        assert code == 0, out
        return
    for status, note in (("doing", None), ("review", None), ("done", "evidence: log")):
        args = ["set", plan, task["id"], status] + (["--note", note] if note else [])
        code, out = run(*args)
        assert code == 0, out


def drive(plan, limit=500):
    """Run the plan to the end; return the ids in the order they started."""
    started = []
    for _ in range(limit):
        code, out = run("next", plan, "--max", "4")
        assert code == 0, out
        batch = out["data"]["batch"]
        if not batch:
            assert out["data"]["complete"], out
            return started
        for task in batch:
            started.append(task["id"])
            finish(plan, task)
    raise AssertionError("the run did not finish")


def put(plan, tid, status, **fields):
    """Set a task's status in the file, without walking the state machine."""
    data = load(plan)
    next(t for t in data["tasks"] if t["id"] == tid).update(status=status, **fields)
    plan.write_text(json.dumps(data), encoding="utf-8")


def task(plan, tid):
    return next(t for t in load(plan)["tasks"] if t["id"] == tid)
