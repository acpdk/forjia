"""Tests for skills/signature-rule/scripts/signature.py. The rule is abstract on purpose."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/signature-rule/scripts/signature.py"
RULE = {
    "scope": "jam", "rule": "whatever the player puts down stays there for good",
    "habit": {"does": "levels start clean again", "why": "memory was small", "now": "it is not"},
    "keeps": ["running", "jumping"],
    "decision": {"when": "every time the hands are full near a gap",
                 "options": [{"do": "drop it here", "gives": "a step now", "costs": "the way back"},
                             {"do": "carry it on", "gives": "a step later", "costs": "slow feet"}]},
    "consequences": [
        {"id": "steps", "because": "things stay, so they can be stood upon",
         "play": "build a path out of what was carried"},
        {"id": "walls", "because": "things stay, so they close the way too",
         "play": "leave room to come back through later"},
        {"id": "trail", "because": "things stay, so others can follow them",
         "play": "mislead whoever is chasing with false signs"}],
    "reversal": {"consequence": "trail", "moment": "the pursuer arrives first by that same path"},
    "mechanics": ["put"],
    "serves": {"levels": "each place needs more steps than there are things",
               "camera": "it shows from above what was left behind",
               "look": "old things fade but never vanish entirely",
               "sound": {"unused": "nothing to add"}, "story": {"unused": "there is no story"},
               "ui": {"unused": "the place says it"}},
    "off": "index.html?rule=off", "author": "designer", "judge": "guardian",
    "verdict": {"left": "running and jumping over gaps to a door", "same_game": False,
                "holds_together": True, "closest_game": "a shipped game",
                "only_here": "what to give up behind them for good",
                "source": "https://example.com/page"}}
SHEET = {"mechanics": [{"id": "put", "core": True}, {"id": "run", "core": False}]}
LEVELS = {"levels": [{"id": "level-01", "purpose": "teach", "rule": ["steps"]},
                     {"id": "level-02", "purpose": "rest"},
                     {"id": "level-03", "purpose": "test", "rule": ["walls", "trail"]}]}


def run(*args):
    done = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                          capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in done.stderr, done.stderr
    out = json.loads(done.stdout)
    return done.returncode, "\n".join(out.get("data", {}).get("problems", [])), out


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def log(path, level, events, result="win"):
    rows = [{"event": "run_start", "level": level}, *events,
            {"event": "run_end", "result": result}]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps({"run": "r", "t": i, **row})
                              for i, row in enumerate(rows)), encoding="utf-8")


def met(*names):
    return [{"event": "rule", "id": name} for name in names]


@pytest.fixture
def rule(tmp_path):
    return write(tmp_path / "rule.json", RULE)


def test_a_rule_the_player_decides_with_passes(tmp_path, rule):
    sheet = write(tmp_path / "sheet.json", SHEET)
    code, found, _ = run("card", rule, "--mechanics", sheet, "--judged")
    assert code == 0, found


def change(path, value):
    def apply(data):
        *keys, last = path
        for key in keys:
            data = data[key]
        data[last] = value
    return apply


@pytest.mark.parametrize("breaks, problem", [
    (change(["decision", "options"], RULE["decision"]["options"][:1]), "the rule plays itself"),
    (change(["decision", "when"], ""), "'decision.when'"),
    (change(["consequences"], RULE["consequences"][:2]), "the rule is too small"),
    (change(["consequences", 1, "play"], RULE["consequences"][0]["play"]), "plays the same as"),
    (change(["reversal", "consequence"], "none"), "'reversal' needs"),
    (change(["serves", "levels"], {"unused": "no use for it"}), "levels among them"),
    (change(["serves", "sound"], ""), "'serves.sound'"),
    (change(["mechanics"], ["run"]), "still the genre's"),
    (change(["keeps"], []), "new in everything"),
    (change(["habit"], {}), "'habit' needs"),
    (change(["off"], ""), "'off' must say"),
    (change(["judge"], "Designer"), "two different agents"),
    (change(["verdict", "same_game"], True), "the rule is a decoration"),
    (change(["verdict", "holds_together"], False), "need each other"),
    (change(["verdict", "only_here"], ""), "'only_here'"),
    (change(["scope"], "tiny"), "'scope' must be")])
def test_a_rule_that_is_only_told_is_refused(tmp_path, breaks, problem):
    data = copy.deepcopy(RULE)
    breaks(data)
    code, found, _ = run("card", write(tmp_path / "rule.json", data), "--judged", "--mechanics",
                         write(tmp_path / "sheet.json", SHEET))
    assert code == 1 and problem in found


def test_a_bigger_game_needs_more_of_the_rule(rule):
    assert run("card", rule)[0] == 0
    assert "needs 5" in run("card", rule, "--scope", "indie")[1]


def test_levels_develop_the_rule(tmp_path, rule):
    assert run("levels", rule, write(tmp_path / "p.json", LEVELS))[0] == 0
    data = copy.deepcopy(LEVELS)
    data["levels"][1] = {"id": "level-02", "purpose": "develop", "rule": ["steps"]}
    data["levels"][2]["rule"] = ["trail", "bigger"]
    _, found, _ = run("levels", rule, write(tmp_path / "p.json", data))
    assert "same consequences as the level before" in found
    assert "'walls' has no level" in found and "'bigger' is not a consequence" in found
    data["levels"] = [{"id": "a", "purpose": "teach", "rule": ["trail"]},
                      {"id": "b", "purpose": "test"}]
    _, found, _ = run("levels", rule, write(tmp_path / "p.json", data))
    assert "a level of any other game" in found and "before the second half" in found


def test_a_game_that_plays_the_same_without_its_rule_fails(tmp_path, rule):
    same = [{"event": "success", "what": "door"}]
    log(tmp_path / "on/a.jsonl", "level-01", [*met("steps", "walls", "trail"), *same])
    log(tmp_path / "off/a.jsonl", "off.level-01", same)
    both = ("play", rule, "--on", tmp_path / "on", "--off", tmp_path / "off")
    code, found, out = run(*both)
    assert code == 1 and "it decorates the game" in found
    assert out["data"]["same_without_the_rule"] == ["off.level-01"]
    log(tmp_path / "off/a.jsonl", "off.level-01", [], result="timeout")
    code, found, _ = run(*both)
    assert code == 0, found
    log(tmp_path / "off/a.jsonl", "off.level-01", met("steps"), result="timeout")
    assert "was not switched off" in run(*both)[1]
    log(tmp_path / "off/a.jsonl", "off.level-09", [])
    assert "no route was played both ways" in run(*both)[1]


def test_what_must_have_happened_depends_on_what_is_built(tmp_path, rule):
    log(tmp_path / "on/a.jsonl", "level-01", met("steps"))
    assert "'walls' never happened" in run("play", rule, "--on", tmp_path / "on")[1]
    levels = write(tmp_path / "p.json", LEVELS)
    assert run("play", rule, "--on", tmp_path / "on", "--levels", levels)[0] == 0
    assert "2 needed" in run("play", rule, "--on", tmp_path / "on", "--greybox")[1]
    log(tmp_path / "on/b.jsonl", "greybox", met("walls"))
    assert run("play", rule, "--on", tmp_path / "on", "--greybox")[0] == 0


SEEN = {"moments": [
    {"capture": "1.png", "shows": "the way back is open for now", "told_by": "the light floor",
     "read": "one can return through there", "same": True},
    {"capture": "2.png", "shows": "what was dropped closed that way", "told_by": "the dark pile",
     "read": "something heavy blocks the passage", "same": True}],
    "author": "artist", "judge": "reviewer"}


@pytest.fixture
def captures(tmp_path):
    for name in ("1.png", "2.png"):
        (tmp_path / name).write_bytes(name.encode())
    return tmp_path


def look(folder, rule, sheet, *flags):
    return run("seen", rule, write(folder / "seen.json", sheet), "--root", folder, *flags)


@pytest.mark.parametrize("breaks, problem", [
    (change(["moments"], SEEN["moments"][:1]), "2 or more states"),
    (change(["moments", 1, "shows"], SEEN["moments"][0]["shows"]), "another state of the rule"),
    (change(["moments", 1, "capture"], "1.png"), "the look does not change"),
    (change(["moments", 1, "capture"], "3.png"), "'3.png' is missing"),
    (change(["moments", 0, "read"], ""), "'read' there"),
    (change(["moments", 0, "read"], SEEN["moments"][0]["shows"]), "is a copy of 'shows'"),
    (change(["moments", 0, "same"], False), "a stranger does not read"),
    (change(["judge"], "Artist"), "two different agents")])
def test_captures_must_show_the_rule_to_a_stranger(captures, rule, breaks, problem):
    code, found, _ = look(captures, rule, SEEN, "--judged")
    assert code == 0, found
    data = copy.deepcopy(SEEN)
    breaks(data)
    code, found, _ = look(captures, rule, data, "--judged")
    assert code == 1 and problem in found
    (captures / "2.png").write_bytes((captures / "1.png").read_bytes())
    assert "the look does not change" in look(captures, rule, SEEN)[1]


def test_the_judge_sees_the_captures_and_not_what_they_mean(captures, rule):
    unread = {"moments": [{k: m[k] for k in ("capture", "shows")} for m in SEEN["moments"]]}
    assert look(captures, rule, unread)[0] == 0
    assert look(captures, rule, unread, "--judged")[0] == 1
    code, _, out = look(captures, rule, unread, "--blind")
    assert code == 0 and out["data"]["captures"] == ["1.png", "2.png"]
    assert SEEN["moments"][0]["shows"] not in json.dumps(out)


def test_a_rule_the_look_does_not_serve_needs_no_captures(tmp_path, rule):
    nothing = tmp_path / "none.json"
    assert run("seen", rule, nothing, "--judged")[0] == 2
    data = copy.deepcopy(RULE)
    data["serves"]["look"] = {"unused": "the rule is only heard"}
    assert run("seen", write(tmp_path / "heard.json", data), nothing, "--judged")[0] == 0
    plain = write(tmp_path / "plain.json", {"none": "just a plain falling blocks game"})
    assert run("seen", plain, nothing, "--judged")[0] == 0


def test_only_the_person_gives_up_the_rule(tmp_path):
    plain = write(tmp_path / "rule.json", {"none": "just a plain falling blocks game"})
    asked = write(tmp_path / "asked.json", {"soul": {"odd_rule": "none"}})
    other = write(tmp_path / "other.json", {"soul": {"odd_rule": "things stay"}})
    assert run("card", plain, "--judged", "--brief", asked)[0] == 0
    assert "holds a rule" in run("card", plain, "--brief", other)[1]


@pytest.mark.parametrize("content", ["[]", "{", '{"consequences": 3, "serves": [], "mechanics": 1}',
                                     '{"scope": [], "decision": {"options": [1]}}'])
def test_a_broken_file_never_crashes(tmp_path, content):
    path = tmp_path / "rule.json"
    path.write_text(content, encoding="utf-8")
    assert run("card", path, "--judged")[0] in (1, 2)
    assert run("play", path, "--on", tmp_path / "nothing")[0] == 2
    assert run("seen", path, path, "--judged")[0] in (1, 2)


def test_the_plan_carries_the_rule():
    plan = json.loads((ROOT / "skills/game-orchestrator/assets/plan-template.json")
                      .read_text(encoding="utf-8"))
    checks = {t["id"]: json.dumps(t["accept"]) for t in plan["tasks"] if "accept" in t}
    for task, command in (("pillars", "card docs/signature-rule.json --judged"),
                          ("mechanics", "--mechanics docs/mechanics.json"),
                          ("fun-gate", "--greybox"), ("art-direction", "rule-seen.json --judged"),
                          ("environment-art", "rule-seen-levels.json --judged"),
                          ("level-progression", "signature.py levels"),
                          ("integration", "--off .forjia/rule-off/")):
        assert command in checks[task], task
