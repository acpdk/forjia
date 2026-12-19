import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "unreal-materials" / "scripts"
          / "material_budget.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "materials.csv"
HEADER = ("material,parent,blend,device,ps_instructions,vs_instructions,samplers,"
          "shared_samplers,static_switches,placed\n")


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def table(path, *rows):
    path.write_text(HEADER + "\n".join(rows) + "\n", encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report


def test_budget_samplers_switches_and_parents(tmp_path):
    csv_path = table(tmp_path / "m.csv",
                     "M_Heavy,,opaque,mobile,400,100,20,no,6,yes",
                     "MI_Orphan,M_Missing,opaque,pc,100,100,4,no,0,yes",
                     "M_Shared,,opaque,pc,100,100,24,yes,0,no")
    code, report = run(csv_path)
    problems = report["data"]["problems"]
    assert code == 1
    assert any("M_Heavy" in p and "pixel instructions" in p for p in problems)
    assert any("M_Heavy" in p and "samplers" in p for p in problems)
    assert any("static switches" in p for p in problems)
    assert any("M_Missing" in p for p in problems)
    assert not any("M_Shared" in p for p in problems)        # shared samplers lift the limit
    assert any("placed directly" in w for w in report["warnings"])


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.csv")[0] == 2
    assert run(table(tmp_path / "a.csv", "M_X,,opaque,console,1,1,1,no,0,no"))[0] == 2
    assert run(table(tmp_path / "b.csv", "M_X,,opaque,pc,lots,1,1,no,0,no"))[0] == 2
    (tmp_path / "c.csv").write_text("material\nM\n", encoding="utf-8")
    assert run(tmp_path / "c.csv")[0] == 2
