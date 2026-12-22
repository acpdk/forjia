import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "cinematography" / "scripts"
          / "lens_calc.py")
PLAN = SCRIPT.parents[1] / "assets" / "lens-plan.csv"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), "--json", *map(str, args)],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_fov_and_focal_round_trip():
    code, out = run("fov", "--focal", "50")
    assert code == 0
    assert out["data"]["vfov"] == 26.99
    code, out = run("focal", "--vfov", "75")
    assert out["data"]["focal_mm"] == 15.64
    code, out = run("fov", "--focal", "35", "--sensor", "23.76x13.365")
    assert out["data"]["hfov"] == 37.5


def test_depth_of_field_and_shutter():
    code, out = run("dof", "--focal", "50", "--fstop", "2.8", "--focus-m", "3")
    assert code == 0
    assert out["data"]["near_m"] < 3 < out["data"]["far_m"]
    code, out = run("dof", "--focal", "24", "--fstop", "16", "--focus-m", "5")
    assert out["data"]["far_m"] is None
    code, out = run("shutter", "--angle", "180", "--fps", "30")
    assert out["data"]["as_fraction"] == "1/60"


def test_sample_plan_passes_and_thin_focus_fails(tmp_path):
    code, out = run("plan", PLAN, "--min-dof-m", "0.1")
    assert code == 0, out
    assert len(out["data"]["shots"]) == 10
    plan = tmp_path / "p.csv"
    plan.write_text("scene,shot,focal_mm,fstop,focus_m,shutter_angle\n"
                    "s,1,85,1.4,1.5,180\ns,2,2,2,2,180\n", encoding="utf-8")
    code, out = run("plan", plan, "--min-dof-m", "0.1")
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "depth of field" in text and "outside real lenses" in text


def test_bad_input_exits_2(tmp_path):
    assert run("fov", "--focal", "0")[0] == 2
    assert run("fov", "--focal", "35", "--sensor", "big")[0] == 2
    plan = tmp_path / "p.csv"
    plan.write_text("scene,shot\ns,1\n", encoding="utf-8")
    assert run("plan", plan)[0] == 2


def test_the_plan_covers_the_moments_of_the_game(tmp_path):
    assert run("plan", PLAN, "--moments", "title,explore,ending")[0] == 0
    code, out = run("plan", PLAN, "--moments", "title,aim")
    assert code == 1 and out["data"]["problems"] == ["no row for the moment 'aim'"]
    assert run("plan", PLAN, "--moments", "victory")[0] == 2
    plan = tmp_path / "p.csv"
    plan.write_text("moment,scene,shot,focal_mm,fstop,focus_m,shutter_angle\n"
                    "walking,s,1,35,8,4,180\n", encoding="utf-8")
    code, out = run("plan", plan)
    assert code == 1 and "unknown moment 'walking'" in out["data"]["problems"][0]


def test_blur_while_playing_is_refused(tmp_path):
    plan = tmp_path / "p.csv"
    rows = "moment,scene,shot,focal_mm,fstop,focus_m,shutter_angle\n{},s,1,50,2,4,180\n"
    plan.write_text(rows.format("explore"), encoding="utf-8")
    code, out = run("plan", plan)
    assert code == 1 and "sharp while playing" in out["data"]["problems"][0]
    plan.write_text(rows.format("dialogue"), encoding="utf-8")
    assert run("plan", plan)[0] == 0
