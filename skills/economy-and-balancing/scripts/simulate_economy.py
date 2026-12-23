#!/usr/bin/env python3
"""Simulate a game economy hour by hour and check pacing and inflation.

Reads the JSON written from assets/economy.json:
- sources and sinks per currency, with an hourly rate, optional growth per hour (0.1 = +10 %
  each hour), from_hour/until_hour and `mandatory` for sinks the player cannot skip;
- items with a price and the hour the design wants the player to afford them.

The simulated player buys items in list order as soon as they can. Checks:
- each item is bought within the tolerance of its target hour (default +-25 %, at least 1 h);
- the balance never goes negative because of a mandatory sink;
- over the last third of the run, sinks remove at least `--min-sink-ratio` of what sources
  add, and the final balance is not above `--hoard-factor` x the dearest item (inflation).

Run it at --earn-scale 0.5 and 1.5 as well to see slow and fast players.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(spec, dict) or not spec.get("sources"):
        raise InputError("The economy spec needs at least one source.")
    return spec


def rate(flow: dict, hour: int) -> float:
    start = flow.get("from_hour", 0)
    end = flow.get("until_hour")
    if hour < start or (end is not None and hour >= end):
        return 0.0
    return float(flow["per_hour"]) * (1 + float(flow.get("growth_per_hour", 0))) ** (hour - start)


def simulate(spec: dict, earn_scale: float) -> dict:
    hours = int(spec.get("hours", 20))
    currencies = {f["currency"] for f in spec["sources"] + spec.get("sinks", [])}
    currencies |= {i["currency"] for i in spec.get("items", [])}
    balance = dict.fromkeys(currencies, 0.0)
    pending = list(spec.get("items", []))
    bought, curve, negatives = {}, [], []
    added = {c: [0.0] * hours for c in currencies}
    removed = {c: [0.0] * hours for c in currencies}
    for hour in range(hours):
        for flow in spec["sources"]:
            amount = rate(flow, hour) * earn_scale
            balance[flow["currency"]] += amount
            added[flow["currency"]][hour] += amount
        for flow in spec.get("sinks", []):
            amount = rate(flow, hour)
            balance[flow["currency"]] -= amount
            removed[flow["currency"]][hour] += amount
            if flow.get("mandatory") and balance[flow["currency"]] < 0:
                negatives.append({"hour": hour + 1, "sink": flow["name"]})
        for item in list(pending):
            if balance[item["currency"]] >= item["price"]:
                balance[item["currency"]] -= item["price"]
                removed[item["currency"]][hour] += item["price"]
                bought[item["name"]] = hour + 1
                pending.remove(item)
            else:
                break
        curve.append({"hour": hour + 1, **{c: round(v, 1) for c, v in balance.items()}})
    return {"hours": hours, "balance": balance, "bought": bought, "curve": curve,
            "negatives": negatives, "added": added, "removed": removed}


def check(spec: dict, result: dict, tolerance: float, min_sink_ratio: float,
          hoard_factor: float) -> tuple[list[str], list[str]]:
    problems, warnings = [], []
    for item in spec.get("items", []):
        target = float(item["target_hour"])
        got = result["bought"].get(item["name"])
        if got is None:
            problems.append(f"'{item['name']}' is never affordable within {result['hours']} h "
                            f"(target hour {target:g})")
            continue
        slack = max(1.0, tolerance * target)
        if abs(got - target) > slack:
            when = "early" if got < target else "late"
            problems.append(f"'{item['name']}' is bought at hour {got}, too {when} for target "
                            f"{target:g} (+-{slack:g} h)")
    for event in result["negatives"][:5]:
        problems.append(f"hour {event['hour']}: mandatory sink '{event['sink']}' drives the "
                        "balance below zero")
    third = max(1, result["hours"] // 3)
    for currency, added in result["added"].items():
        late_in = sum(added[-third:])
        late_out = sum(result["removed"][currency][-third:])
        if late_in > 0 and late_out / late_in < min_sink_ratio:
            problems.append(f"{currency}: in the last {third} h sinks remove "
                            f"{late_out / late_in:.0%} of income (minimum {min_sink_ratio:.0%});"
                            " currency piles up")
        prices = [i["price"] for i in spec.get("items", []) if i["currency"] == currency]
        if prices and result["balance"][currency] > hoard_factor * max(prices):
            problems.append(f"{currency}: final balance {result['balance'][currency]:.0f} is "
                            f"over {hoard_factor:g}x the dearest item; nothing left worth buying")
        if not prices and not any(s["currency"] == currency for s in spec.get("sinks", [])):
            warnings.append(f"{currency} has sources but no sink or item")
    return problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="economy spec JSON")
    parser.add_argument("--earn-scale", type=float, default=1.0,
                        help="multiply every source (0.5 slow player, 1.5 fast player)")
    parser.add_argument("--tolerance", type=float, default=0.25,
                        help="allowed distance from target hour as a share of it")
    parser.add_argument("--min-sink-ratio", type=float, default=0.5,
                        help="sinks / sources over the last third of the run")
    parser.add_argument("--hoard-factor", type=float, default=2.0,
                        help="final balance allowed as a multiple of the dearest item")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        spec = load(Path(args.path))
        result = simulate(spec, args.earn_scale)
        problems, warnings = check(spec, result, args.tolerance, args.min_sink_ratio,
                                   args.hoard_factor)
    except (InputError, KeyError, TypeError, ValueError) as exc:
        message = f"missing field {exc}" if isinstance(exc, KeyError) else str(exc)
        print(json.dumps({"ok": False, "summary": message, "data": {}, "warnings": []})
              if args.json else f"error: {message}")
        return 2
    ok = not problems
    summary = (f"Economy passes at earn scale {args.earn_scale:g}: items on time, no inflation."
               if ok else f"{len(problems)} economy problem(s) at earn scale {args.earn_scale:g}.")
    data = {"earn_scale": args.earn_scale, "bought_at_hour": result["bought"],
            "final_balance": {c: round(v, 1) for c, v in result["balance"].items()},
            "curve": result["curve"], "problems": problems}
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2))
    else:
        print(summary)
        for name, hour in result["bought"].items():
            print(f"  bought {name} at hour {hour}")
        for line in problems:
            print(f"  problem: {line}")
        for line in warnings:
            print(f"  warning: {line}")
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
