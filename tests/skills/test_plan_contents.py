"""What every plan of orchestrate.py holds: soul, devices, art, sound, tests and an ending."""

import copy
import json

import pytest
from delivery_project import make_project
from plan_runs import BRIEFS, SKILL_NAMES, brief_of, by_part, drive, finish, init, load, run


def test_engine_content_folder_prefixes_game_content(tmp_path):
    _, plan = init(tmp_path, brief_of("aaa-3d-unreal"))
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    assert load(plan)["content_root"] == "Content/IronMeridian/"
    assert tasks["level-01"]["owns"] == ["Content/IronMeridian/levels/level-01/",
                                         "docs/levels/level-01.json",
                                         "docs/levels/routes/level-01.json"]
    assert tasks["pillars"]["owns"] == ["docs/design.md", "docs/signature-rule.json"]
    assert tasks["playtest-harness"]["owns"] == ["tests/", "tools/bot/"]


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_designs_for_each_device_and_proves_every_screen(tmp_path, brief):
    data = json.loads(brief.read_text(encoding="utf-8"))
    _, plan_path = init(tmp_path, data)
    tasks = by_part(plan_path)
    mobile = any(p["device"] == "mobile" for p in data["platform"]["profiles"])
    assert tasks["platform-plan"]["phase"] == "design" and tasks["platform-plan"]["essential"]
    assert "platform-plan" in tasks["mechanics"]["depends"]
    assert "platform-plan" in tasks["hud"]["depends"]
    assert tasks["platform-review"]["essential"]
    assert "platform-review" in tasks["final-review"]["depends"]
    for task_id in ("platform-plan", "mechanics", "core-loop", "level-progression", "hud",
                    "menus", "onboarding", "performance", "platform-review"):
        assert "platform-profile" in tasks[task_id]["skills"], task_id
    accepts = " ".join(tasks["platform-review"]["accept"])
    assert "check_platform.py ui" in accepts and "check_platform.py captures" in accepts
    assert ("touch-controls" in tasks) == mobile
    assert ("mobile-lifecycle" in tasks) == mobile
    if mobile:
        assert {"touch-controls", "mobile-lifecycle"} <= set(tasks["integration"]["depends"])
        assert tasks["touch-controls"]["essential"]


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_guards_the_soul(tmp_path, brief):
    data = json.loads(brief.read_text(encoding="utf-8"))
    _, plan_path = init(tmp_path, data)
    tasks = by_part(plan_path)
    assert tasks["soul-bible"]["phase"] == "design"
    assert "soul-bible" in tasks["pillars"]["depends"]
    assert tasks["soul-review"]["phase"] == "polish"
    assert "soul-review" in tasks["final-review"]["depends"]
    for task_id in ("soul-bible", "pillars", "mechanics", "art-direction", "audio-direction",
                    "characters", "soul-review"):
        assert "game-soul" in tasks[task_id]["skills"], task_id


def test_report_opens_with_the_soul(tmp_path):
    brief = copy.deepcopy(brief_of("jam-2d-web"))
    brief["soul"]["seed_source"] = "agent"
    brief_path, plan = init(tmp_path, brief)
    while batch := run("next", plan, "--max", "4")[1]["data"]["batch"]:
        for task in batch:
            finish(plan, task)
    out_md = tmp_path / "report.md"
    code, out = run("report", plan, "--brief", brief_path, "--decisions", tmp_path / "none.json",
                    "--out", out_md)
    assert code == 0, out
    report = out_md.read_text(encoding="utf-8")
    assert report.index("## The soul of the game") < report.index("## Acceptance criteria")
    assert brief["soul"]["odd_rule"] in report
    assert "You did not give a seed" in report


def test_soul_checks_follow_the_engine_content_folder(tmp_path):
    brief = copy.deepcopy(brief_of())
    brief["engine"] = "unity"
    _, plan = init(tmp_path, brief)
    dialogue = next(t for t in load(plan)["tasks"] if t["id"] == "dialogue")
    assert "Assets/_Game/dialogue/" in dialogue["owns"]
    assert any("Assets/_Game/dialogue/ Assets/_Game/quests/" in a for a in dialogue["accept"])
    assert not any("{content}" in a for t in load(plan)["tasks"] for a in t["accept"])


def test_designs_live_where_their_skills_write_them(tmp_path):
    """The mechanics sheet and level specs are owned at the paths the skills write, levels wait
    for a game-wide progression, and the fun gate may change the core code (it runs alone)."""
    _, plan = init(tmp_path, brief_of("indie-2d-godot"))
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    assert "docs/mechanics.json" in tasks["mechanics"]["owns"]
    assert any("lessons.py review" in a for a in tasks["mechanics"]["accept"])
    assert tasks["fun-gate"]["owns"] == []
    progression = tasks["level-progression"]
    assert "docs/levels/progression.json" in progression["owns"]
    assert "fun-gate" in progression["depends"]
    levels = [t for t in tasks.values() if t["id"].startswith("level-0")]
    assert levels
    for level in levels:
        assert level["depends"] == ["level-progression"]
        assert f"docs/levels/{level['id']}.json" in level["owns"]
        assert any("--bot-log" in a for a in level["accept"])


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_tests_every_mechanic_and_menu_before_release(tmp_path, brief):
    _, plan = init(tmp_path, json.loads(brief.read_text(encoding="utf-8")))
    tasks = by_part(plan)
    for task_id in ("test-plan", "feature-qa"):
        assert tasks[task_id]["essential"] and tasks[task_id]["role"] == "qa", task_id
        assert "feature-qa" in tasks[task_id]["skills"]
    assert {"menus", "fun-gate"} <= set(tasks["test-plan"]["depends"])
    joined = load(plan)["joined"]  # then the cases are written and played by one task
    assert joined or "test-plan" in tasks["integration"]["depends"]
    assert "feature-qa" in tasks["release-build"]["depends"]
    assert "feature-qa" in tasks["final-review"]["depends"]
    for task_id in ("test-plan", "feature-qa"):
        assert any("qa_cases.py check" in a for a in tasks[task_id]["accept"]), task_id
    # the whole plan is played once per delivery, not again in every task
    played = [t["id"] for t in load(plan)["tasks"] if any(
        "qa_cases.py check" in a and "--routes-only" not in a for a in t["accept"])]
    assert played == [tasks["feature-qa"]["id"]]
    assert any("--check" in a for a in tasks["feature-qa"]["accept"])


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_makes_music_and_sound_and_proves_them_in_game(tmp_path, brief):
    _, plan = init(tmp_path, json.loads(brief.read_text(encoding="utf-8")))
    tasks = by_part(plan)
    for task_id in ("soul-bible", "art-direction", "audio-direction", "music", "sfx",
                    "audio-system", "integration", "soul-review", "final-review"):
        assert tasks[task_id]["essential"], task_id
    assert "docs/audio-map.json" in tasks["audio-direction"]["owns"]
    assert "level-progression" in tasks["music"]["depends"]
    assert any("check_audio_map.py files" in a and "--only music" in a
               for a in tasks["music"]["accept"])
    assert any("check_audio_map.py play" in a for a in tasks["integration"]["accept"])
    assert any("check_audio_map.py play" in a for a in tasks["final-review"]["accept"])
    assert all(any("check_audio_map.py play" in a for a in t["accept"])
               for t in tasks.values() if t["id"].startswith("polish-"))
    assert any("check_soul.py cohesion" in a for a in tasks["soul-review"]["accept"])
    assert "{content}" not in json.dumps(tasks["audio-direction"])


def test_essential_tasks_are_replaced_never_cut(tmp_path):
    brief, plan = init(tmp_path, brief_of("jam-2d-web"))
    code, out = run("set", plan, "audio", "skipped", "--note", "fluidsynth missing")
    assert code == 2
    assert "essential" in out["summary"] and "--replaces audio" in out["summary"]
    smaller = {"id": "music-one-loop", "phase": "production", "role": "audio",
               "title": "One looping cue for every state, built-in synth",
               "owns": ["audio/music/"], "depends": ["game-design"],
               "accept": ["check_audio_map.py files docs/audio-map.json --only music exits 0"]}
    code, out = run("add", plan, "--task", json.dumps(smaller), "--replaces", "audio")
    assert code == 0, out
    added = next(t for t in load(plan)["tasks"] if t["id"] == "music-one-loop")
    assert added["essential"] and added["replaces"] == "audio"
    assert run("set", plan, "audio", "skipped", "--note", "replaced by music-one-loop")[0] == 0
    code, out = run("set", plan, "music-one-loop", "skipped", "--note", "no time")
    assert code == 2
    assert run("set", plan, "store-page", "skipped", "--note", "not essential")[0] == 0
    while batch := run("next", plan, "--max", "4")[1]["data"]["batch"]:
        for task in batch:
            finish(plan, task)
    code, out = run("report", plan, "--brief", brief, "--out", tmp_path / "report.md")
    assert code == 0, out
    assert "replaced by music-one-loop" in (tmp_path / "report.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_art_task_follows_the_style_profile(tmp_path, brief):
    _, plan = init(tmp_path, json.loads(brief.read_text(encoding="utf-8")))
    tasks = by_part(plan)
    for tid in ("art-direction", "characters", "environment-art", "vfx", "hud"):
        assert "art-style-profiles" in tasks[tid]["skills"], tid
    accepts = " ".join(tasks["art-direction"]["accept"])
    assert "style_profile.py check" in accepts


@pytest.mark.parametrize(("genre", "skill"), [
    ("metroidvania", "metroidvania"), ("RTS", "strategy-rts"), ("fighting", "fighting-game"),
    ("Racing", "racing"), ("stealth", "stealth"), ("kart racing", "racing"),
    ("action roguelite", "roguelike"), ("roguelike deckbuilder", "card-game")])
def test_genre_names_reach_their_genre_skill(tmp_path, genre, skill):
    brief = brief_of()
    brief["genre"] = genre
    _, plan = init(tmp_path, brief)
    skills = {name for task in load(plan)["tasks"] for name in task["skills"]}
    assert skill in skills
    assert skill in SKILL_NAMES


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_3d_plans_refuse_engine_primitives_for_models(tmp_path, brief):
    data = json.loads(brief.read_text(encoding="utf-8"))
    _, plan = init(tmp_path, data)
    tasks = by_part(plan)
    if data["dims"] == "2d":
        assert "model-map" not in tasks and "model-swap" not in tasks
        assert not any("check_model_map.py" in a for t in tasks.values() for a in t["accept"])
        return
    assert tasks["model-map"]["essential"] and tasks["model-swap"]["essential"]
    assert "docs/model-map.json" in tasks["model-map"]["owns"]
    assert "model-map" in tasks["characters"]["depends"]
    assert "model-sourcing" in tasks["characters"]["skills"]
    for task_id, wanted in (("characters", "--roles player,character,creature --final"),
                            ("environment-art", "--roles object --final"),
                            ("model-swap", "scenes docs/model-map.json"),
                            ("final-review", "scenes docs/model-map.json")):
        assert any("check_model_map.py" in a and wanted in a for a in tasks[task_id]["accept"])
    levels = [t for t in tasks if t.startswith("level-") and t != "level-progression"]
    assert set(levels) <= set(tasks["model-swap"]["depends"])
    assert "model-swap" in tasks["integration"]["depends"]


def test_aaa_target_is_scored_in_art_levels_and_final_review(tmp_path):
    brief = brief_of("aaa-3d-unreal")
    assert brief["visual_target"] == "aaa"
    _, plan = init(tmp_path / "aaa", brief)
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    for tid in ("art-direction", "environment-art", "final-review"):
        assert any("--target aaa" in a or "AAA target" in a for a in tasks[tid]["accept"]), tid
    without = {k: v for k, v in brief.items() if k != "visual_target"}
    _, plan = init(tmp_path / "plain", without)
    accepts = " ".join(a for t in load(plan)["tasks"] for a in t["accept"])
    assert "--target aaa" not in accepts


def test_every_run_is_scored_against_its_style_target(tmp_path):
    brief = {k: v for k, v in brief_of("indie-2d-godot").items() if k != "visual_target"}
    _, plan = init(tmp_path, brief)
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    for tid in ("art-direction", "environment-art", "final-review"):
        text = " ".join(str(a) for a in tasks[tid]["accept"])
        assert "style target" in text or "Style target" in text, tid
    assert "style-targets.md" in " ".join(str(a) for a in tasks["art-direction"]["accept"])


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_dresses_its_places_and_films_the_whole_game(tmp_path, brief):
    data = json.loads(brief.read_text(encoding="utf-8"))
    _, plan = init(tmp_path, data)
    tasks = by_part(plan)
    scenery = tasks["environment-art"]
    assert "set-dressing" in scenery["skills"] and "docs/dressing/" in scenery["owns"]
    assert "cinematography" in tasks["art-direction"]["skills"]
    if "cinematics" in tasks:
        assert "cinematography" in tasks["cinematics"]["skills"]
    checks = {tid: " ".join(t["accept"]) for tid, t in tasks.items()}
    in_3d = data["dims"] != "2d"
    assert ("dress_place.py check" in checks["environment-art"]) is in_3d
    assert ("lens_calc.py plan docs/lens-plan.csv" in checks["art-direction"]) is in_3d
    if in_3d:
        assert "explore row of docs/lens-plan.csv" in checks["model-swap"]


def small_brief(kind):
    brief = brief_of("jam-2d-web")
    brief.update(deliverable=kind, deliverable_asked=f"just a {kind}")
    for key in ("soul", "style_family"):
        brief.pop(key)
    return brief


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_writes_the_contract_before_code_and_proves_the_ending(tmp_path, brief):
    _, plan = init(tmp_path, json.loads(brief.read_text(encoding="utf-8")))
    tasks = by_part(plan)
    assert tasks["completion-contract"]["essential"]
    assert "completion-contract" in tasks["core-loop"]["depends"]
    assert any("check_completion.py play" in a for a in tasks["integration"]["accept"])
    assert "showcase" not in tasks


@pytest.mark.parametrize("mode", ["oneshot", "phased"])
@pytest.mark.parametrize(("kind", "has", "lacks"), [
    ("tech-demo", "showcase", {"core-loop", "fun-gate", "music", "level-01", "menus", "story"}),
    ("prototype", "fun-gate", {"showcase", "music", "level-01", "menus", "story"})])
def test_a_small_request_gets_a_small_plan_that_finishes(tmp_path, kind, has, lacks, mode):
    brief, plan = init(tmp_path / ".forjia", {**small_brief(kind), "mode": mode})
    ids = {t["id"] for t in load(plan)["tasks"]}
    assert has in ids and not ids & lacks and len(ids) < 15
    assert {"completion-contract", "small-build", "final-review"} <= ids
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    # a tech demo is built only after someone else reviewed what it shows and sounds like
    review = ["look-and-sound"] if kind == "tech-demo" else []
    assert (review or [has])[0] in tasks["small-build"]["depends"]
    assert all(has in tasks[r]["depends"] and tasks[r]["role"] == "qa" for r in review)
    make_project(tmp_path)
    contract = {"deliverable": kind, "question": "Is hopping fun?",
                "shows": [{"id": "hop", "what": "the hop", "pass": "seen in the capture"}]}
    (tmp_path / "docs/completion.json").write_text(json.dumps(contract), encoding="utf-8")
    log = tmp_path / ".forjia/bot-runs/final-review/game/events.jsonl"
    log.write_text(json.dumps({"t": 1, "event": "shown", "id": "hop"}), encoding="utf-8")
    drive(plan)
    code, out = run("report", plan, "--brief", brief, "--out", tmp_path / "report.md",
                    "--root", tmp_path)
    assert code == 0, out
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert f"This is a {kind}, as you asked" in report and "The soul of the game" not in report
