"""game-completion: the contract of what was asked, and the bot proof that the game ends."""

import copy
import json
import subprocess
import sys

import pytest
from delivery_project import CONTRACT, ROOT, make_project, write

SCRIPT = ROOT / "skills/game-completion/scripts/check_completion.py"
GENRES = json.loads((ROOT / "skills/game-completion/assets/genre-pieces.json")
                    .read_text(encoding="utf-8"))["genres"]
LOG = ".forjia/bot-runs/final-review/game/events.jsonl"


def check(*args):
    done = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                          capture_output=True, text=True, encoding="utf-8")
    return done.returncode, json.loads(done.stdout)


def problems(command, root):
    code, out = check(command, "--root", root)
    assert code in (0, 1), out
    assert (code == 0) == (not out["data"]["problems"])
    return out["data"]["problems"]


@pytest.fixture(scope="module")
def finished(tmp_path_factory):
    return make_project(tmp_path_factory.mktemp("finished") / "game")


@pytest.fixture
def root(finished, tmp_path):
    import shutil
    return shutil.copytree(finished, tmp_path / "game")


def rewrite(root, keep=lambda e: True, change=lambda e: e):
    log = root / LOG
    events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    log.write_text("".join(json.dumps(change(e)) + "\n" for e in events if keep(e)),
                   encoding="utf-8")


def contract(root, **change):
    data = {**copy.deepcopy(CONTRACT), **change}
    write(root / "docs/completion.json", {k: v for k, v in data.items() if v is not None})


def test_a_finished_game_passes(root):
    assert problems("plan", root) == [] and problems("play", root) == []


# ------------------------------------------------------------------ contract


@pytest.mark.parametrize(("change", "expected"), [
    ({"endings": []}, "a full game can be finished"),
    ({"win": None}, "win.how"),
    ({"lose": None}, "lose.how"),
    ({"lose": {"how": "falls", "screen": "nowhere"}}, "not a screen of docs/menu-flow.json"),
    ({"pieces": CONTRACT["pieces"][1:]}, "'run-goal' is missing"),
    ({"pieces": [{"id": "run-goal", "cut": "no time"}, *CONTRACT["pieces"][1:]]},
     "'run-goal' is core"),
    ({"pieces": [{"id": "run-goal", "later": "next"}, *CONTRACT["pieces"][1:]]},
     "only a demo or a trial"),
    ({"endless": {"record": "best floor"}}, "endless.asked"),
    ({"deliverable": "demo"}, "the person asked for full-game"),
    ({"arc": {**CONTRACT["arc"], "climax": {"what": "x", "at": "floor-1"}}}, "in play order"),
    ({"arc": {**CONTRACT["arc"], "climax": {"what": "x", "at": "floor-9"}}}, "arc.climax.at")])
def test_a_contract_with_a_hole_is_refused(root, change, expected):
    contract(root, **change)
    assert any(expected in p for p in problems("plan", root)), problems("plan", root)
    assert problems("play", root)  # a broken contract proves nothing


def test_a_core_piece_may_be_replaced_by_a_built_one(root):
    contract(root, pieces=[{"id": "run-goal", "cut": "the lamp is the goal",
                            "replaced_by": "great-lamp"},
                           {"id": "great-lamp", "how": "lit at the top"},
                           *CONTRACT["pieces"][1:]])
    assert problems("plan", root) == []


def test_a_story_must_be_resolved(root):
    write(root / ".forjia/brief.json", {"deliverable": "full-game", "genre": "roguelike",
                                        "scope": "indie", "content": {"narrative": True}})
    assert problems("plan", root) == []
    ending = {**CONTRACT["endings"][0], "kind": "win"}
    contract(root, endings=[ending], story=None)
    found = problems("plan", root)
    assert any("ends it" in p for p in found) and any("story.question" in p for p in found)


def test_every_ending_of_the_story_graph_is_in_the_contract(root):
    write(root / "docs/story-graph.json", {"nodes": [{"id": "lamp-lit", "ending": True},
                                                     {"id": "drowned", "ending": True}]})
    assert [p for p in problems("plan", root) if "'drowned'" in p]


def test_a_genre_with_no_list_names_its_own_pieces(root):
    write(root / ".forjia/brief.json", {"deliverable": "full-game", "genre": "gardening poem",
                                        "scope": "jam"})
    contract(root)
    assert any("research it" in p and "at least 2" in p for p in problems("plan", root))
    code, out = check("pieces", "gardening poem")
    assert code == 0 and "Not a failure" in out["summary"] and "'from'" in out["summary"]
    own = [{"id": f"p{i}", "how": "x", "from": "A Short Hike"} for i in range(2)]
    contract(root, pieces=own)
    assert problems("plan", root) == []


def test_a_demo_and_a_trial_close_on_purpose(root):
    brief = {"deliverable": "full-game", "genre": "roguelike", "scope": "indie",
             "reach": "one-level"}
    write(root / ".forjia/brief.json", brief)
    assert any("a trial closes like a demo" in p for p in problems("plan", root))
    contract(root, deliverable="demo", whole_game_ending="The great lamp is lit",
             endings=[{**CONTRACT["endings"][0], "kind": "demo"}],
             pieces=[{"id": "run-goal", "later": "the top floor"}, *CONTRACT["pieces"][1:]])
    assert problems("plan", root) == []
    write(root / ".forjia/plan.json", {"reach": "full"})  # extended: the full game is owed
    assert any("asked for full-game" in p for p in problems("plan", root))


# ------------------------------------------------------------------ play


@pytest.mark.parametrize(("keep", "expected"), [
    (lambda e: e["event"] != "ending", "the ending never started"),
    (lambda e: e.get("id") != "floor-4", "never reached the climax"),
    (lambda e: not (e.get("state") == "title" and e["t"] > 1), "never reached the state 'title'"),
    (lambda e: not (e.get("state") == "title" and e["t"] < 1), "never reached the opening"),
    (lambda e: e.get("state") != "game_over", "no bot run lost"),
    (lambda e: e.get("id") != "permadeath", "piece 'permadeath' never happened")])
def test_a_game_the_bot_did_not_finish_is_refused(root, keep, expected):
    rewrite(root, keep)
    assert any(expected in p for p in problems("play", root)), problems("play", root)


def test_an_ending_that_flashes_by_is_refused(root):
    rewrite(root, change=lambda e: {**e, "t": 21.0} if e["t"] in (28.0, 28.1) else e)
    assert any("it is a flash" in p for p in problems("play", root))


@pytest.mark.parametrize("change", [{"cheats": True}, {"level": "floor-4"}, {"passed": False},
                                    {"policy": "random"}])
def test_only_a_clean_run_of_the_whole_game_proves_the_ending(root, change):
    file = root / LOG.replace("events.jsonl", "result.json")
    write(file, {**json.loads(file.read_text(encoding="utf-8")), **change})
    assert problems("play", root)


def test_a_tech_demo_proves_only_what_it_shows(root):
    write(root / ".forjia/brief.json", {"deliverable": "tech-demo"})
    contract(root, deliverable="tech-demo", shows=[{"id": "water", "what": "w", "pass": "60 fps"}])
    assert any("'water' never worked" in p for p in problems("play", root))
    rewrite(root, change=lambda e: {"t": 1, "event": "shown", "id": "water"})
    assert problems("play", root) == []


# ------------------------------------------------------------------ genres


@pytest.mark.parametrize(("words", "genres", "skills"), [
    ("Action Roguelite", ["roguelike"], ["roguelike"]),
    ("roguelike deckbuilder", ["roguelike", "card-game"], ["card-game"]),
    ("puzzle platformer", ["puzzle", "platformer"], ["puzzle", "platformer"]),
    ("survival horror", ["horror"], []),
    ("visual novels", ["narrative"], ["visual-novel"]),
    ("flight simulator", ["vehicle-sim"], []),
    ("space sim", ["vehicle-sim"], []),
    ("farming simulator", ["management"], []),
    ("open world RPG", ["open-world", "rpg"], ["rpg"]),
    ("physics puzzles", ["physics-puzzle"], []),
    ("gardening poem", [], [])])
def test_genres_are_read_from_any_wording(words, genres, skills):
    code, out = check("pieces", words)
    assert code == 0 and (out["data"]["genres"], out["data"]["skills"]) == (genres, skills)


def test_the_genre_table_is_sound():
    names = [n for gid, g in GENRES.items() for n in (gid, *g["aliases"])]
    plain = [n.replace("-", " ") for n in names]
    assert len(plain) == len(set(plain))
    for gid, genre in GENRES.items():
        assert genre["skill"] is None or (ROOT / "skills" / genre["skill"]).is_dir(), gid
        assert sum(p["core"] for p in genre["pieces"]) >= 2, gid


def test_bad_input_is_reported(root, tmp_path):
    assert check("plan", "--root", tmp_path / "none")[0] == 2
    (root / "docs/completion.json").write_text("{", encoding="utf-8")
    assert check("plan", "--root", root)[0] == 2
