"""The win rates of skills/find-the-fun/scripts/summarize_bot_runs.py: options and setups."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/find-the-fun/scripts"
OFFER = ["a", "b", "c"]


def play(name, won, picks=(), setup=(), policy="greedy"):
    """The lines of one run. `picks` holds an option taken from OFFER, or (option, offered)."""
    events = [{"event": "run_start", "policy": policy}]
    events += [{"event": "setup", "kind": kind, "value": value} for kind, value in setup]
    for pick in picks:
        option, offered = pick if isinstance(pick, tuple) else (pick, OFFER)
        events.append({"event": "choice", "group": "upgrade", "option": option,
                       "options": offered})
    events.append({"event": "run_end", "result": "win" if won else "lose"})
    return [{"run": name, "t": t, **event} for t, event in enumerate(events)]


def summarize(tmp_path, runs, *flags):
    log = tmp_path / "log.jsonl"
    log.write_text("\n".join(json.dumps(line) for run in runs for line in run), encoding="utf-8")
    command = [sys.executable, str(SCRIPTS / "summarize_bot_runs.py"), str(log), *flags]
    done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stdout + done.stderr
    return json.loads(done.stdout)["data"] if "--json" in flags else done.stdout


def test_an_option_picked_as_often_as_the_others_shows_that_it_wins(tmp_path):
    wins = {"a": 38, "b": 24, "c": 6}  # of 40 runs each
    runs = [play(f"{name}{i}", i < won, [name]) for name, won in wins.items() for i in range(40)]
    data = summarize(tmp_path, runs, "--json")
    assert data["measures"]["unbalanced_choices"] == 0  # the picks alone see nothing
    rows = {row["option"]: row for row in data["win_rates"]["options"]}
    assert {name: row["verdict"] for name, row in rows.items()} == {
        "a": "stronger", "b": "no clear difference", "c": "weaker"}
    assert rows["a"]["taken"]["win_rate"] == 0.95 and rows["a"]["left"]["win_rate"] == 0.375
    assert rows["a"]["gain"] == 0.575 and rows["a"]["low"] > 0
    said = summarize(tmp_path, runs)
    assert "upgrade a: stronger, +57%" in said and "upgrade b" not in said


def test_a_run_that_lasts_longer_does_not_make_its_options_look_good(tmp_path):
    # Winners live long enough to take "a" at their second offer; at the first, chance decides.
    runs = [play(f"{first}{i}", i < 20, [first, "a"] if i < 20 else [first])
            for first in OFFER for i in range(40)]
    rows = summarize(tmp_path, runs, "--json")["win_rates"]["options"]
    assert [row["verdict"] for row in rows] == ["no clear difference"] * 3
    assert rows[0]["taken"]["runs"] == 40 and rows[0]["gain"] == 0


def test_a_useless_option_offered_among_few_to_strong_runs_is_not_called_strong(tmp_path):
    # Strong runs (90% wins) are offered two options and weak ones (10%) four; "a" does nothing.
    runs = []
    for wins, offered in ((9, ["a", "b"]), (1, ["a", "b", "c", "d"])):
        for option in offered:
            runs += [play(f"{len(offered)}{option}{i}", i % 10 < wins, [(option, offered)])
                     for i in range(100 // len(offered) // 10 * 10)]
    row = summarize(tmp_path, runs, "--json")["win_rates"]["options"][0]
    assert row["taken"]["win_rate"] > row["left"]["win_rate"] + 0.2  # what a plain count says
    assert row["gain"] == 0 and row["verdict"] == "no clear difference"


def test_few_runs_give_no_rate(tmp_path):
    runs = [play(f"a{i}", True, ["a"], [("character", "x")]) for i in range(19)]
    runs += [play(f"b{i}", False, ["b"]) for i in range(40)]
    rates = summarize(tmp_path, runs, "--json")["win_rates"]
    assert rates["options"][0]["verdict"] == "too few runs"
    assert rates["options"][0]["taken"] == {"runs": 19, "too_few": True}
    assert rates["setups"]["character"]["x"]["greedy"] == {"runs": 19, "too_few": True}


def test_each_setup_is_measured_for_each_policy_apart(tmp_path):
    wins = {("x", "greedy"): 20, ("x", "random"): 4, ("y", "greedy"): 36, ("y", "random"): 8}
    runs = [play(f"{who}{policy}{i}", i < won, (), [("character", who), ("difficulty", "hard")],
                 policy) for (who, policy), won in wins.items() for i in range(40)]
    runs += [play(f"s{i}", True, (), [("character", "x")], "single") for i in range(40)]
    setups = summarize(tmp_path, runs, "--json")["win_rates"]["setups"]
    x = setups["character"]["x"]
    assert set(x) == {"greedy", "random"}  # a probe is not a player
    assert x["greedy"] == {"runs": 40, "win_rate": 0.5, "low": 0.352, "high": 0.648}
    assert setups["character"]["y"]["random"]["win_rate"] == 0.2
    assert setups["difficulty"]["hard"]["greedy"]["runs"] == 80


@pytest.mark.parametrize("setup, said", [
    ([("character", 3)], "a setup needs 'kind' and 'value'"),
    ([("character", "x"), ("character", "y")], "a second character in one run, 'y'"),
])
def test_a_wrong_setup_is_named(tmp_path, setup, said):
    data = summarize(tmp_path, [play("r", True, (), setup)], "--json")
    assert said in data["problems"][0]
    assert data["win_rates"]["setups"] == {}
