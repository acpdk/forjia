import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "skills"
SCRIPT = ROOT / "storyboard-and-previs" / "scripts" / "animatic_check.py"
SAMPLE = Path(__file__).resolve().parents[1] / "fixtures/craft/animatic.csv"
SHOTS = Path(__file__).resolve().parents[1] / "fixtures/craft/shot-list.csv"
HEADER = "scene,panel,shot,duration_s,image,dialogue,transition,cut_reason\n"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_sample_matches_the_shot_list():
    code, out = run(SAMPLE, "--shots", SHOTS, "--target-s", "14")
    assert code == 0, out
    assert out["data"]["panels"] == 6


def test_timing_transition_and_reason_problems(tmp_path):
    csv = tmp_path / "a.csv"
    csv.write_text(HEADER
                   + "s,1,1,0.2,p1.png,,cut,look\n"
                   + "s,2,2,1.0,p2.png,one two three four five six seven,cut,\n"
                   + "s,3,3,2.0,p3.png,,hold,\n"
                   + "s,4,4,2.0,p4.png,,teleport,\n", encoding="utf-8")
    code, out = run(csv, "--target-s", "20")
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for part in ("shorter than 0.5s", "7 words need", "no cut_reason", "'hold' but",
                 "transition must be", "outside"):
        assert part in text


def test_shot_list_mismatch_and_ffconcat(tmp_path):
    shots = tmp_path / "shots.csv"
    shots.write_text("scene,shot\ns,1\ns,2\n", encoding="utf-8")
    (tmp_path / "p1.png").write_bytes(b"x")
    csv = tmp_path / "a.csv"
    csv.write_text(HEADER + "s,1,1,1.0,p1.png,,cut,\n", encoding="utf-8")
    code, out = run(csv, "--shots", shots)
    assert code == 1 and "s/2: in the shot list but has no panel" in out["data"]["problems"]
    concat = tmp_path / "a.txt"
    code, out = run(csv, "--ffconcat", concat)
    assert code == 0, out
    lines = concat.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "ffconcat version 1.0" and lines[2] == "duration 1.000"
    assert lines[-1] == lines[1]


def test_bad_input_exits_2(tmp_path):
    csv = tmp_path / "a.csv"
    csv.write_text("scene,panel\n", encoding="utf-8")
    assert run(csv)[0] == 2
    assert run(tmp_path / "missing.csv")[0] == 2
