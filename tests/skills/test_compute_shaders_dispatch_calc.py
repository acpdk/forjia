import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "compute-shaders" / "scripts"
          / "dispatch_calc.py")


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_image_dispatch_rounds_up():
    code, report = run("--items", "1920x1080", "--group", "8x8", "--api", "webgpu")
    assert code == 0
    assert report["data"]["groups"] == [240, 135, 1]
    code, report = run("--items", "100", "--group", "64")
    assert report["data"]["groups"] == [2, 1, 1]
    assert any("bounds" in w or "return early" in w for w in report["warnings"])


def test_limits_per_api():
    assert run("--items", "100000", "--group", "256", "--api", "webgpu")[0] == 0
    code, report = run("--items", "100000", "--group", "256", "--api", "vulkan")
    assert code == 1 and any("128" in p for p in report["data"]["problems"])
    assert run("--items", "100000", "--group", "1024", "--api", "d3d11")[0] == 0
    code, report = run("--items", "8x8x8", "--group", "1x1x128", "--api", "d3d11")
    assert code == 1 and any("size z" in p for p in report["data"]["problems"])


def test_group_count_and_shared_memory_limits():
    code, report = run("--items", "10000000", "--group", "64")
    assert code == 1 and any("groups on x" in p for p in report["data"]["problems"])
    code, report = run("--items", "1024", "--group", "64", "--shared-bytes", "20000")
    assert code == 1 and any("shared" in p for p in report["data"]["problems"])


def test_odd_group_warns_and_bad_input():
    code, report = run("--items", "1000", "--group", "50")
    assert code == 0 and any("multiple of 32" in w for w in report["warnings"])
    assert run("--items", "abc", "--group", "8")[0] == 2
    assert run("--items", "0", "--group", "8")[0] == 2
