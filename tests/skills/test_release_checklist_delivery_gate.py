"""Tests for skills/release-checklist/scripts/delivery_gate.py: a game is not delivered without
feature-qa's coverage all green, music the bridge heard, and CREDITS; goals the agent wrote for
itself never count."""

import json
import shutil

from delivery_project import (
    HEARD,
    MENUS,
    bot_run,
    case_route,
    gate,
    make_project,
    music_events,
    qa,
    write,
)


def problems(out: dict, check: str) -> list[str]:
    return out["data"]["checks"][check]["problems"]


def test_a_finished_project_passes(tmp_path):
    code, out = gate(make_project(tmp_path))
    assert code == 0, out
    assert out["data"]["checks"]["feature_qa"]["proven"] == 8
    assert out["data"]["checks"]["music"]["longest_audible_s"] == 14.0


def test_a_self_approved_game_is_blocked(tmp_path):
    """The run that motivated the gate: no feature-qa plan or coverage, its own check script
    with its own goals passed in 1.4 s, beeps per event and no music, no CREDITS."""
    root = tmp_path / "stack"
    write(root / "docs/mechanics.json", {"mechanics": [{"id": "drop", "rule": "drops"}]})
    write(root / "docs/menu-flow.json", {"screens": [{"id": "title", "kind": "title"}]})
    write(root / "tools/check.js", "// goals: scored, audioOK, mobile\n")
    write(root / ".forjia/qa.json", {"status": "passed", "seconds": 1.4,
                                     "goals": {"scored": True, "audioOK": True, "mobile": True}})
    own = {"level": "smoke", "start": "index.html",
           "goal": {"scored": True, "audioOK": True, "mobile": True}, "steps": [{"press": " "}]}
    beeps = {"measured": True, "peak": 0.0, "max_peak": 0.2, "audible_s": 0.6,
             "longest_s": 0.15, "sources": 1}
    bot_run(root / ".forjia/bot-runs/smoke", own, [{"run": "r", "t": 0.1, "event": "audio",
                                                    "kind": "sfx", "file": "beep"}],
            audio=beeps)
    code, out = gate(root)
    assert code == 1
    assert not out["ok"] and ("feature_qa, music, depth, known_errors, fun_gate, completion, "
                              "credits failed") in out["summary"]
    assert any("docs/qa/test-plan.json is missing" in p for p in problems(out, "feature_qa"))
    assert any("not evidence" in w for w in out["warnings"])
    assert any("audio-map.json is missing" in p for p in problems(out, "music"))
    assert any("no CREDITS file" in p for p in problems(out, "credits"))


def test_coverage_must_be_written_by_feature_qa_with_every_case(tmp_path):
    root = make_project(tmp_path)
    report = root / "docs/qa/coverage.md"
    report.unlink()
    code, out = gate(root)
    assert code == 1 and any("coverage.md is missing" in p for p in problems(out, "feature_qa"))
    write(report, "# QA\n\nAll green.\n")
    code, out = gate(root)
    assert code == 1 and any("not written by qa_cases.py" in p
                             for p in problems(out, "feature_qa"))
    assert qa(root, "check", "docs/qa/test-plan.json", "--only", "mechanic",
              "--report", "docs/qa/coverage.md")[0] == 0
    code, out = gate(root)
    assert code == 1 and any("leaves out case screen.title" in p
                             for p in problems(out, "feature_qa"))


def test_a_failing_case_blocks_even_when_the_report_is_edited_green(tmp_path):
    root = make_project(tmp_path)
    case = "item.title.play"
    lost = json.loads((root / ".forjia/bot-runs/feature-qa" / case / "result.json")
                      .read_text(encoding="utf-8"))
    shutil.rmtree(root / ".forjia/bot-runs/feature-qa" / case)
    route = json.loads((root / f"docs/qa/cases/{case}.json").read_text(encoding="utf-8"))
    bot_run(root / ".forjia/bot-runs/feature-qa" / f"{case}-2", route, [])
    result = root / ".forjia/bot-runs/feature-qa" / f"{case}-2" / "result.json"
    write(result, {**lost, "outcome": "lose", "passed": False, "reason": "dead button"})
    code, out = gate(root)
    assert code == 1
    found = problems(out, "feature_qa")
    assert any(case in p and "dead button" in p for p in found)
    assert any("but its bot runs say fail" in p for p in found)


def test_cases_the_agent_made_up_do_not_count(tmp_path):
    root = make_project(tmp_path)
    plan_path = root / "docs/qa/test-plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan["cases"].append({"id": "mech.audiook", "kind": "mechanic", "check": "audioOK",
                          "route": "docs/qa/cases/mech.audiook.json"})
    write(plan_path, plan)
    code, out = gate(root)
    assert code == 1
    assert any("mech.audiook has no source in the design files" in p
               for p in problems(out, "feature_qa"))


def test_a_new_mechanic_without_its_case_blocks(tmp_path):
    root = make_project(tmp_path)
    sheet = json.loads((root / "docs/mechanics.json").read_text(encoding="utf-8"))
    sheet["mechanics"].append({"id": "spin", "rule": "Spin turns the block.", "core": False})
    write(root / "docs/mechanics.json", sheet)
    code, out = gate(root)
    assert code == 1 and any("case mech.spin is missing" in p
                             for p in problems(out, "feature_qa"))


def test_beeps_are_not_music(tmp_path):
    code, out = gate(make_project(tmp_path, longest_s=0.2))
    assert code == 1
    assert any("at most 0.2 s in a row" in p for p in problems(out, "music"))


def test_music_must_be_measured_by_the_bridge(tmp_path):
    code, out = gate(make_project(tmp_path, audio_measured=False))
    assert code == 1
    assert any("no bot run measured the sound" in p for p in problems(out, "music"))


def test_unreal_falls_back_to_the_games_audio_events_with_a_warning(tmp_path):
    root = make_project(tmp_path, audio_measured=False, engine="unreal")
    shutil.rmtree(root / ".forjia/bot-runs/feature-qa")  # keep only the Unreal run's engine
    plan = json.loads((root / "docs/qa/test-plan.json").read_text(encoding="utf-8"))
    for case in plan["cases"]:
        bot_run(root / ".forjia/bot-runs/feature-qa" / case["id"], case_route(case), [],
                engine="unreal")
    code, out = gate(root)
    assert code == 0, out
    assert any("does not measure the sound output" in w for w in out["warnings"])


def test_every_music_cue_must_be_logged_and_the_map_must_have_music(tmp_path):
    root = make_project(tmp_path)
    log = root / ".forjia/bot-runs/final-review/game/events.jsonl"
    events = [e for e in music_events() if e.get("file") != "mus_play.ogg"]
    write(log, "".join(json.dumps(e) + "\n" for e in events))
    code, out = gate(root)
    assert code == 1 and any("state play had no music" in p for p in problems(out, "music"))
    audio_map = json.loads((root / "docs/audio-map.json").read_text(encoding="utf-8"))
    for state in audio_map["states"]:
        state.pop("music", None)
        state["silence"] = "none"
    write(root / "docs/audio-map.json", audio_map)
    code, out = gate(root)
    assert code == 1 and any("no state a music track" in p for p in problems(out, "music"))


def test_credits_need_text_and_must_ship_in_the_build(tmp_path):
    root = make_project(tmp_path, credits="# Credits\n")
    code, out = gate(root)
    assert code == 1 and any("only a heading" in p for p in problems(out, "credits"))
    write(root / "CREDITS.md", "# Credits\n\nCode and art: the Lantern Keeper team.\n")
    build = root / "build/web"
    write(build / "index.html", "<!doctype html>")
    code, out = gate(root, "--build", build)
    assert code == 1 and any("has no CREDITS file" in p for p in problems(out, "credits"))
    write(build / "CREDITS.md", "Code and art: the Lantern Keeper team.\n")
    code, out = gate(root, "--build", build)
    assert code == 0, out


def test_a_missing_project_is_bad_input(tmp_path):
    code, out = gate(tmp_path / "nowhere")
    assert code == 2 and "not found" in out["summary"]


def test_music_only_during_play_is_blocked(tmp_path):
    """The second run that motivated the gate: music changed with the tower's height, but the
    title and the game over screen were silent."""
    silent = {**HEARD, "title": {"seen_s": 6.0, "audible_s": 0.0},
              "game_over": {"seen_s": 4.0, "audible_s": 0.2}}
    code, out = gate(make_project(tmp_path, heard=silent))
    assert code == 1
    found = problems(out, "music")
    assert any("state title: the bridge heard sound for 0.0 of 6.0 s" in p for p in found)
    assert any("state game_over:" in p and "mus_lost.ogg does not play" in p for p in found)
    assert not any("state play" in p for p in found)


def test_every_menu_screen_that_needs_music_is_in_the_map(tmp_path):
    root = make_project(tmp_path)
    audio_map = json.loads((root / "docs/audio-map.json").read_text(encoding="utf-8"))
    audio_map["states"] = [s for s in audio_map["states"] if s["state"] != "game_over"]
    write(root / "docs/audio-map.json", audio_map)
    code, out = gate(root)
    assert code == 1 and any("game_over screen game_over has no state" in p
                             for p in problems(out, "music"))
    audio_map["states"].append({"state": "game_over", "kind": "menu", "silence": "quiet"})
    write(root / "docs/audio-map.json", audio_map)
    code, out = gate(root)
    assert code == 1 and any("game_over screen game_over has no music" in p
                             for p in problems(out, "music"))


def test_a_pause_may_be_silent_and_a_main_menu_may_share_the_title_music(tmp_path):
    flow = {"screens": [*MENUS["screens"],
                        {"id": "main_menu", "kind": "main_menu", "default_focus": "start",
                         "items": [{"id": "start", "label": "Start", "to": "gameplay"}]},
                        {"id": "pause", "kind": "pause", "default_focus": "resume",
                         "items": [{"id": "resume", "label": "Resume", "to": "gameplay"}]}]}
    root = make_project(tmp_path)
    write(root / "docs/menu-flow.json", flow)
    audio_map = json.loads((root / "docs/audio-map.json").read_text(encoding="utf-8"))
    code, out = gate(root)
    assert code == 1
    assert any("main_menu screen main_menu has no state" in p for p in problems(out, "music"))
    assert any("pause screen pause has no state" in p for p in problems(out, "music"))
    audio_map["states"][0]["screens"] = ["main_menu"]
    audio_map["states"].append({"state": "pause", "kind": "menu", "silence": "time stops"})
    write(root / "docs/audio-map.json", audio_map)
    _, out = gate(root)  # the new screens still need feature-qa cases; only music is read here
    assert not any(" screen " in p for p in problems(out, "music")), out


def test_a_state_the_bot_rushed_through_is_not_proven(tmp_path):
    rushed = {**HEARD, "title": {"seen_s": 0.4, "audible_s": 0.4}}
    code, out = gate(make_project(tmp_path, heard=rushed))
    assert code == 1
    assert any("state title was on screen for 0.4 s" in p and "wait step" in p
               for p in problems(out, "music"))


def test_an_impressive_but_empty_game_is_blocked_for_depth(tmp_path):
    """A wow first screen with no progression or variation in play fails the depth check."""
    root = make_project(tmp_path)
    log = root / ".forjia/bot-runs/final-review/game/events.jsonl"
    kept = [line for line in log.read_text(encoding="utf-8").splitlines()
            if json.loads(line)["event"] not in ("progress", "context")]
    log.write_text("\n".join(kept) + "\n", encoding="utf-8")
    code, out = gate(root)
    assert code == 1
    depth = out["data"]["checks"]["depth"]
    assert not depth["ok"] and depth["progression"]["reached"] == 0
    assert any("never reached" in p for p in depth["problems"])


def test_a_card_without_progression_is_blocked(tmp_path):
    root = make_project(tmp_path)
    card = json.loads((root / "docs/core-loop.json").read_text(encoding="utf-8"))
    del card["progression"]
    (root / "docs/core-loop.json").write_text(json.dumps(card), encoding="utf-8")
    code, out = gate(root)
    assert code == 1
    assert any("progression: at least" in p for p in out["data"]["checks"]["depth"]["problems"])


def forget(root, prefix: str) -> None:
    """Drop the bot runs of the cases whose id starts with prefix, and rewrite the report."""
    for folder in (root / ".forjia/bot-runs/feature-qa").glob(f"{prefix}*"):
        shutil.rmtree(folder)
    qa(root, "check", "docs/qa/test-plan.json", "--runs", ".forjia/bot-runs",
       "--delivery", "playable", "--report", "docs/qa/coverage.md")


def test_the_first_delivery_may_leave_rapid_input_for_the_polish_round(tmp_path):
    root = make_project(tmp_path)
    forget(root, "flow.rapid-input")
    for plan in (None, {"delivery": "playable", "tasks": []}):
        if plan:
            write(root / ".forjia/plan.json", plan)
        code, out = gate(root)
        assert code == 0, out
        later = out["data"]["checks"]["feature_qa"]["later"]
        assert "flow.rapid-input" in later
    # after a polish round, and in a plan from before the field, every case counts
    for plan in ({"delivery": "polished"}, {"tasks": []}):
        write(root / ".forjia/plan.json", plan)
        code, out = gate(root)
        assert code == 1
        assert any("flow.rapid-input" in p for p in problems(out, "feature_qa"))


def test_the_first_delivery_still_needs_every_mechanic_screen_and_button(tmp_path):
    for prefix in ("mech.", "screen.", "item.", "flow.boot-to-play"):
        root = make_project(tmp_path / prefix.strip("."))
        forget(root, prefix)
        code, out = gate(root)
        assert code == 1, prefix
        assert any(prefix in p for p in problems(out, "feature_qa")), prefix


def test_a_known_error_with_no_answer_or_shown_in_play_blocks(tmp_path):
    root = make_project(tmp_path)
    path = root / "docs/design-review.json"
    design = json.loads(path.read_text(encoding="utf-8"))
    answer = design["answers"].pop("camera-hides-or-shakes-the-game")
    write(path, design)
    assert any("camera-hides-or-shakes-the-game: no answer" in p
               for p in problems(gate(root)[1], "known_errors"))
    design["answers"]["camera-hides-or-shakes-the-game"] = answer
    write(path, design)
    events = root / ".forjia/bot-runs/final-review/game/events.jsonl"
    quiet = [{"run": "game", "t": 9 + n, "event": "success", "what": "drop"} for n in range(12)]
    write(events, "".join(json.dumps(e) + "\n" for e in [*music_events(), *quiet]))
    code, out = gate(root)
    assert code == 1 and any("in play: same_success_streak" in p
                             for p in problems(out, "known_errors")), out
    # the person keeps the error on purpose: it is said, and it does not block
    design["answers"]["same-loop-same-context"] = {"accepted": "a stacking toy on purpose"}
    write(path, design)
    assert problems(gate(root)[1], "known_errors") == []
    path.unlink()
    assert "is missing" in problems(gate(root)[1], "known_errors")[0]


def test_nothing_is_delivered_with_the_plan_undone(tmp_path):
    root = make_project(tmp_path)
    accept = {"reviewer": {"verdict": "accept", "evidence": ["opened it"], "fixes": []}}
    levels = {"id": "level", "status": "done", "depends": [], "verdicts": accept}
    build = {"id": "build", "status": "done", "depends": ["level"], "owns": ["build/"],
             "verdicts": accept}
    soul = {"id": "soul", "status": "todo", "depends": ["level"]}
    final = {"id": "final", "status": "review", "gate": "delivery", "depends": ["build", "soul"]}
    after = {"id": "after", "status": "todo", "depends": ["final"]}
    upload = {"id": "upload", "status": "todo", "human": True, "depends": ["build"]}

    def found(*tasks, **plan):
        write(root / ".forjia/plan.json", {"delivery": "playable", "checks": "enforced",
                                           "tasks": [levels, *tasks, final, after, upload], **plan})
        return problems(gate(root)[1], "plan")

    assert found(build, soul) == ["1 of 3 tasks are not done: soul"]
    assert found(build, {**soul, "status": "done", "verdicts": accept}) == []
    # a build that runs waits only for what comes before it
    assert found({**build, "status": "doing"}, soul) == []
    # statuses written by hand, as a model did with 48 tasks in seven seconds
    assert "no verdict that accepts them: soul" in found(build, {**soul, "status": "done"})[0]
    # a skipped task is not a finished one
    cut = {**soul, "status": "skipped", "notes": ["no time"]}
    code, out = gate(root) if found(build, cut) == [] else (None, {})
    assert code == 0 and "plan: skipped, so nobody made or checked it: soul (no time)" in \
        out["warnings"]
    assert out["data"]["checks"]["plan"]["skipped"] == ["soul"]
    for needed in ({"essential": True}, {"id": "fun-gate"}, {"id": "level-01"},
                   {"parts": [{"id": "level-02"}, {"id": "story"}]}):
        row = {**cut, **needed}
        assert "not finished without it" in found(build, row)[0], needed
        smaller = {"id": "smaller", "status": "done", "replaces": row["id"], "verdicts": accept}
        assert found(build, row, smaller) == []
        assert "not finished without it" in found(build, row, {**smaller, "status": "skipped"})[0]
    (root / ".forjia/plan.json").unlink()
    assert problems(gate(root)[1], "plan") == []  # a guided game has no plan
    write(root / ".forjia/brief.json", {"deliverable": "full-game", "mode": "oneshot"})
    assert "built without its plan" in problems(gate(root)[1], "plan")[0]


def test_a_game_whose_fun_nobody_judged_is_blocked(tmp_path):
    root = make_project(tmp_path)
    path = root / ".forjia/fun-gate.json"
    passed = json.loads(path.read_text(encoding="utf-8"))
    write(path, {**passed, "reviewer_confirmed": False})
    code, out = gate(root)
    assert code == 1 and any("gate not passed" in p for p in problems(out, "fun_gate"))
    write(path, "{")
    assert problems(gate(root)[1], "fun_gate")
    path.unlink()
    assert "fun-gate.json is missing" in problems(gate(root)[1], "fun_gate")[0]
    write(root / ".forjia/brief.json", {"deliverable": "tech-demo"})
    assert "fun_gate" not in gate(root)[1]["data"]["checks"]
    write(root / ".forjia/brief.json", {"deliverable": "prototype"})
    assert problems(gate(root)[1], "fun_gate")


def test_a_rule_that_decorates_the_game_is_not_delivered(tmp_path):
    root = make_project(tmp_path)
    assert any("signature-rule.json is missing" in w for w in gate(root)[1]["warnings"])
    write(root / "docs/signature-rule.json", {"consequences": [{"id": "steps"}]})
    code, out = gate(root)
    assert code == 1
    found = "\n".join(problems(out, "signature_rule"))
    assert "'steps' never happened in play" in found and "rule-off is missing" in found
    write(root / "docs/signature-rule.json", {"none": "just a plain stacking game"})
    assert gate(root)[0] == 0


def test_code_nobody_can_change_is_not_delivered(tmp_path):
    """Two finished games built outside a plan had files of 586 and 2,818 lines: only the plan
    checked the code."""
    root = make_project(tmp_path)
    assert not (root / ".forjia/plan.json").exists()
    write(root / "src/game.js", "step();\n" * 501)
    write(root / "node_modules/three/three.js", "step();\n" * 9000)
    code, out = gate(root)
    assert code == 1
    assert problems(out, "code") == ["src/game.js: 501 lines exceed the limit 500"]
    for small in ("tech-demo", "prototype"):
        write(root / ".forjia/brief.json", {"deliverable": small})
        assert problems(gate(root)[1], "code"), small
    write(root / ".forjia/code-size-baseline.json", {"src/game.js": 501})
    assert problems(gate(root)[1], "code") == []


def test_the_code_an_engine_exports_is_not_the_games_code(tmp_path):
    root = make_project(tmp_path)
    for build in ("builds/web", "out/web"):
        write(root / build / "index.js", "step();\n" * 3000)
        write(root / build / "CREDITS.md", "Made by the team.\n")
    code, out = gate(root, "--build", root / "out/web")
    assert code == 0, out["data"]["problems"]
