"""The person decides what the game includes: the brief quotes them for every choice, the plan
follows it at any size, and music or sound is left out only when they ask."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from delivery_project import AUDIO_MAP, gate, make_project, write
from test_game_orchestrator import by_part

ROOT = Path(__file__).resolve().parents[2]
ORCHESTRATE = ROOT / "skills/game-orchestrator/scripts/orchestrate.py"
AUDIO = ROOT / "skills/audio-to-engine/scripts/check_audio_map.py"
SOUL = ROOT / "skills/game-soul/scripts/check_soul.py"
ENGINE = ROOT / "skills/gamedev-start/scripts/recommend_engine.py"
SILENT = {"states": [{"state": s["state"], "kind": s["kind"], "silence": "no music, as asked"}
                     for s in AUDIO_MAP["states"]], "events": AUDIO_MAP["events"]}


def run(script, *args, cwd=ROOT):
    done = subprocess.run([sys.executable, str(script), *map(str, args), "--json"], cwd=cwd,
                          capture_output=True, text=True, encoding="utf-8")
    return done.returncode, json.loads(done.stdout)


def brief_of(name="jam-2d-web", **content):
    brief = json.loads((ROOT / f"evals/one-shot/{name}.json").read_text(encoding="utf-8"))
    brief["content"].update(content)
    return brief


def no_music(source="said", words="no music please"):
    brief = brief_of(music=False)
    brief["settled"]["music"] = {"from": source, "words": words}
    return brief


def plan_of(tmp_path, brief):
    write(tmp_path / ".forjia/brief.json", brief)
    code, out = run(ORCHESTRATE, "init", "--brief", tmp_path / ".forjia/brief.json",
                    "--out", tmp_path / ".forjia/plan.json", "--force")
    assert code == 0, out
    return by_part(tmp_path / ".forjia/plan.json")


def problems_of(tmp_path, brief):
    write(tmp_path / "brief.json", brief)
    code, out = run(ORCHESTRATE, "check-brief", tmp_path / "brief.json")
    return code, "\n".join(out["data"]["problems"])


@pytest.mark.parametrize("key", ["narrative", "cinematics", "voice", "music", "genre",
                                 "lowest_hardware"])
def test_a_choice_nobody_settled_is_refused(tmp_path, key):
    brief = brief_of()
    del brief["settled"][key]
    code, found = problems_of(tmp_path, brief)
    assert code == 1 and f"'settled.{key}' is missing" in found and "ask them" in found
    brief["settled"][key] = {"from": "decided", "words": " "}
    code, found = problems_of(tmp_path, brief)
    assert code == 1 and f"'settled.{key}.from'" in found and f"'settled.{key}.words'" in found


def test_a_brief_needs_the_answers_and_the_weakest_machine(tmp_path):
    brief = brief_of()
    del brief["content"]["voice"], brief["platform"]["profiles"][0]["lowest_hardware"]
    code, found = problems_of(tmp_path, brief)
    assert code == 1 and "'content.voice'" in found and "lowest_hardware" in found
    del brief["settled"]
    assert "'settled' must say" in problems_of(tmp_path, brief)[1]
    assert "'content.cinematics'" in problems_of(tmp_path, brief_of(cinematics="long"))[1]


def test_a_jam_story_gets_a_short_intro_and_ending(tmp_path):
    tasks = plan_of(tmp_path, brief_of(narrative=True, cinematics="short"))
    scenes = tasks["cinematics"]
    assert "Short intro and ending" in json.dumps(scenes["parts"])
    assert {"cutscene-script", "endings"} <= set(scenes["skills"])
    assert "dialogue" in scenes["depends"] and "cinematics" in tasks["integration"]["depends"]
    assert "cinematics" not in plan_of(tmp_path, brief_of(narrative=True))


@pytest.mark.parametrize("name", ["jam-2d-web", "indie-3d-godot", "aaa-3d-unreal"])
def test_scope_never_adds_or_removes_a_part(tmp_path, name):
    parts = {"cinematics", "voice", "dialogue", "story"}
    every = plan_of(tmp_path, brief_of(name, narrative=True, cinematics="full", voice=True))
    assert parts <= set(every)
    assert "key story moments" in json.dumps(every["cinematics"])
    none = plan_of(tmp_path, brief_of(name, narrative=False, cinematics="none", voice=False))
    assert not parts & set(none)
    # scenes or voices without a story still wait for the fun gate
    alone = plan_of(tmp_path, brief_of(name, narrative=False, cinematics="short", voice=True))
    assert all("fun-gate" in alone[t]["depends"] for t in ("cinematics", "voice"))


def test_music_is_left_out_only_with_the_persons_words(tmp_path):
    for source in ("implied", "delegated"):
        code, found = problems_of(tmp_path, no_music(source))
        assert code == 1 and "never implied or delegated" in found
    tasks = plan_of(tmp_path, no_music())
    assert "music" not in tasks
    assert {"sfx", "audio-system", "audio-mix", "audio-direction"} <= set(tasks)
    quiet = no_music()
    quiet["content"]["sfx"] = False
    quiet["settled"]["sfx"] = {"from": "asked", "words": "complete silence"}
    assert not {"music", "sfx", "audio-system", "audio-mix"} & set(plan_of(tmp_path, quiet))


def test_music_dropped_during_the_run_can_be_skipped(tmp_path):
    plan_of(tmp_path, {**brief_of(), "scope": "indie"})
    plan = tmp_path / ".forjia/plan.json"
    skip = ("set", plan, "music", "skipped", "--note", "the person asked for no music")
    assert run(ORCHESTRATE, *skip)[0] == 2
    write(tmp_path / ".forjia/brief.json", no_music())
    assert run(ORCHESTRATE, *skip)[0] == 0
    assert run(ORCHESTRATE, "set", plan, "sfx", "skipped", "--note", "x")[0] == 2
    # A joined task that also makes the effects goes only when both are left out.
    plan_of(tmp_path, brief_of())
    write(tmp_path / ".forjia/brief.json", no_music())
    skip = ("set", plan, "audio", "skipped", "--note", "the person asked for silence")
    assert run(ORCHESTRATE, *skip)[0] == 2
    silent = no_music()
    silent["content"]["sfx"] = False
    silent["settled"]["sfx"] = {"from": "asked", "words": "complete silence"}
    write(tmp_path / ".forjia/brief.json", silent)
    assert run(ORCHESTRATE, *skip)[0] == 0


def test_a_silent_game_passes_the_gate_only_when_asked(tmp_path):
    root = make_project(tmp_path, audio_measured=False)
    write(root / "docs/audio-map.json", SILENT)
    assert not gate(root)[1]["data"]["checks"]["music"]["ok"]
    yaml = (root / "game.yaml").read_text(encoding="utf-8")
    write(root / "game.yaml", yaml + "  music: false\n")  # nobody's words: still refused
    assert not gate(root)[1]["data"]["checks"]["music"]["ok"]
    write(root / "game.yaml", yaml + "  music: false\n  left_out_asked: no music please\n")
    code, out = gate(root)
    assert code == 0, out
    assert out["data"]["checks"]["music"]["left_out"] == ["music"]
    write(root / ".forjia/brief.json", {"content": {"music": False}, "settled": {
        "music": {"from": "delegated", "words": "you decide"}}})
    assert not gate(root)[1]["data"]["checks"]["music"]["ok"]


def test_the_audio_map_follows_what_was_left_out(tmp_path):
    write(tmp_path / ".forjia/brief.json", no_music())
    write(tmp_path / "map.json", AUDIO_MAP)
    code, out = run(AUDIO, "plan", "map.json", cwd=tmp_path)
    assert code == 1 and any("asked for no music" in p for p in out["data"]["problems"])
    write(tmp_path / "map.json", SILENT)
    assert run(AUDIO, "plan", "map.json", cwd=tmp_path)[0] == 0
    write(tmp_path / "map.json", {**SILENT, "events": []})
    assert run(AUDIO, "plan", "map.json", cwd=tmp_path)[0] == 1


def bible_problems(root):
    done = subprocess.run([sys.executable, str(SOUL), "--json", "bible", "bible.md"], cwd=root,
                          capture_output=True, text=True, encoding="utf-8")
    return str(json.loads(done.stdout)["data"]["problems"])


def test_the_style_bible_needs_no_music_section_then(tmp_path):
    write(tmp_path / "bible.md", "## Tone\n- a\n- b\n- c\n")
    assert "Music" in bible_problems(tmp_path)
    write(tmp_path / ".forjia/brief.json", no_music())
    found = bible_problems(tmp_path)
    assert "Music" not in found and "Sound" in found


def test_the_report_lists_what_the_game_includes(tmp_path):
    plan_of(tmp_path, no_music())
    run(ORCHESTRATE, "report", tmp_path / ".forjia/plan.json", "--brief",
        tmp_path / ".forjia/brief.json", "--out", tmp_path / "report.md")
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert '- music: no (you said: "no music please")' in report


def recommend(*args):
    return run(ENGINE, "--os", "linux", "--ram-gb", "32", "--gpu", "yes", *args)[1]


def first_after_threejs(out):
    return next(r for r in out["ranking"] if r["engine"] != "threejs" and not r["blockers"])


def test_an_installed_engine_wins_a_close_call(tmp_path):
    game = ("--dims", "3d", "--scope", "indie", "--targets", "windows")
    assert first_after_threejs(recommend(*game))["engine"] == "godot"
    out = recommend(*game, "--installed", "unity")
    assert out["recommended"] == "threejs"  # installed software never replaces the default
    best = first_after_threejs(out)
    assert best["engine"] == "unity" and best["installed"]
    # never over a much better fit, a blocker or the engine they named
    flat = ("--dims", "2d", "--scope", "indie", "--targets")
    assert first_after_threejs(recommend(*flat, "windows", "--installed", "unreal"))["engine"] \
        == "godot"
    assert recommend(*flat, "web", "--installed", "unreal,unity")["recommended"] == "threejs"
    assert recommend(*game, "--installed", "unity", "--prefer", "godot")["recommended"] == "godot"
    env = {"data": {"host": {"os": "linux", "ram_gb": 32, "gpus": [{"vendor": "nvidia"}]},
                    "tools": [{"name": "unity", "found": True, "version": "6000.3"},
                              {"name": "unreal", "found": False}]}}
    write(tmp_path / "env.json", env)
    code, out = run(ENGINE, "--env", tmp_path / "env.json", *game)
    assert code == 0 and out["host"]["installed"] == {"unity": "6000.3"}
    best = first_after_threejs(out)
    assert best["engine"] == "unity" and "(6000.3)" in str(best["reasons"])
