"""Tests for skills/game-soul/scripts/ideas.py."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "skills/game-soul/scripts/ideas.py"
PROMPT = "a small game about a bridge, for my phone. I would tell a friend about the last crossing"


def run(*args):
    done = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                          capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in done.stderr, done.stderr
    return done.returncode, json.loads(done.stdout)


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def first(**change):
    return {"written_by": "fresh agent, only the prompt", "prompt": PROMPT,
            "ideas": [f"first idea number {i}" for i in range(10)],
            "habits": [{"does": f"every game does {name}", "why": "a limit of old machines",
                        "now": "it costs the player time"}
                       for name in ("this", "that", "both", "more", "less", "neither")], **change}


def problems(tmp_path, data, command="check"):
    code, out = run(command, write(tmp_path / "ideas.json", data))
    return code, "\n".join(out["data"].get("problems", []))


@pytest.fixture
def search(tmp_path):
    """A search that follows every step; the ideas are abstract on purpose."""
    out = tmp_path / "drawn.json"
    code, said = run("draw", write(tmp_path / "first.json", first()), "--out", out)
    assert code == 0, said
    data = json.loads(out.read_text(encoding="utf-8"))
    data.update(author="idea writer", judge="fresh judge", ideas=[
        {"id": f"i{n:02}", "start": s["id"], "line": f"sentence {n}", "keeps": "about a bridge",
         "verb": f"verb {n}", "conflict": f"conflict {n}", "place": f"place {n}",
         "nearest": {"first_idea": "first idea number 1", "same": False,
                     "difference": "the player does this other thing with the hands"}}
        for n, s in enumerate(data["starts"], 1)])
    data["shown"] = [{"idea": i, "rule": "one rule", "feeling": "one feeling",
                      "first_minute": "the hands do this and the screen answers",
                      "decision": {"when": "each time the player meets the edge of it",
                                   "between": ["spend it here now", "keep it for afterwards"]},
                      "turns": ["somebody else uses it before the player can",
                                "it is needed twice but only one is left",
                                "what was saved becomes the obstacle at last"],
                      "fits": "only here would anybody need to do such a thing",
                      "without": {"left": "walking from one side to the other",
                                  "same_game": False, "holds_together": True},
                      "known": ["this", "that"], "new": ["the other"], "new_in": ["mechanic"],
                      "market": {"game": "a shipped game", "worked": "this", "failed": "that",
                                 "source": "https://example.com/review"}}
                     for i in ("i02", "i05", "i09")]
    data["chosen"] = {"idea": "i05", "by": "person", "words": "the second one"}
    return data


def test_a_search_that_follows_the_steps_passes(tmp_path, search):
    code, found = problems(tmp_path, search)
    assert code == 0, found


def test_the_first_ideas_come_before_the_draw(tmp_path):
    for change in ({"ideas": ["one", "two"]}, {"written_by": ""}, {"prompt": " "},
                   {"habits": []}, {"habits": [{"does": "every game does this"}] * 6}):
        path = write(tmp_path / "first.json", first(**change))
        code, _ = run("draw", path, "--out", tmp_path / "ideas.json")
        assert code == 1 and not (tmp_path / "ideas.json").exists()


def test_the_points_are_drawn_once_and_at_random(tmp_path):
    path, drawn = write(tmp_path / "first.json", first()), set()
    for n in range(4):
        out = tmp_path / f"ideas-{n}.json"
        assert run("draw", path, "--out", out)[0] == 0
        drawn.add(json.dumps(json.loads(out.read_text(encoding="utf-8"))["starts"]))
    assert len(drawn) == 4
    assert run("draw", path, "--out", tmp_path / "ideas-0.json")[0] == 2


def test_the_points_are_the_ones_the_program_drew(tmp_path, search):
    search["starts"][0]["ask"] = "What if it were nicer?"
    code, found = problems(tmp_path, search)
    assert code == 1 and "not the points this program drew" in found


def test_the_card_recommends_nothing(tmp_path, search):
    del search["chosen"]
    code, out = run("card", write(tmp_path / "ideas.json", search))
    assert code == 0 and {o["idea"] for o in out["data"]["options"]} == {"i02", "i05", "i09"}
    assert "recommend" not in json.dumps(out).lower()
    assert "'chosen.idea'" in problems(tmp_path, search)[1]
    search["shown"][0]["recommended"] = True
    assert "no idea is recommended" in problems(tmp_path, search, "card")[1]


def same(data):
    data["ideas"][1]["nearest"]["same"] = True


def one_agent(data):
    data["judge"] = "Idea Writer"


def repeated(data):
    for idea in data["ideas"]:
        idea["verb"] = "jump"


def lost_start(data):
    data["ideas"].pop()


def plays_the_same(data):
    data["shown"][0]["without"]["same_game"] = True


def does_not_fit(data):
    data["shown"][0]["without"]["holds_together"] = False


def said_twice(data):
    data["shown"][0]["fits"] = data["shown"][0]["first_minute"]


def edit(field, value, where="shown", index=0):
    def change(data):
        data[where][index][field] = value
    return change


@pytest.mark.parametrize("change, problem", [
    (same, "first idea in other words"),
    (one_agent, "two different agents"),
    (repeated, "the ideas repeat themselves"),
    (repeated, "same 'verb'"),
    (lost_start, "every starting point needs an idea"),
    (edit("keeps", "a dragon", "ideas"), "'keeps' must copy"),
    (edit("nearest", None, "ideas"), "'nearest.first_idea'"),
    (edit("new", []), "one or two new things"),
    (edit("new", ["a", "b", "c"]), "one or two new things"),
    (edit("known", ["this"]), "'known' needs"),
    (edit("first_minute", "it is fun"), "'first_minute' must say"),
    (edit("decision", {"when": "it happens by itself while they watch"}), "'decision' needs"),
    (edit("turns", ["more enemies"]), "the rule is a decoration"),
    (plays_the_same, "when the hands would do the same"),
    (does_not_fit, "'holds_together' true"),
    (said_twice, "repeat the words of another field"),
    (lambda d: d["chosen"].update(by="delegated"), "'chosen.why'"),
    (edit("new_in", ["story"]), "not only story"),
    (edit("market", {"game": "x", "worked": "y", "failed": "z"}), "'market' needs"),
    (edit("idea", "i05"), "show 3 different ideas"),
    (edit("idea", "nothing"), "must be the id of an idea"),
    (lambda d: d.update(chosen={"idea": "i01", "by": "me"}), "'chosen'"),
    (lambda d: d.update(fixed={"place": "on the moon"}), "words copied from the prompt")])
def test_a_bad_search_is_refused(tmp_path, search, change, problem):
    change(search)
    code, found = problems(tmp_path, search)
    assert code == 1 and problem in found


def test_what_the_person_said_holds(tmp_path, search):
    for idea in search["ideas"]:
        idea["place"] = "a bridge"
    assert problems(tmp_path, search)[0] == 1
    search["fixed"] = {"place": "a bridge"}
    code, found = problems(tmp_path, search)
    assert code == 0, found
    own = "a game where you carry one stone at a time and the bridge forgets you"
    assert problems(tmp_path, {"prompt": f"I want {own}.", "own_idea": own})[0] == 0
    code, found = problems(tmp_path, {"prompt": "make me a game", "own_idea": own})
    assert code == 1 and "goes through draw" in found


def test_a_search_made_before_the_habits_keeps_its_idea(tmp_path, search):
    del search["habits"]
    search["starts"] = [{"id": s["id"], "eyes": "a", "limit": "b", "worked": "c"}
                        for s in search["starts"]]
    for entry in search["shown"]:
        for key in ("decision", "turns", "fits", "without"):
            del entry[key]
    code, found = problems(tmp_path, search)
    assert code == 0, found


def test_every_habit_is_doubted(search):
    assert {s["habit"] for s in search["starts"]} == {h["does"] for h in search["habits"]}


def test_no_network_is_said_not_hidden(tmp_path, search):
    search["shown"][0]["market"] = {"game": "a", "worked": "b", "failed": "c",
                                    "unchecked": "the network is off"}
    assert problems(tmp_path, search)[0] == 0


@pytest.mark.parametrize("content", ["[]", "{", '{"ideas": 3, "shown": {"a": 1}, "fixed": []}'])
def test_a_broken_file_never_crashes(tmp_path, content):
    path = tmp_path / "ideas.json"
    path.write_text(content, encoding="utf-8")
    assert run("check", path)[0] in (1, 2)


def test_a_brief_with_no_chosen_idea_is_told_while_the_person_is_there(tmp_path):
    root = SCRIPT.parents[3]
    brief = json.loads((root / "evals/one-shot/jam-2d-web.json").read_text(encoding="utf-8"))
    path = write(tmp_path / "brief.json", brief)

    def warned():
        done = subprocess.run([sys.executable, str(root / "skills/game-orchestrator/scripts/"
                                                   "orchestrate.py"), "check-brief", str(path),
                               "--json"], capture_output=True, text=True, encoding="utf-8")
        assert done.returncode == 0
        return any("no idea was searched" in w for w in json.loads(done.stdout)["warnings"])
    assert warned()
    (tmp_path / "soul").mkdir()
    write(tmp_path / "soul/ideas.json", {})
    assert not warned()
