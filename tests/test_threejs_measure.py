"""`forjia engine measure`: frame times of a three.js game on the real graphics card.

The browser is replaced here. The real one was run by hand (debt D87).
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from forjia.engines.threejs import backend, vite
from forjia.engines.threejs.scenes import write_template
from forjia.envelope import EXIT_BAD_INPUT, EXIT_FAILED, EXIT_OK, ok
from forjia.proc import ProcResult

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
DRIVER = Path(vite.__file__).parent / "measure.mjs"


@pytest.fixture
def game(tmp_path):
    project = tmp_path / "game"
    write_template(project, "game", "0.187.0")
    tool = project.joinpath(*vite.VITE)
    tool.parent.mkdir(parents=True)
    tool.write_text("")
    return project


@pytest.fixture
def measure(game, forjia, monkeypatch):
    """Runs the command with a browser that answers `result`; returns the arguments too."""
    def call(result, *args):
        seen = []

        def run(command, **_):
            seen.extend(command)
            text = f"FORJIA_RESULT {json.dumps(result)}\n" if result else ""
            return ProcResult(command, 0, text, "")

        monkeypatch.setattr(vite, "run", run)
        monkeypatch.setattr(vite, "require_bun", lambda *_: "bun")
        monkeypatch.setattr(backend.ThreejsBackend, "_vite_build",
                            lambda *_, **__: ok("built", {}))
        code, envelope = forjia("engine", "measure", "--engine", "threejs", "--project", game,
                                *args)
        return code, envelope, seen
    return call


def played(frame_ms, **more):
    return {"scene": "main", "gpu": "a card", "backend": "webgpu", "problems": [],
            "frame_ms": frame_ms, "cpu_ms": [2, 4], "gpu_ms": [6] * len(frame_ms), **more}


def test_a_measure_reports_the_card_and_the_times_of_its_frames(measure, tmp_path):
    frames = tmp_path / "runs" / "one.csv"
    code, envelope, seen = measure(played([16.0] * 98 + [30.0, 40.0], draw_calls=12), "--frames",
                                   frames, "--seconds", "4", "--webgl")
    data = envelope["data"]
    assert code == EXIT_OK and "a card" in envelope["summary"]
    assert (data["fps"], data["frame_ms_p95"], data["frame_ms_p99"]) == (61.1, 16.0, 30.0)
    assert (data["cpu_ms"], data["gpu_ms"], data["compute_ms"]) == (3, 6, None)
    assert (data["draw_calls"], data["frames_measured"]) == (12, 100)
    # The screen holds the frames back, so what fits comes from the work of the slowest ones.
    said = data["speed"]
    assert (said["low_1_fps"], said["work_ms"], said["bottleneck"]) == (33.3, 6, "gpu")
    assert frames.read_text().splitlines()[:2] == ["frame_ms", "16.000"]
    assert seen[seen.index("--mode") + 1] == "measure"
    assert seen[seen.index("--seconds") + 1] == "4" and "--webgl" in seen


def test_a_game_under_its_target_fails(measure):
    code, envelope, _ = measure(played([25.0] * 40))
    assert code == EXIT_FAILED and "under the target of 60" in envelope["data"]["problems"][0]
    assert measure(played([25.0] * 40), "--target", "40")[0] == EXIT_OK
    _, envelope, _ = measure(played([16.7] * 40), "--target", "120")
    assert "maxFps" in envelope["data"]["problems"][0]


def test_a_measure_without_graphics_card_times_says_so(measure):
    code, envelope, _ = measure(played([16.7] * 40, gpu_ms=[0, 0]))
    assert code == EXIT_OK and envelope["data"]["gpu_ms"] is None
    assert "no graphics card times" in envelope["warnings"][0]


def test_a_moment_of_a_slow_card_does_not_move_its_time(measure):
    _, envelope, _ = measure(played([16.7] * 40, gpu_ms=[1.2] * 36 + [5.6] * 4))
    data = envelope["data"]
    assert (data["gpu_ms"], data["gpu_ms_p95"], envelope["warnings"]) == (1.2, 5.6, [])


def test_missing_times_of_the_card_are_said(measure):
    code, envelope, _ = measure(played([16.7] * 40, gpu_ms=[1] * 23))
    assert code == EXIT_OK and "23 of 40 frames" in envelope["warnings"][0]


def test_a_measure_that_drew_nothing_is_never_a_pass(measure):
    code, envelope, _ = measure(played([]))
    assert code == EXIT_FAILED and "no frame was drawn" in envelope["data"]["problems"][0]
    assert measure(None)[0] == EXIT_FAILED
    _, envelope, _ = measure({"ok": False, "message": "no screen session"})
    assert envelope["data"]["problems"] == ["no screen session"]


@pytest.mark.parametrize("args", [("--seconds", "600"), ("--seconds", "nan"), ("--target", "-1"),
                                  ("--resolution", "big")])
def test_a_measure_has_limits(measure, args):
    code, _, seen = measure(played([16.7]), *args)
    assert code == EXIT_BAD_INPUT and not seen


def test_a_measure_dry_run_opens_nothing(measure):
    code, _, seen = measure(played([16.7]), "--dry-run")
    assert code == EXIT_OK and not seen


def test_another_engine_says_how_to_measure(tmp_path, forjia):
    code, envelope = forjia("engine", "measure", "--engine", "godot", "--project", tmp_path)
    assert code == EXIT_FAILED and "gpu-profiling" in " ".join(envelope["data"]["steps"])


def node(code):
    done = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True,
                          text=True, check=False, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


@needs_node
def test_the_browser_keeps_the_frame_limit_of_the_persons_screen():
    options = node(f"""
delete process.env.FORJIA_CHROMIUM;
delete process.env.FORJIA_MEASURE_SOFTWARE;
process.env.DISPLAY = ':0';
const {{ launchMeasured }} = await import({json.dumps(DRIVER.as_uri())});
const playwright = {{ chromium: {{ launch: async (options) => options }} }};
console.log(JSON.stringify(await launchMeasured(playwright, {{ width: 800, height: 600 }})));
""")
    assert options["headless"] is False and options["channel"] == "chrome"
    assert not [a for a in options["args"] if "vsync" in a or "frame-rate" in a or "swift" in a]


@needs_node
def test_a_software_renderer_is_refused_before_the_game_opens():
    opened = node(f"""
delete process.env.FORJIA_MEASURE_SOFTWARE;
const {{ measure }} = await import({json.dumps(DRIVER.as_uri())});
const opened = [];
const page = {{ route: async () => {{}}, goto: async (url) => opened.push(url),
  evaluate: async () => ({{ webgpu: '', webgl: 'ANGLE (Google, SwiftShader driver)' }}) }};
const said = await measure(page, {{ origin: 'http://o', url: 'http://o/game', seconds: 1 }}, [])
  .catch((error) => error.message);
console.log(JSON.stringify({{ opened, said }}));
""")
    assert "draws in software" in opened["said"]
    assert opened["opened"] == ["http://o/forjia-graphics-card"]


@needs_node
def test_the_runtime_keeps_one_time_per_frame_only_when_asked(game):
    runtime = (game / "src/forjia/runtime.js").read_text(encoding="utf-8")
    assert "params.has('measure') ? createMeter(renderer) : null" in runtime
    meter = runtime.split("function createMeter")[1].split("\nasync function ")[0]
    times = node("const status = {}; function createMeter" + meter + """
let answer = 3;
const renderer = { backend: {}, info: { render: { drawCalls: 7, triangles: 90 }, compute: {} },
  resolveTimestampsAsync: async () => answer };
const meter = createMeter(renderer);
const settle = () => new Promise((done) => setTimeout(done));
meter(0, 9); await settle();
status.measure.reset();
meter(100, 1); await settle();
answer = undefined;
meter(116, 2); await settle();
console.log(JSON.stringify(status.measure));
""")
    assert times == {"frame_ms": [16], "cpu_ms": [1, 2], "gpu_ms": [3], "compute_ms": [],
                     "draw_calls": 7, "triangles": 90}
