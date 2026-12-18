import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "facial-animation"
SCRIPT = SKILL / "scripts" / "lipsync_check.py"
SAMPLE = SKILL / "assets" / "lipsync-sample.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def track(path, cues, duration=None):
    data = {"mouthCues": [{"start": s, "end": e, "value": v} for s, e, v in cues]}
    if duration is not None:
        data["metadata"] = {"duration": duration}
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes_with_every_shape_drawn():
    code, out = run(SAMPLE, "--shapes", "A,B,C,D,E,F,X")
    assert code == 0, out
    assert out["data"]["cues"] == 11


def test_missing_optional_shape_reports_fallback():
    code, out = run(SAMPLE, "--shapes", "A,B,C,D,E,F")
    assert code == 1
    assert "map X to A" in out["data"]["problems"][0]


def test_gaps_flicker_and_open_ending_fail(tmp_path):
    cues = [(0.0, 0.2, "X"), (0.3, 0.32, "B"), (0.32, 0.34, "C"), (0.34, 0.36, "D"),
            (0.36, 0.6, "D")]
    code, out = run(track(tmp_path / "t.json", cues, duration=1.0))
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for part in ("gap of 0.100s", "ends at 0.60s", "flicker", "ends on D"):
        assert part in text


def test_csv_input_and_bad_input(tmp_path):
    csv = tmp_path / "t.csv"
    csv.write_text("start,end,value\n0,0.5,A\n0.5,1.0,X\n", encoding="utf-8")
    assert run(csv, "--duration", "1.0")[0] == 0
    bad = tmp_path / "b.json"
    bad.write_text('{"mouthCues": [{"start": 1, "end": 0.5, "value": "A"}]}', encoding="utf-8")
    assert run(bad)[0] == 2
    assert run(track(tmp_path / "q.json", [(0, 0.5, "Q")]))[0] == 1
