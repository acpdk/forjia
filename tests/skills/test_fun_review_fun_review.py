import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "fun-review"
SCRIPT = SKILL / "scripts" / "fun_review.py"
CARD = SKILL / "assets" / "core-loop.json"
REVIEW = SKILL / "assets" / "review.json"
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
        import fun_review
    finally:
        sys.path.pop(0)
    ids = {e["id"] for e in json.loads(CATALOGUE.read_text(encoding="utf-8"))["lessons"]}
    for rule in fun_review.RULES:
        assert set(rule["lessons"]) <= ids, rule["id"]
    assert set(fun_review.CORE_ANTI_PATTERNS) <= ids


def test_bad_input_exits_2(tmp_path):
    code, _ = run("play", tmp_path / "missing")
    assert code == 2
