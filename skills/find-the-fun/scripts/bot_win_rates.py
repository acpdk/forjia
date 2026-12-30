"""How often runs win with each option, and with each setup (character, difficulty) they played."""

from __future__ import annotations

import math

WIN_MIN_RUNS = 20  # runs on each side before a win rate is compared; common practice
Z = 1.96  # 95 % interval of a normal distribution


def interval(wins: int, runs: int) -> tuple[float, float]:
    """Wilson score interval: it stays inside 0-1 and holds with few runs (Wilson 1927)."""
    rate, square = wins / runs, Z * Z
    middle = (rate + square / (2 * runs)) / (1 + square / runs)
    half = Z / (1 + square / runs) * math.sqrt(
        rate * (1 - rate) / runs + square / (4 * runs * runs))
    return max(0.0, middle - half), min(1.0, middle + half)


def rate(results: list[bool]) -> dict:
    """The win rate of some runs with its interval; only the count when there are too few."""
    if len(results) < WIN_MIN_RUNS:
        return {"runs": len(results), "too_few": True}
    low, high = interval(sum(results), len(results))
    return {"runs": len(results), "win_rate": round(sum(results) / len(results), 3),
            "low": round(low, 3), "high": round(high, 3)}


def difference(strata: list[tuple[list[bool], list[bool]]]) -> dict:
    """Win rate with the option minus without it. Each stratum holds the runs that were offered as
    many options: with two on offer an option is taken more often than with four, so mixing them
    would compare different runs. In one stratum the interval is Newcombe's (1998, method 10); in
    several, each difference and its margins count by the runs behind them."""
    total = gain = below = above = 0.0
    for taken, left in strata:
        with_it, without = sum(taken) / len(taken), sum(left) / len(left)
        low_a, high_a = interval(sum(taken), len(taken))
        low_b, high_b = interval(sum(left), len(left))
        weight = len(taken) * len(left) / (len(taken) + len(left))
        total += weight
        gain += weight * (with_it - without)
        below += weight ** 2 * ((with_it - low_a) ** 2 + (high_b - without) ** 2)
        above += weight ** 2 * ((high_a - with_it) ** 2 + (without - low_b) ** 2)
    gain /= total
    low, high = gain - math.sqrt(below) / total, gain + math.sqrt(above) / total
    verdict = "stronger" if low > 0 else "weaker" if high < 0 else "no clear difference"
    return {"gain": round(gain, 3), "low": round(low, 3), "high": round(high, 3),
            "verdict": verdict}


def options(runs: list[dict]) -> list[dict]:
    """Each option of a choice: runs that took it the first time it was offered, against runs that
    left it then. Only the first offer counts: a run that lasts longer sees more offers, so "had it
    at the end" would call every option good."""
    sides: dict[tuple[str, str], dict[int, tuple[list[bool], list[bool]]]] = {}
    for run in runs:
        seen = set()
        for group, option, offered in run["choices"]:
            names = set(offered)
            for name in names:
                if (group, name) in seen:
                    continue
                seen.add((group, name))
                taken, left = sides.setdefault((group, name), {}).setdefault(len(names), ([], []))
                (taken if name == option else left).append(run["result"] == "win")
    rows = []
    for (group, name), sizes in sorted(sides.items()):
        # An offer that every run took, or that every run left, has nothing to compare with.
        strata = [(taken, left) for taken, left in sizes.values() if taken and left]
        taken = [won for side, _ in strata for won in side]
        left = [won for _, side in strata for won in side]
        row = {"group": group, "option": name, "taken": rate(taken), "left": rate(left)}
        if min(len(taken), len(left)) < WIN_MIN_RUNS:
            row["verdict"] = "too few runs"
        else:
            row.update(difference(strata))
        rows.append(row)
    return rows


def setups(runs: list[dict]) -> dict:
    """Win rate of each setup value, one policy at a time: a mix of players hides both."""
    groups: dict[str, dict[str, dict[str, list[bool]]]] = {}
    for run in runs:
        for kind, value in run["setup"].items():
            if value is None:  # the run logged two values, so nobody knows which one it played
                continue
            groups.setdefault(kind, {}).setdefault(value, {}).setdefault(
                run["policy"] or "unset", []).append(run["result"] == "win")
    return {kind: {value: {policy: rate(results) for policy, results in sorted(by.items())}
                   for value, by in sorted(values.items())}
            for kind, values in sorted(groups.items())}


def win_rates(runs: list[dict]) -> dict:
    """`runs` without the probes. Options are compared among greedy runs only."""
    return {"options": options([r for r in runs if r["policy"] == "greedy"]),
            "setups": setups(runs)}
