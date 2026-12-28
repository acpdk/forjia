import json
import subprocess
import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[1] / "fixtures/design"
SKILL = Path(__file__).resolve().parents[2] / "skills" / "fun-review"
SCRIPT = SKILL / "scripts" / "fun_review.py"
CARD = DESIGN / "core-loop.json"
REVIEW = DESIGN / "review.json"
CATALOGUE = SKILL.parent / "design-lessons" / "assets" / "lessons.json"
DIMENSIONS = ("core_loop", "first_minute", "choices", "mastery", "feel", "pacing", "variety",
              "fairness", "rewards", "respect")


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), "--json", *map(str, args)],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def write_log(folder, runs):
    folder.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, events in runs.items():
        for t, event, extra in events:
            lines.append(json.dumps({"run": name, "t": t, "event": event, **extra}))
    (folder / "round.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def good_run():
    events = [(0, "run_start", {"policy": "random"}), (1.5, "action", {"action": "light"})]
    for i in range(6):
        t = 10 + i * 30
        events += [(t, "success", {"what": f"secret-{i % 3}", "room": f"r{i}"}),
                   (t + 5, "action", {"action": "dash"}),
                   (t + 12, "fail", {"what": "oil", "room": f"r{i}"}),
                   (t + 14, "action", {"action": "light"})]
    events.append((200, "run_end", {"result": "win"}))
    return events


def test_example_card_passes():
    code, env = run("loop", CARD, "--scope", "indie")
    assert code == 0, env


def test_card_without_reasons_fails(tmp_path):
    card = json.loads(CARD.read_text(encoding="utf-8"))
    card["why_fun"] = {"text": "fun upgrades", "pillar": "P9", "aesthetic": "fun"}
    card["choices"][0]["best_when"] = ""
    del card["anti_patterns"]["flat-intensity"]
    card["references"][0]["lessons"] = ["no-such-lesson"]
    path = tmp_path / "core-loop.json"
    path.write_text(json.dumps(card), encoding="utf-8")
    code, env = run("loop", path)
    assert code == 1
    problems = " ".join(env["data"]["problems"])
    for part in ("why_fun.pillar", "why_fun.aesthetic", "best_when", "flat-intensity",
                 "no-such-lesson"):
        assert part in problems


def test_aaa_needs_more_references_and_variations():
    code, env = run("loop", CARD, "--scope", "aaa")
    assert code == 1
    problems = " ".join(env["data"]["problems"])
    assert "references" in problems and "variation" in problems


def test_good_play_passes_and_writes_review(tmp_path):
    logs = write_log(tmp_path / "round", {"r1": good_run(), "r2": good_run()})
    out = tmp_path / "fun" / "review.json"
    code, env = run("play", logs, "--out", out)
    assert code == 0, env
    review = json.loads(out.read_text(encoding="utf-8"))
    assert set(review["scores"]) == set(DIMENSIONS)
    assert review["caps"] == {}


def test_slow_repetitive_play_fails_and_caps(tmp_path):
    events = [(0, "run_start", {}), (25, "action", {"action": "light"})]
    events += [(100 + i, "success", {"what": "coin"}) for i in range(12)]
    events += [(150, "fail", {"what": "fell", "room": "r1"}), (160, "action", {"action": "x"}),
               (300, "run_end", {"result": "lose"})]
    logs = write_log(tmp_path / "round", {"r1": events})
    out = tmp_path / "review.json"
    code, env = run("play", logs, "--out", out)
    assert code == 1
    failed = set(env["data"]["failed_rules"])
    assert {"first_action", "first_success", "longest_quiet", "same_success_streak",
            "retry_time"} <= failed
    review = json.loads(out.read_text(encoding="utf-8"))
    for dim in DIMENSIONS:
        review["scores"][dim] = {"score": 3, "evidence": "round log", "gap": "one change",
                                 "lessons": []}
    review["reviewer"] = "fresh reviewer"
    out.write_text(json.dumps(review), encoding="utf-8")
    code, env = run("verdict", out)
    assert code == 1
    assert any("above the cap" in p for p in env["data"]["problems"])


def test_difficulty_spike_found(tmp_path):
    runs = {}
    for n in range(3):
        events = [(0, "run_start", {}), (1, "action", {"action": "a"}),
                  (5, "success", {"what": "s"})]
        events += [(6 + i, "fail", {"what": "hit", "room": "boss"}) for i in range(3)]
        events += [(20, "fail", {"what": "hit", "room": "hall"}),
                   (21, "fail", {"what": "hit", "room": "yard"}),
                   (22, "action", {"action": "a"}), (30, "run_end", {"result": "lose"})]
        runs[f"r{n}"] = events
    code, env = run("play", write_log(tmp_path / "round", runs))
    assert code == 1
    assert env["data"]["spike_rooms"] == ["boss"]


def test_example_review_passes_and_needs_reviewer(tmp_path):
    code, env = run("verdict", REVIEW)
    assert code == 0, env
    data = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["reviewer"] = ""
    data["scores"]["feel"]["lessons"] = ["made-up"]
    path = tmp_path / "review.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    code, env = run("verdict", path)
    assert code == 1
    problems = " ".join(env["data"]["problems"])
    assert "reviewer" in problems and "made-up" in problems


def test_rule_lessons_exist_in_catalogue():
    sys.path.insert(0, str(SCRIPT.parent))
    try:
        import fun_card
        import fun_rules
    finally:
        sys.path.pop(0)
    ids = {e["id"] for e in json.loads(CATALOGUE.read_text(encoding="utf-8"))["lessons"]}
    for rule in fun_rules.RULES:
        assert set(rule["lessons"]) <= ids, rule["id"]
    assert set(fun_card.CORE_ANTI_PATTERNS) <= ids


def test_bad_input_exits_2(tmp_path):
    code, _ = run("play", tmp_path / "missing")
    assert code == 2


def deep_run(policy="random", option="dash"):
    """A run that reaches every progression step and variation of the example card."""
    events = [(0, "run_start", {"policy": policy}), (1, "action", {"action": "light"})]
    for i, step in enumerate(("floor-1", "floor-2", "floor-3", "floor-4")):
        events.append((5 + i * 40, "progress", {"id": step}))
    for i, change in enumerate(("moths", "wind", "flood")):
        events.append((50 + i * 40, "context", {"id": change}))
    events += [(20, "choice", {"group": "detour", "option": option}),
               (60, "choice", {"group": "upgrade", "option": f"{option}-light"})]
    events += [(10 + i * 20, "success", {"what": f"secret-{i % 2}"}) for i in range(4)]
    events.append((200, "run_end", {"result": "win"}))
    return events


def test_card_without_depth_plan_fails(tmp_path):
    card = json.loads(CARD.read_text(encoding="utf-8"))
    del card["progression"]
    del card["variation"][0]["id"]
    card["choices"][1]["id"] = card["choices"][0]["id"]
    path = tmp_path / "core-loop.json"
    path.write_text(json.dumps(card), encoding="utf-8")
    code, env = run("loop", path, "--scope", "jam")
    assert code == 1
    problems = " ".join(env["data"]["problems"])
    assert "progression: at least 3 steps" in problems
    assert "variation[0].id" in problems and "used twice" in problems


def test_depth_passes_when_play_meets_the_card(tmp_path):
    logs = write_log(tmp_path / "runs", {"r1": deep_run(option="dash"),
                                         "r2": deep_run(option="safe")})
    code, env = run("depth", CARD, logs)
    assert code == 0, env
    assert env["data"]["progression"] == {"planned": 4, "reached": 4}


def test_empty_wow_demo_fails_depth(tmp_path):
    """A pretty first screen and one repeated goal: the card's promises never show in play."""
    events = [(0, "run_start", {}), (1, "action", {"action": "light"}),
              (3, "progress", {"id": "floor-1"}),
              (5, "choice", {"group": "detour", "option": "dash"}),
              (8, "success", {"what": "coin"}), (12, "run_end", {"result": "win"})]
    logs = write_log(tmp_path / "runs", {"r1": events})
    code, env = run("depth", CARD, logs)
    assert code == 1
    problems = " ".join(env["data"]["problems"])
    for part in ("'floor-2' never reached", "'moths' never appeared", "only ever took one",
                 "'upgrade' never offered", "the loop never repeats", "kind(s) of success"):
        assert part in problems, part


QUESTIONS = [
    {"id": "what-moves", "ask": "What moves in there?", "answer": "the moths", "opens": "floor-1",
     "closes": "floor-3"},
    {"id": "who-left", "ask": "Who left the flood?", "answer": "the owner", "opens": "floor-2",
     "closes": "floor-4"}]


def loop_with(tmp_path, questions, *flags):
    card = json.loads(CARD.read_text(encoding="utf-8"))
    card.pop("questions", None)
    if questions is not None:
        card["questions"] = questions
    path = tmp_path / "questions.json"
    path.write_text(json.dumps(card), encoding="utf-8")
    code, out = run("loop", path, *flags)
    return code, "\n".join(out["data"]["problems"])


def test_every_step_carries_a_question(tmp_path):
    assert loop_with(tmp_path, None)[0] == 0  # a card made before questions existed
    assert "what the player wants to find out" in loop_with(tmp_path, None, "--curiosity")[1]
    code, found = loop_with(tmp_path, QUESTIONS, "--curiosity")
    assert code == 0, found
    assert "nothing to wonder about at floor-3" in loop_with(tmp_path, QUESTIONS[:1])[1]
    assert "closes at a later step" in loop_with(
        tmp_path, [{**QUESTIONS[0], "closes": "floor-1"}])[1]
    assert "a question the player would ask" in loop_with(
        tmp_path, [{**QUESTIONS[0], "ask": "Lore."}])[1]


def test_a_question_must_open_and_close_in_play(tmp_path):
    card = json.loads(CARD.read_text(encoding="utf-8"))
    path = tmp_path / "card.json"
    path.write_text(json.dumps({**card, "questions": QUESTIONS[:1]}), encoding="utf-8")

    def missing(*states):
        log = tmp_path / "run.jsonl"
        log.write_text("\n".join(json.dumps(
            {"run": "r1", "t": t, "event": "question", "id": "what-moves", "state": state})
            for t, state in enumerate(states)), encoding="utf-8")
        return "question 'what-moves'" in "\n".join(run("depth", path, log)[1]["data"]["problems"])
    assert missing("open") and missing("closed", "open")
    assert not missing("open", "closed")


def test_scores_and_reviewer_never_pass_to_another_play(tmp_path):
    out = tmp_path / "review.json"
    logs = write_log(tmp_path / "round", {"r1": good_run(), "r2": good_run()})
    run("play", logs, "--out", out)
    review = json.loads(out.read_text(encoding="utf-8"))
    review["scores"]["feel"] = {"score": 4, "evidence": "r1", "gap": "none"}
    review["reviewer"] = "game-reviewer"
    out.write_text(json.dumps(review), encoding="utf-8")
    run("play", logs, "--out", out)
    same = json.loads(out.read_text(encoding="utf-8"))
    assert same["scores"]["feel"]["score"] == 4 and same["reviewer"] == "game-reviewer"
    write_log(tmp_path / "round", {"r1": good_run(), "r2": [
        *good_run()[:-1], (260, "run_end", {"result": "win"})]})
    run("play", logs, "--out", out)
    fresh = json.loads(out.read_text(encoding="utf-8"))
    assert fresh["scores"]["feel"]["score"] is None and not fresh.get("reviewer")
