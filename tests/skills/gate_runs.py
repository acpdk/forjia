"""What the tests of the task gate share: a small game, its reports and its verdicts."""

import json
import subprocess
import sys

import plan_files
from plan_runs import SCRIPT, put, run

SCOPE = "jam-3d-web"


def project(tmp_path, brief):
    state = tmp_path / ".forjia"
    state.mkdir()
    (state / "brief.json").write_text(json.dumps(brief), encoding="utf-8")
    code, out = run("init", "--brief", state / "brief.json", "--out", state / "plan.json")
    assert code == 0, out
    return tmp_path


def plan_of(root):
    return root / ".forjia/plan.json"


def add(root, **fields):
    """A small task with one check the plan runs and one the worker proves."""
    row = {"id": "extra", "phase": "design", "role": "audio", "title": "Extra", "owns": ["extra/"],
           "accept": ["python <skills>/gamedev-method/scripts/check_debt.py extra/debt.md exits 0",
                      "a capture of the extra part"], **fields}
    code, out = run("add", plan_of(root), "--task", json.dumps(row))
    assert code == 0, out
    put(plan_of(root), row["id"], "doing")


def write(root, path, text="x"):
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text if isinstance(text, str) else json.dumps(text), encoding="utf-8")


DEBT = ("| ID | What | Reason | Severity | Phase |\n|---|---|---|---|---|\n"
        "| D1 | No fade on the loop | It needs a new take | low | beta |\n")


def good_report(root, tid="extra", **changes):
    write(root, "extra/debt.md", DEBT)
    write(root, f".forjia/evidence/{tid}/shot.png")
    report = {"task": tid, "result": "ready_for_review", "changed": ["extra/debt.md"],
              "evidence": [{"accept": 2, "artifact": f".forjia/evidence/{tid}/shot.png",
                            "passed": True}],
              "decisions": [{"skill": "audio-mix", "question": "How loud?", "choice": "Quiet",
                             "reason": "a calm game"}],
              "requests": [{"path": "src/main.js", "change": "load extra"}], "problems": []}
    write(root, f".forjia/reports/{tid}.json", {**report, **changes})


def verdict(root, judge, answer, tid="extra"):
    done = subprocess.run([sys.executable, str(SCRIPT), "--json", "verdict", str(plan_of(root)),
                           tid, "--by", judge], input=json.dumps(answer), capture_output=True,
                          text=True, encoding="utf-8")
    return done.returncode, json.loads(done.stdout)


def blocker(fix, kind="request", **more):
    return {"blocker": kind, "fix": fix, **more}


def accept(tid="extra"):
    return {"task": tid, "verdict": "accept", "evidence": ["opened the capture"], "fixes": []}


def in_review(root, **fields):
    add(root, **fields)
    good_report(root)
    assert run("set", plan_of(root), "extra", "review")[0] == 0


ANSWERS = ".forjia/judge-answers.jsonl"


def host(root, *rows):
    """What `forjia flow hook` keeps in a program that shows its subagents' answers."""
    now = plan_files.now()
    lines = [json.dumps({"at": now, "agent": "claude-code", **row}) for row in rows]
    write(root, ANSWERS, "\n".join([*lines, json.dumps({"kind": "asked", "at": now,
                                                       "agent": "claude-code"})]) + "\n")
