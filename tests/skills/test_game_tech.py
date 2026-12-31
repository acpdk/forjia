"""game-orchestrator: the physics, movement, world and netcode skills each kind of game gets."""

import json

import pytest
from plan_runs import ROOT, SKILL_NAMES, brief_of, init, load, run

DATA = json.loads((ROOT / "skills/game-orchestrator/assets/technology.json")
                  .read_text(encoding="utf-8"))
TECH = DATA["technologies"]
GENRES = json.loads((ROOT / "skills/game-completion/assets/genre-pieces.json")
                    .read_text(encoding="utf-8"))["genres"]
PHYSICS = {"game-math", "physics-tuning", "godot-physics", "unity-physics", "vehicle-physics"}


def make(content=None, **change):
    base = brief_of()
    del base["technology"]  # each test says its own, or tests a brief without one
    brief = {**base, **change}
    brief["content"] = {**brief["content"], **(content or {})}
    if brief["dims"] == "2d":
        brief["style_family"] = "pixel-art"
    return brief


def tasks_of(tmp_path, brief):
    _, path = init(tmp_path, brief)
    plan = load(path)
    return plan, {t["id"]: t for t in plan["tasks"]}


@pytest.mark.parametrize(("change", "content", "expected"), [
    ({"genre": "platformer", "dims": "2d", "scope": "jam"}, {},
     {"core-loop": {"physics-tuning", "godot-physics", "godot-2d-movement"}}),
    ({"genre": "kart racing", "engine": "unity"}, {},
     {"core-loop": {"vehicle-physics", "unity-physics"}, "vehicles": {"vehicle-physics"}}),
    ({"genre": "rts"}, {"multiplayer": "online"},
     {"core-loop": {"pathfinding", "deterministic-simulation"},
      "multiplayer": {"deterministic-simulation"}}),
    ({"genre": "fighting game", "dims": "2d"}, {"multiplayer": "online"},
     {"core-loop": {"deterministic-simulation"}, "multiplayer": {"rollback-netcode"}}),
    ({"genre": "shooter"}, {"multiplayer": "online"},
     {"core-loop": {"physics-tuning"}, "multiplayer": {"netcode-authoritative"}}),
    ({"genre": "roguelike", "dims": "2d"}, {}, {"generation": {"procedural-gen"}}),
    ({"genre": "flight simulator", "engine": "unity"}, {}, {"core-loop": {"unity-physics"}}),
    ({"genre": "space sim"}, {}, {"core-loop": {"physics-tuning", "game-math"}}),
    ({"genre": "tower defense", "dims": "2d"}, {}, {"enemies-ai": {"game-math", "pathfinding"}}),
    ({"genre": "rpg"}, {"enemies": False},
     {"npcs": {"npc-daily-life", "game-ai", "pathfinding", "godot-navigation"}}),
    ({"genre": "visual novel", "technology": ["living-characters"], "engine": "unity"}, {},
     {"npcs": {"npc-daily-life", "unity-navmesh"}}),
    ({"genre": "horror"}, {}, {"enemies-ai": {"godot-navigation"}}),
    ({"genre": "physics puzzle", "dims": "2d"}, {}, {"core-loop": {"physics-tuning"}}),
    ({"genre": "open world action rpg shooter", "engine": "unreal", "scope": "aaa",
      "technology": ["vehicles", "ragdolls", "destruction", "crowds"]}, {},
     {"world": {"terrain-systems", "open-world-streaming"}, "vehicles": {"vehicle-physics"},
      "character-motion": {"ragdoll-physics"}, "destruction": {"destruction"},
      "crowds": {"crowd-simulation"}, "enemies-ai": {"pathfinding"}})])
def test_each_kind_of_game_gets_its_skills(tmp_path, change, content, expected):
    _, tasks = tasks_of(tmp_path, make(content, **change))
    for tid, skills in expected.items():
        assert skills <= set(tasks[tid]["skills"]), tid


@pytest.mark.parametrize("genre", ["deckbuilder", "visual novel", "sokoban", "trivia"])
def test_a_card_game_loads_no_physics(tmp_path, genre):
    plan, tasks = tasks_of(tmp_path, make(genre=genre, dims="2d"))
    assert plan["technology"] == []
    assert not PHYSICS & {s for t in tasks.values() for s in t["skills"]}


@pytest.mark.parametrize("tid", TECH)
@pytest.mark.parametrize("engine", ["godot", "unity", "unreal", "threejs"])
def test_every_technology_reaches_a_task_with_real_skills(tmp_path, tid, engine):
    brief = make({"multiplayer": "online", "enemies": True}, engine=engine, technology=[tid],
                 genre="gardening poem")
    plan, tasks = tasks_of(tmp_path, brief)
    assert tid in plan["technology"]
    named = {s for t in tasks.values() for s in t["skills"]}
    assert named <= SKILL_NAMES
    for task, skills in TECH[tid]["tasks"].items():
        assert {s for s in skills if s[0] != "{"} <= set(tasks[task]["skills"]), task


@pytest.mark.parametrize("genre", ["shooter", "rts", "fighting game"])
@pytest.mark.parametrize(("engine", "multiplayer", "expected"), [
    ("threejs", "online", True), ("threejs", "local", False), ("godot", "online", False)])
def test_only_an_online_browser_game_gets_a_server_folder(tmp_path, genre, engine, multiplayer,
                                                          expected):
    _, tasks = tasks_of(tmp_path, make({"multiplayer": multiplayer}, genre=genre, engine=engine))
    task = tasks["multiplayer"]
    assert ("web-multiplayer" in task["skills"]) == expected
    assert ("server/" in task["owns"]) == expected
    assert any("web-multiplayer" in check for check in task["accept"]) == expected
    assert not any(path.endswith("/server/") for path in task["owns"])


def test_the_table_names_real_genres_and_placeholders():
    for tid, tech in TECH.items():
        named = set(tech["genres"]) | set(tech.get("online_genres", [])) - {"*"}
        assert named <= set(GENRES), tid
        assert set(tech.get("needs", [])) | set(tech.get("unless", [])) <= set(TECH), tid
        for skill in (s for skills in tech["tasks"].values() for s in skills):
            assert skill in SKILL_NAMES or skill in DATA["engines"], skill


def test_words_are_used_only_without_a_list(tmp_path):
    said = make(genre="gardening poem", pitch="A gardener drives a truck to the sea.")
    plan, _ = tasks_of(tmp_path / "words", said)
    assert {"vehicles", "water"} <= set(plan["technology"])
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(said), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 0 and "no 'technology' list" in out["warnings"][0]
    path.write_text(json.dumps({**said, "technology": ["vehicles"]}), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 0 and "water" in out["warnings"][0] and "vehicles" not in out["warnings"][0]
    plan, tasks = tasks_of(tmp_path / "list", {**said, "technology": []})
    assert plan["technology"] == [] and "vehicles" not in tasks


@pytest.mark.parametrize("wrong", ["vehicles", ["warp-drive"], [3], None])
def test_an_unknown_technology_is_refused(tmp_path, wrong):
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(make(technology=wrong)), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1 and any("'technology'" in p for p in out["data"]["problems"])


def test_a_technology_task_brings_its_check(tmp_path):
    _, tasks = tasks_of(tmp_path, make(technology=["ragdolls", "streamed-world"]))
    motion, world = (" ".join(tasks[t]["accept"]) for t in ("character-motion", "world"))
    assert "ragdoll_check.py" in motion and "ik_check.py" not in motion
    assert "stream_plan.py" in world and "terrain_plan.py" not in world
    for task in tasks.values():
        for line in task["accept"]:
            for part in line.split():
                if part.startswith("<skills>/") and part.endswith(".py"):
                    assert (ROOT / "skills" / part[len("<skills>/"):]).is_file(), part


def test_levels_wait_for_the_world_they_stand_on(tmp_path):
    _, tasks = tasks_of(tmp_path, make(technology=["terrain", "generated-content"]))
    assert {"world", "generation"} <= set(tasks["level-01"]["depends"])


def test_a_tech_demo_builds_its_technology_in_the_showcase(tmp_path):
    brief = make(deliverable="tech-demo", deliverable_asked="show the walls breaking",
                 technology=["destruction"])
    _, tasks = tasks_of(tmp_path, brief)
    assert "destruction" not in tasks
    assert {"destruction", "physics-tuning"} <= set(tasks["showcase"]["skills"])


def test_a_finished_level_is_not_reopened_by_a_world_added_later(tmp_path):
    brief_path, path = init(tmp_path, make(reach="one-level"))
    plan = load(path)
    for task in plan["tasks"]:
        task["status"] = "done"
    path.write_text(json.dumps(plan), encoding="utf-8")
    brief_path.write_text(json.dumps(make(reach="one-level", technology=["terrain"])),
                          encoding="utf-8")
    code, out = run("extend", path, "--brief", brief_path)
    assert code == 0, out
    after = {t["id"]: t for t in load(path)["tasks"]}
    assert after["world"]["status"] == "todo" and after["level-01"]["status"] == "done"
