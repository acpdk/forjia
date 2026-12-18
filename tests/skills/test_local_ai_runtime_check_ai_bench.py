"""Tests for skills/local-ai-runtime/scripts/check_ai_bench.py."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2]
          / "skills/local-ai-runtime/scripts/check_ai_bench.py")
MB = 1024 * 1024


def record(n_prompt=0, n_gen=64, ts=18.0, threads=2, ngl=0, size_mb=800):
    return {"model_filename": "lantern-1b-q4_k_m.gguf", "model_size": size_mb * MB,
            "n_prompt": n_prompt, "n_gen": n_gen, "avg_ts": ts, "n_threads": threads,
            "n_gpu_layers": ngl}


def run(path, *args):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json", *args],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, json.loads(result.stdout)


def write(tmp_path, records):
    path = tmp_path / "bench.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


def test_passes_within_budget(tmp_path):
    path = write(tmp_path, [record(n_prompt=256, n_gen=0, ts=90.0), record()])
    code, out = run(path)
    assert code == 0, out
    assert out["ok"] is True
    assert out["data"]["tests"][0]["tokens_per_second"] == 18.0


def test_reports_each_budget_breach(tmp_path):
    path = write(tmp_path, [record(ts=6.9, threads=8, ngl=99, size_mb=2500)])
    code, out = run(path)
    assert code == 1
    problems = " ".join(out["data"]["problems"])
    for word in ("threads", "GPU layers", "tokens/s", "MB"):
        assert word in problems


def test_allow_gpu_and_thresholds(tmp_path):
    path = write(tmp_path, [record(ts=12.0, ngl=20)])
    assert run(path)[0] == 1
    assert run(path, "--allow-gpu")[0] == 0
    assert run(path, "--allow-gpu", "--min-tps", "15")[0] == 1


def test_reads_jsonl(tmp_path):
    path = tmp_path / "bench.jsonl"
    path.write_text(json.dumps(record()) + "\n", encoding="utf-8")
    assert run(path)[0] == 0


def test_bad_input(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    no_gen = write(tmp_path, [record(n_prompt=256, n_gen=0)])
    assert run(no_gen)[0] == 2
    broken = write(tmp_path, [{"n_gen": 64, "n_prompt": 0}])
    assert run(broken)[0] == 2
