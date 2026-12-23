#!/usr/bin/env python3
"""Check a server-authoritative netcode plan: interpolation, rewind, packet size, bandwidth.

    net_budget.py netcode.json [--json]

The plan (see assets/netcode.json) gives the server tick, snapshot and input rates, the worst
network the game supports (round trip, jitter, loss), the interpolation delay and lag
compensation window, and what one snapshot carries. The check fails when:
- the snapshot rate is above the tick rate, or the input rate is below the snapshot rate;
- the interpolation delay is shorter than two snapshot intervals plus jitter (one lost
  snapshot then freezes remote players; Valve's default is 100 ms at 20 snapshots/s);
- the lag compensation window cannot rewind the worst round trip plus the interpolation
  delay (hits at the supported ping would not register), or exceeds 1000 ms (Source's cap);
- a full snapshot exceeds the MTU payload, or the downstream rate exceeds the client budget.

Warnings: a tick that is not a multiple of the snapshot rate, loss above 5 % with only two
buffered intervals, no prediction above 60 ms round trip, a rewind window above 500 ms.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REQUIRED = ("tick_hz", "snapshot_hz", "input_hz", "max_rtt_ms", "jitter_ms", "packet_loss",
            "interp_delay_ms", "lag_comp_max_ms", "players", "entities_in_view",
            "bytes_per_entity", "mtu_bytes", "client_down_kbps")
UDP_IP_HEADER = 28  # IPv4 + UDP header bytes
REWIND_CAP_MS = 1000  # Valve sv_maxunlag default


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(plan, dict):
        raise InputError("the plan must be a JSON object")
    for key in REQUIRED:
        value = plan.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise InputError(f"{key} must be a number >= 0")
    for key in ("tick_hz", "snapshot_hz", "input_hz", "mtu_bytes"):
        if plan[key] <= 0:
            raise InputError(f"{key} must be above 0")
    if plan["packet_loss"] >= 1:
        raise InputError("packet_loss is a share in 0-1")
    return plan


def check(plan: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    snap_ms = 1000 / plan["snapshot_hz"]
    if plan["snapshot_hz"] > plan["tick_hz"]:
        problems.append("snapshot_hz is above tick_hz: snapshots would repeat ticks")
    elif plan["tick_hz"] % plan["snapshot_hz"]:
        warnings.append("tick_hz is not a multiple of snapshot_hz: snapshot spacing will jitter")
    if plan["input_hz"] < plan["snapshot_hz"]:
        problems.append("input_hz is below snapshot_hz: the server waits on inputs")
    need_interp = 2 * snap_ms + plan["jitter_ms"]
    if plan["interp_delay_ms"] < need_interp:
        problems.append(f"interp_delay_ms {plan['interp_delay_ms']} is under two snapshot "
                        f"intervals plus jitter ({need_interp:.0f} ms): one lost snapshot "
                        "freezes remote players")
    elif plan["packet_loss"] > 0.05 and plan["interp_delay_ms"] < 3 * snap_ms + plan["jitter_ms"]:
        warnings.append("loss above 5 %: buffer three snapshot intervals")
    need_rewind = plan["max_rtt_ms"] + plan["interp_delay_ms"]
    if plan["lag_comp_max_ms"] < need_rewind:
        problems.append(f"lag_comp_max_ms {plan['lag_comp_max_ms']} cannot rewind the worst "
                        f"round trip plus interpolation ({need_rewind:.0f} ms)")
    if plan["lag_comp_max_ms"] > REWIND_CAP_MS:
        problems.append(f"lag_comp_max_ms above {REWIND_CAP_MS} ms: victims die long after "
                        "reaching cover")
    elif plan["lag_comp_max_ms"] > 500:
        warnings.append("rewind window above 500 ms: expect 'shot behind cover' complaints")
    if not plan.get("prediction", True) and plan["max_rtt_ms"] > 60:
        warnings.append("no client prediction above 60 ms round trip: own moves will lag")
    payload = plan.get("snapshot_header_bytes", 16) + (plan["entities_in_view"]
                                                       * plan["bytes_per_entity"])
    if payload > plan["mtu_bytes"]:
        problems.append(f"full snapshot is {payload} bytes, over the {plan['mtu_bytes']}-byte "
                        "payload: delta-compress, quantise or prioritise entities")
    down_kbps = (payload + UDP_IP_HEADER) * plan["snapshot_hz"] * 8 / 1000
    if down_kbps > plan["client_down_kbps"]:
        problems.append(f"downstream {down_kbps:.0f} kbps per client exceeds the "
                        f"{plan['client_down_kbps']} kbps budget")
    data = {"snapshot_interval_ms": round(snap_ms, 2),
            "min_interp_delay_ms": round(need_interp, 1),
            "min_rewind_ms": round(need_rewind, 1),
            "snapshot_bytes": payload,
            "client_down_kbps": round(down_kbps, 1),
            "server_up_kbps": round(down_kbps * plan["players"], 1)}
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a server-authoritative netcode plan.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("plan", help="netcode.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.plan)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = ("Netcode plan holds at the supported network." if ok
                   else f"{len(problems)} netcode plan problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for key, value in data.items():
            print(f"  {key}: {value}")
        for line in problems + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
