import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "data-driven-design" / "scripts"
          / "data_lint.py")
SCHEMA = Path(__file__).resolve().parents[1] / "fixtures" / "craft" / "schema.json"
DATA = Path(__file__).resolve().parents[1] / "fixtures" / "craft" / "data"


def run(schema, data):
    result = subprocess.run([sys.executable, str(SCRIPT), str(schema), "--data", str(data),
                             "--json"], capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def copy_data(tmp_path):
    target = tmp_path / "data"
    shutil.copytree(DATA, target)
    return target


def test_sample_passes():
    code, report = run(SCHEMA, DATA)
    assert code == 0, report
    assert report["data"]["rows"] == {"ammo": 2, "weapons": 3}


def test_broken_rows_fail(tmp_path):
    data = copy_data(tmp_path)
    rows = json.loads((data / "weapons.json").read_text(encoding="utf-8"))
    rows[0]["damage"] = 900
    rows[1]["ammo"] = "ammo.rock"
    rows[2]["kind"] = "staff"
    rows[2]["damgae"] = 3
    rows.append({"id": "weapon.dagger", "name_key": "X", "damage": "high", "rate_per_s": 1,
                 "kind": "melee"})
    (data / "weapons.json").write_text(json.dumps(rows), encoding="utf-8")
    code, report = run(SCHEMA, data)
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    for text in ("over 500", "missing ammo 'ammo.rock'", "not one of", "duplicate id",
                 "should be number"):
        assert text in problems
    assert "damgae" in report["warnings"][0]


def test_missing_file_and_required(tmp_path):
    data = copy_data(tmp_path)
    (data / "ammo.json").unlink()
    code, report = run(SCHEMA, data)
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "not found" in problems and "missing ammo" in problems


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json", DATA)[0] == 2
    assert run(SCHEMA, tmp_path / "nowhere")[0] == 2
    bad = tmp_path / "schema.json"
    bad.write_text(json.dumps({"tables": {"a": {"file": "a.json", "key": "id",
                                                "fields": {"x": {"type": "ref"}}}}}),
                   encoding="utf-8")
    assert run(bad, DATA)[0] == 2
