"""Bot mode of skills/find-the-fun: check_fun_gate.py and summarize_bot_runs.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

DESIGN = Path(__file__).resolve().parents[1] / "fixtures/design"
SKILL = Path(__file__).resolve().parents[2] / "skills/find-the-fun"
GATE = SKILL / "scripts/check_fun_gate.py"
SUMMARY = SKILL / "scripts/summarize_bot_runs.py"
EXAMPLE = json.loads((DESIGN / "fun-gate-bot.json").read_text(encoding="utf-8"))


def run(script, *args):
    result = subprocess.run([sys.executable, str(script), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def check(tmp_path, gate, *extra):
    path = tmp_path / "gate.json"
    path.write_text(json.dumps(gate), encoding="utf-8")
    code, out = run(GATE, path, "--json", *extra)
    return code, json.loads(out)


def test_bot_example_passes_and_warns_about_people(tmp_path):
    code, result = check(tmp_path, copy.deepcopy(EXAMPLE), "--require-passed")
    assert code == 0, result
    assert result["data"]["mode"] == "bot"
    assert any("not by people" in w for w in result["warnings"])


def test_bot_pass_needs_the_reviewer(tmp_path):
    gate = copy.deepcopy(EXAMPLE)
    gate["reviewer_confirmed"] = False
    assert check(tmp_path, gate)[0] == 0
    code, result = check(tmp_path, gate, "--require-passed")
    assert code == 1
    assert "reviewer_confirmed" in "\n".join(result["data"]["problems"])


@pytest.mark.parametrize("key, value, expected", [
    ("completion_rate", 1.0, "completion_rate from 0.2 to 0.95"),
    ("completion_rate", 0.05, "completion_rate from 0.2 to 0.95"),
    ("stuck_rate", 0.3, "stuck_rate from 0.0 to 0.1"),
    ("action_variety_rate", 0.2, "action_variety_rate from 0.5 to 1.0"),
    ("median_seconds_to_first_success", -1, "seconds >= 0"),
    ("skill_gap", 0.02, "skill_gap from 0.1 to 1.0"),
    ("skill_gap", 3, "skill_gap must be a number from -1 to 1"),
    ("single_action_win_rate", 0.4, "single_action_win_rate from 0.0 to 0.1"),
    ("unbalanced_choices", 2, "unbalanced_choices from 0 to 0"),
])
def test_bot_pass_needs_measures_inside_the_bands(tmp_path, key, value, expected):
    gate = copy.deepcopy(EXAMPLE)
    gate["rounds"][-1]["measures"][key] = value
    code, result = check(tmp_path, gate)
    assert code == 1
    assert expected in "\n".join(result["data"]["problems"])


def test_bot_rounds_need_runs_a_log_and_a_playable_build(tmp_path):
    gate = copy.deepcopy(EXAMPLE)
    gate["rounds"][0]["bot_runs"] = 10
    del gate["rounds"][0]["bot_log"]
    gate["rounds"][1]["build"] = "paper"
    del gate["rounds"][1]["measures"]["stuck_rate"]
    code, result = check(tmp_path, gate)
    problems = "\n".join(result["data"]["problems"])
    assert code == 1
    assert "10 bot run(s); this scope needs at least 50" in problems
    assert "'bot_log'" in problems
    assert "a bot cannot play a paper test" in problems
    assert "stuck_rate" in problems


def test_unknown_mode_is_a_problem(tmp_path):
    gate = copy.deepcopy(EXAMPLE)
    gate["mode"] = "robots"
    code, result = check(tmp_path, gate)
    assert code == 1
    assert "mode: must be people or bot" in "\n".join(result["data"]["problems"])


def events(run_id, result, actions, success_at=None, stuck=False, length=60.0, policy=None,
           choices=()):
    start = {"run": run_id, "t": 0, "event": "run_start",
             "actions_available": ["jump", "dash", "lamp", "climb"]}
    if policy:
        start["policy"] = policy
    lines = [start]
    lines += [{"run": run_id, "t": 2, "event": "choice", "group": "wick", "option": c,
               "options": ["long", "bright", "steady"]} for c in choices]
    lines += [{"run": run_id, "t": 1 + i, "event": "action", "action": a}
              for i, a in enumerate(actions)]
    if success_at is not None:
        lines.append({"run": run_id, "t": success_at, "event": "success", "what": "secret"})
    lines.append({"run": run_id, "t": 10, "event": "fail", "what": "oil out"})
    if stuck:
        lines.append({"run": run_id, "t": 30, "event": "stuck", "where": "floor 2 door"})
    lines.append({"run": run_id, "t": length, "event": "run_end", "result": result})
    return "\n".join(json.dumps(x) for x in lines)


def test_summarizer_computes_the_bot_measures(tmp_path):
    logs = tmp_path / "round-1"
    logs.mkdir()
    (logs / "a.jsonl").write_text("\n".join([
        events("r1", "win", ["jump", "dash", "lamp"], success_at=20, length=100),
        events("r2", "lose", ["jump"], success_at=40, length=50),
    ]), encoding="utf-8")
    (logs / "b.jsonl").write_text("\n".join([
        events("r1", "timeout", ["jump", "lamp"], stuck=True, length=120),
        events("r2", "win", ["jump", "dash", "lamp", "climb"], success_at=10, length=80),
        '{"run": "broken"}',
        events("r3", "win", ["jump"]).split("\n")[0],  # started, never ended
    ]), encoding="utf-8")
    code, out = run(SUMMARY, logs, "--json")
    result = json.loads(out)
    measures = result["data"]["measures"]
    assert code == 0, result
    assert measures["bot_runs"] == 4
    assert measures["completion_rate"] == 0.5
    assert measures["stuck_rate"] == 0.25
    assert measures["median_seconds_to_first_success"] == 20
    assert measures["median_seconds_played"] == 90
    assert measures["action_variety_rate"] == round((3 + 1 + 2 + 4) / 16, 3)
    assert result["data"]["stuck_places"] == [["floor 2 door", 1]]
    assert result["data"]["incomplete_runs"] == 1
    assert any("needs 'run'" in p for p in result["data"]["problems"])


def test_random_runs_do_not_make_a_game_of_skill_look_unreadable(tmp_path):
    logs = tmp_path / "logs.jsonl"
    greedy = [events(f"g{i}", "win", ["jump"], policy="greedy") for i in range(9)]
    greedy += [events("g9", "timeout", ["jump"], policy="greedy")]
    random = [events(f"r{i}", "timeout", ["jump"], policy="random") for i in range(10)]
    logs.write_text("\n".join(greedy + random), encoding="utf-8")
    measures = json.loads(run(SUMMARY, logs, "--json")[1])["data"]["measures"]
    assert measures["stuck_rate"] == 0.1 and measures["random_stuck_rate"] == 1.0
    assert measures["completion_rate"] == 0.45, "every other measure still counts them"
    logs.write_text("\n".join(random), encoding="utf-8")
    measures = json.loads(run(SUMMARY, logs, "--json")[1])["data"]["measures"]
    assert measures["stuck_rate"] == 1.0, "with nobody reading, the random runs are the measure"


def test_runs_that_broke_are_named_and_not_measured_as_losses(tmp_path):
    logs = tmp_path / "logs.jsonl"
    runs = [events(f"g{i}", "win", ["jump"], policy="greedy") for i in range(3)]
    broken = [events(f"f{i}", "quit", ["jump"], policy="fail-first").replace(
        '"result": "quit"', '"result": "quit", "error": true') for i in range(3)]
    logs.write_text("\n".join(runs + broken), encoding="utf-8")
    data = json.loads(run(SUMMARY, logs, "--json")[1])["data"]
    assert data["errored_runs"] == 3 and "3 run(s) ended in an error" in data["problems"][0]
    assert "exploit_gain" not in data["measures"] and data["measures"]["bot_runs"] == 3


def test_summarizer_measures_pass_the_gate_checker(tmp_path):
    logs = tmp_path / "logs.jsonl"
    runs = [events(f"r{i}", "win" if i % 3 else "lose", ["jump", "dash", "lamp"],
                   success_at=15, policy="greedy") for i in range(30)]
    runs += [events(f"q{i}", "win" if i % 3 == 0 else "lose", ["jump", "dash", "lamp"],
                    success_at=15, policy="random") for i in range(30)]
    runs += [events(f"s{i}", "lose", ["jump"], policy="single") for i in range(10)]
    logs.write_text("\n".join(runs), encoding="utf-8")
    measures = json.loads(run(SUMMARY, logs, "--json")[1])["data"]["measures"]
    gate = copy.deepcopy(EXAMPLE)
    gate["rounds"][-1]["measures"] = measures
    gate["rounds"][-1]["bot_runs"] = measures.pop("bot_runs")
    assert check(tmp_path, gate, "--require-passed")[0] == 0


def test_summarizer_bad_input(tmp_path):
    assert run(SUMMARY, tmp_path / "missing.jsonl")[0] == 2
    empty = tmp_path / "empty"
    empty.mkdir()
    assert run(SUMMARY, empty)[0] == 2
    only_start = tmp_path / "start.jsonl"
    only_start.write_text('{"run": "a", "t": 0, "event": "run_start"}\n', encoding="utf-8")
    assert run(SUMMARY, only_start)[0] == 1


def test_summarizer_keeps_runs_from_different_folders_apart(tmp_path):
    for folder in ("round-1", "round-2"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "run.jsonl").write_text(events("r1", "win", ["jump"]),
                                                      encoding="utf-8")
    measures = json.loads(run(SUMMARY, tmp_path, "--json")[1])["data"]["measures"]
    assert measures["bot_runs"] == 2


def test_summarizer_measures_depth_by_policy(tmp_path):
    logs = tmp_path / "depth.jsonl"
    runs = [events(f"g{i}", "win" if i < 8 else "lose", ["jump", "lamp"], policy="greedy",
                   choices=["long"]) for i in range(10)]
    runs += [events(f"r{i}", "win" if i < 3 else "lose", ["jump", "dash"], policy="random",
                    choices=["long", "bright"]) for i in range(10)]
    runs += [events(f"s{i}", "win" if i < 10 else "lose", ["jump" if i < 10 else "dash"],
                    policy="single") for i in range(20)]
    logs.write_text("\n".join(runs), encoding="utf-8")
    data = json.loads(run(SUMMARY, logs, "--json")[1])["data"]
    measures = data["measures"]
    assert measures["bot_runs"] == 20  # single runs probe, they are not players
    assert measures["completion_rate"] == 0.55
    assert measures["skill_gap"] == 0.5
    assert measures["single_action_win_rate"] == 1.0  # jump always won, dash never did
    # 30 picks: long 20 (0.667), bright 10 (0.333), steady 0 (offered, never taken)
    assert measures["unbalanced_choices"] == 1
    assert data["choices"] == [{"group": "wick", "option": "steady", "share": 0.0,
                                "problem": "ignored",
                                "share_by_policy": {"greedy": 0.0, "random": 0.0}}]
    assert data["policies"] == {"greedy": 10, "random": 10, "single": 20}


def test_summarizer_rejects_bad_policies_and_choices(tmp_path):
    logs = tmp_path / "bad.jsonl"
    lines = [{"run": "a", "t": 0, "event": "run_start", "policy": "cheater"},
             {"run": "a", "t": 1, "event": "choice", "group": "wick", "option": "gold",
              "options": ["long"]},
             {"run": "a", "t": 2, "event": "run_end", "result": "win"}]
    logs.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
    data = json.loads(run(SUMMARY, logs, "--json")[1])["data"]
    problems = "\n".join(data["problems"])
    assert "'policy' must be one of" in problems
    assert "a choice needs" in problems
    assert "skill_gap" not in data["measures"]


def test_bot_pass_needs_the_depth_measures(tmp_path):
    gate = copy.deepcopy(EXAMPLE)
    del gate["rounds"][-1]["measures"]["skill_gap"]
    del gate["rounds"][-1]["measures"]["single_action_win_rate"]
    code, result = check(tmp_path, gate)
    assert code == 1
    assert "skill_gap, single_action_win_rate" in "\n".join(result["data"]["problems"])


def test_the_events_of_other_tools_are_counted_and_not_called_problems(tmp_path):
    lines = [{"event": "run_start", "policy": "explore"}, {"event": "calibrated"},
             {"event": "step"}, {"event": "step"}, {"event": "state"}, {"event": "audio"},
             {"event": "run_end", "result": "win"}]
    log = tmp_path / "log.jsonl"
    log.write_text("\n".join(json.dumps({"run": "r", "t": 1, **e}) for e in lines),
                   encoding="utf-8")
    code, out = run(SUMMARY, log, "--json")
    data = json.loads(out)["data"]
    assert code == 0 and data["problems"] == []
    assert data["other_events"] == {"audio": 1, "calibrated": 1, "state": 1, "step": 2}
    log.write_text(log.read_text(encoding="utf-8") + '\n{"run": "r", "t": 1}', encoding="utf-8")
    assert "needs 'run' and 'event'" in json.loads(run(SUMMARY, log, "--json")[1])["data"][
        "problems"][0]


def test_one_action_that_wins_is_not_hidden_by_those_that_never_do(tmp_path):
    logs = tmp_path / "single.jsonl"
    runs = [events(f"a{i}", "win", ["climb", "jump"], policy="single") for i in range(10)]
    runs = [r.replace('"policy": "single"', '"policy": "single", "repeats": "jump"') for r in runs]
    runs += [events(f"b{i}", "lose", [a], policy="single") for i, a in enumerate(
        ["dash"] * 10 + ["lamp"] * 10)]
    runs.append(events("g", "win", ["jump", "dash"], policy="greedy"))
    logs.write_text("\n".join(runs), encoding="utf-8")
    data = json.loads(run(SUMMARY, logs, "--json")[1])["data"]
    assert data["single_actions"] == {"dash": 0.0, "jump": 1.0, "lamp": 0.0}
    assert data["measures"]["single_action_win_rate"] == 1.0


def test_one_lucky_win_is_too_few_runs_and_not_a_strategy(tmp_path):
    logs = tmp_path / "single.jsonl"
    runs = [events("a", "win", ["jump"], policy="single")]
    runs += [events(f"b{i}", "lose", ["dash"], policy="single") for i in range(10)]
    runs.append(events("g", "win", ["jump", "dash"], policy="greedy"))
    logs.write_text("\n".join(runs), encoding="utf-8")
    data = json.loads(run(SUMMARY, logs, "--json")[1])["data"]
    assert data["single_actions"] == {"dash": 0.0, "jump": "too few runs (1 of 10)"}
    assert "single_action_win_rate" not in data["measures"]  # so the gate cannot pass on it
    assert "single action jump: too few runs" in data["problems"][0]
    page = (SUMMARY.parents[1] / "references/bot-fun-gate.md").read_text(encoding="utf-8")
    assert "at least 10 runs" in page and "at least ten `single` runs" in page


@pytest.mark.parametrize("policy", ["rote", "fail-first"])
def test_an_opening_learned_by_heart_or_a_planned_loss_must_not_pay(tmp_path, policy):
    logs = tmp_path / "probe.jsonl"
    runs = [events(f"g{i}", "win" if i < 5 else "lose", ["jump"], policy="greedy")
            for i in range(10)]
    runs += [events(f"p{i}", "win" if i < 8 else "lose", ["jump"], policy=policy)
             for i in range(10)]
    logs.write_text("\n".join(runs), encoding="utf-8")
    measures = json.loads(run(SUMMARY, logs, "--json")[1])["data"]["measures"]
    assert measures["bot_runs"] == 10 and measures["exploit_gain"] == 0.3
    gate = copy.deepcopy(EXAMPLE)
    gate["rounds"][-1]["measures"]["exploit_gain"] = 0.3
    code, result = check(tmp_path, gate)
    assert code == 1 and "exploit_gain from -1.0 to 0.05" in "\n".join(result["data"]["problems"])
    del gate["rounds"][-1]["measures"]["exploit_gain"]
    assert any("no exploit_gain" in w for w in check(tmp_path, gate)[1]["warnings"])


def test_a_skill_gap_says_how_its_greedy_bot_chooses(tmp_path):
    gate = copy.deepcopy(EXAMPLE)
    gate["rounds"][-1].pop("greedy_rule", None)
    assert any("greedy_rule" in w for w in check(tmp_path, gate)[1]["warnings"])
    for row in gate["rounds"]:
        row["greedy_rule"] = "takes the action that gains most this turn"
    assert not any("greedy_rule" in w for w in check(tmp_path, gate)[1]["warnings"])


def test_a_round_waits_for_its_reviewer_only_while_the_gate_is_open(tmp_path):
    gate = copy.deepcopy(EXAMPLE)
    gate["rounds"][-1]["decision"] = "pending"
    code, result = check(tmp_path, gate)
    assert code == 1  # a verdict cannot rest on a round nobody decided
    gate.update(verdict="open", reviewer_confirmed=False)
    code, result = check(tmp_path, gate)
    assert code == 0, result
    assert check(tmp_path, gate, "--require-passed")[0] == 1
    gate["rounds"][0]["decision"] = "pending"
    assert check(tmp_path, gate)[0] == 1
