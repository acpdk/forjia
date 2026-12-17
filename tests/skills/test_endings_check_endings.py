import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "endings"
SCRIPT = SKILL / "scripts" / "check_endings.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def write(tmp_path, graph):
    path = tmp_path / "graph.json"
    path.write_text(json.dumps(graph), encoding="utf-8")
    return path


def test_bundled_example_passes():
    code, out = run(SKILL / "assets" / "story-graph.json")
    assert code == 0, out
    assert out["data"]["endings"] == ["ending_alone", "ending_peace"]


def test_ending_blocked_by_flags_and_untied_ending(tmp_path):
    graph = {"start": "a",
             "nodes": [{"id": "a"}, {"id": "b", "sets": ["x"]},
                       {"id": "good", "ending": True, "requires": ["y"]},
                       {"id": "plain", "ending": True}],
             "edges": [["a", "b"], ["b", "good"], ["b", "plain"]]}
    code, out = run(write(tmp_path, graph))
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "'good' cannot be reached" in text
    assert "requires 'y' but no node sets it" in text
    assert "'plain' is not tied" in text


def test_same_requirements_are_reported(tmp_path):
    graph = {"start": "a",
             "nodes": [{"id": "a", "sets": ["x"]},
                       {"id": "e1", "ending": True, "requires": ["x"]},
                       {"id": "e2", "ending": True, "requires": ["x"]}],
             "edges": [["a", "e1"], ["a", "e2"]]}
    code, out = run(write(tmp_path, graph))
    assert code == 1
    assert any("require the same flags" in p for p in out["data"]["problems"])


def test_bad_input_exits_2(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert run(bad)[0] == 2
    assert run(tmp_path / "missing.json")[0] == 2
