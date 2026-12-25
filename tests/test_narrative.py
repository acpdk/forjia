import json

from forjia.review import narrative


def graph(nodes, edges, start="intro"):
    return {"start": start, "nodes": nodes, "edges": edges}


def test_valid_branching_story_passes():
    nodes = {"intro": False, "choice": False, "good": True, "bad": True}
    edges = [("intro", "choice"), ("choice", "good"), ("choice", "bad")]
    problems, stats = narrative.analyse(graph(nodes, edges))
    assert problems == []
    assert stats["endings"] == ["bad", "good"]


def test_detects_unreachable_dead_end_trap_and_missing_ending():
    nodes = {"intro": False, "hall": False, "loop_a": False, "loop_b": False,
             "orphan": False, "end": True}
    edges = [("intro", "hall"), ("intro", "loop_a"), ("loop_a", "loop_b"), ("loop_b", "loop_a"),
             ("intro", "end")]
    problems, _ = narrative.analyse(graph(nodes, edges))
    text = "\n".join(problems)
    assert "'orphan' is unreachable" in text
    assert "'hall' has no exit" in text
    assert "'loop_a' cannot reach any ending" in text
    no_end, _ = narrative.analyse(graph({"intro": False}, []))
    assert "the graph has no ending" in no_end


def test_unreachable_ending_is_reported():
    nodes = {"intro": False, "end": True, "secret": True}
    problems, _ = narrative.analyse(graph(nodes, [("intro", "end")]))
    assert "ending 'secret' is unreachable" in problems


def test_gate_reads_yaml_file(tmp_path, forjia):
    path = tmp_path / "story.yaml"
    path.write_text("start: a\nnodes:\n  - id: a\n  - id: b\n    ending: true\n"
                    "edges:\n  - [a, b]\n", encoding="utf-8")
    code, envelope = forjia("review", "narrative-graph", path)
    assert code == 0, envelope
    assert forjia("review", "narrative-graph", path, "--json") == (code, envelope)


def test_simple_ink_json(tmp_path):
    story = {"inkVersion": 21, "root": [
        [{"->": "start"}, ["done", {"#n": "g-0"}], None],
        "done",
        {"start": [["^Hello", "\n", {"->": "ending"}, None]],
         "ending": [["^Bye", "\n", "end", None]],
         "orphan": [["^Never", "\n", "end", None]]}]}
    path = tmp_path / "story.json"
    path.write_text(json.dumps(story), encoding="utf-8")
    problems, stats = narrative.analyse(narrative.load_graph(path))
    assert "node 'orphan' is unreachable from '__start__'" in problems
    assert "ending" in stats["endings"]
