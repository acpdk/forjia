#!/usr/bin/env python3
"""Check llama-bench JSON output against the in-game local AI budget.

Reads the file written by `llama-bench -m MODEL -t 2 -ngl 0 -p 256 -n 64 -o json`. Each record
is one test; the generation test has `n_gen` > 0 and `n_prompt` 0, and its speed is `avg_ts`
(tokens per second). The file passes when every generation test:
- ran with at most --max-threads CPU threads (`n_threads`) and 0 GPU layers (`n_gpu_layers`),
  unless --allow-gpu is given;
- generated at least --min-tps tokens per second;
- used a model no larger than --max-model-mb megabytes (`model_size`, bytes).

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MB = 1024 * 1024


class InputError(Exception):
    pass


def load(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    text = path.read_text(encoding="utf-8").strip()
    try:
        records = json.loads(text)
    except json.JSONDecodeError:
        try:  # `-o jsonl` writes one object per line
            records = [json.loads(line) for line in text.splitlines() if line.strip()]
        except json.JSONDecodeError as exc:
            raise InputError(f"Not llama-bench JSON or JSONL: {exc}") from exc
    if isinstance(records, dict):
        records = [records]
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise InputError("Expected a list of llama-bench records.")
    return records


def number(record: dict, key: str, index: int) -> float:
    value = record.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"record {index}: missing or non-numeric '{key}'")
    return float(value)


def check(records: list[dict], min_tps: float, max_threads: int, max_model_mb: float,
          allow_gpu: bool) -> tuple[list[str], dict]:
    problems: list[str] = []
    tests = []
    for index, record in enumerate(records):
        n_gen = number(record, "n_gen", index)
        n_prompt = number(record, "n_prompt", index)
        if n_gen <= 0 or n_prompt > 0:
            continue
        name = record.get("model_filename") or record.get("model_type") or f"record {index}"
        tps = number(record, "avg_ts", index)
        threads = int(number(record, "n_threads", index))
        gpu_layers = int(number(record, "n_gpu_layers", index))
        size_mb = number(record, "model_size", index) / MB
        tests.append({"model": name, "tokens_per_second": round(tps, 2), "threads": threads,
                      "gpu_layers": gpu_layers, "model_mb": round(size_mb, 1)})
        if threads > max_threads:
            problems.append(f"{name}: ran with {threads} threads; the budget is {max_threads}")
        if gpu_layers > 0 and not allow_gpu:
            problems.append(f"{name}: {gpu_layers} GPU layers; measure on the CPU with -ngl 0")
        if tps < min_tps:
            problems.append(f"{name}: {tps:.1f} tokens/s is below {min_tps:g}")
        if size_mb > max_model_mb:
            problems.append(f"{name}: model is {size_mb:.0f} MB; the budget is "
                            f"{max_model_mb:g} MB")
    if not tests:
        raise InputError("No generation test found (n_gen > 0, n_prompt 0); run llama-bench "
                         "with -n 64.")
    return problems, {"tests": tests, "min_tps": min_tps, "max_threads": max_threads,
                      "max_model_mb": max_model_mb}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="llama-bench output (-o json or -o jsonl)")
    parser.add_argument("--min-tps", type=float, default=10.0,
                        help="minimum generated tokens per second (default 10)")
    parser.add_argument("--max-threads", type=int, default=2,
                        help="most CPU threads the test may use (default 2)")
    parser.add_argument("--max-model-mb", type=float, default=1024.0,
                        help="largest model file in MB (default 1024)")
    parser.add_argument("--allow-gpu", action="store_true",
                        help="accept tests that offloaded layers to the GPU")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, data = check(load(Path(args.path)), args.min_tps, args.max_threads,
                               args.max_model_mb, args.allow_gpu)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}) if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = ("Local AI benchmark fits the in-game budget." if ok
               else f"{len(problems)} local AI budget problem(s).")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}, indent=2))
    else:
        print(summary)
        for line in problems:
            print(f"  problem: {line}")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
