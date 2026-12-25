import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "vfx"
SCRIPT = SKILL / "scripts" / "check_vfx_sheet.py"
HEADER = ("effect,role,owner,anticipation_ms,impact_ms,dissipation_ms,max_particles,"
          "max_instances,colour_key\n")


def run(path, *extra):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), *extra, "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_bundled_sheet_passes_within_budget():
    code, out = run(SKILL / "assets" / "vfx-sheet.csv", "--budget", "2000")
    assert code == 0, out
    assert out["data"]["peak_particles"] == 1220


def test_problems_are_found(tmp_path):
    path = tmp_path / "vfx.csv"
    path.write_text(HEADER
                    + "slam,telegraph,enemy,0,0,0,100,2,enemy-red\n"
                    + "hit,hit,player,0,0,100,50,1,player-cyan\n"
                    + "sparks,ambient,world,0,0,0,500,2,enemy-red\n", encoding="utf-8")
    code, out = run(path, "--budget", "1000")
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for expected in ("no anticipation", "needs impact_ms", "gameplay colour 'enemy-red'",
                     "exceed the budget"):
        assert expected in text, expected


def test_bad_number_exits_2(tmp_path):
    path = tmp_path / "vfx.csv"
    path.write_text(HEADER + "a,hit,player,x,0,0,1,1,c\n", encoding="utf-8")
    assert run(path)[0] == 2


def test_a_player_without_effects_and_a_still_place_are_refused(tmp_path):
    path = tmp_path / "vfx.csv"
    path.write_text(HEADER + "slam,hit,enemy,0,100,400,10,1,enemy-red\n", encoding="utf-8")
    code, out = run(path)
    text = "\n".join(out["data"]["problems"])
    assert code == 1 and "no effect has owner player" in text and "stands still" in text


def test_every_effect_must_start_in_a_bot_run(tmp_path):
    path, runs = tmp_path / "vfx.csv", tmp_path / "runs" / "level-01"
    path.write_text(HEADER + "step_dust,environment,player,0,0,300,5,4,dust\n"
                    + "chimney_smoke,ambient,world,0,0,0,8,3,smoke\n", encoding="utf-8")
    runs.mkdir(parents=True)
    log = runs / "events.jsonl"
    log.write_text('{"event": "vfx", "run": "run-1", "t": 1.2, "id": "step_dust"}\n'
                   '{"event": "run_end", "result": "win"}\n',
                   encoding="utf-8")
    code, out = run(path, "--played", str(tmp_path / "runs"))
    assert code == 1
    assert out["data"]["problems"] == ["chimney_smoke: never played in the bot runs (no vfx event "
                                       "with this id)"]
    log.write_text(log.read_text(encoding="utf-8") +
                   '{"event": "vfx", "run": "run-1", "t": 1.2, "id": "chimney_smoke"}\n',
                   encoding="utf-8")
    assert run(path, "--played", str(log))[0] == 0
    assert run(path, "--played", str(tmp_path / "none"))[0] == 2


def test_a_place_the_style_bible_keeps_still_is_declared_not_faked(tmp_path):
    path, header = tmp_path / "vfx.csv", HEADER.rstrip() + ",notes\n"
    hit = "hit,hit,player,0,50,100,50,1,player-cyan,\n"
    path.write_text(header + hit + "none,ambient,world,0,0,0,0,0,,\n", encoding="utf-8")
    code, out = run(path)
    assert code == 1 and "needs its reason in `notes`" in out["data"]["problems"][0]
    still = "none,ambient,world,0,0,0,0,0,,<the rule of the bible>\n"
    path.write_text(header + hit + still, encoding="utf-8")
    log = tmp_path / "events.jsonl"
    log.write_text('{"event": "vfx", "id": "hit"}\n', encoding="utf-8")
    code, out = run(path, "--played", str(log), "--budget", "100")
    assert code == 0 and out["data"]["effects"] == 1, out
    assert "<the rule of the bible>" in " ".join(out["warnings"])
    path.write_text(header + hit + still + "dust,ambient,world,0,0,0,5,1,grey,\n",
                    encoding="utf-8")
    code, out = run(path)
    assert code == 1 and "keep one of the two" in out["data"]["problems"][0]
