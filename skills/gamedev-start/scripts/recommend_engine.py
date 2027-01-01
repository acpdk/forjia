#!/usr/bin/env python3
"""Rank game engines for a new project from the host and the interview answers.

ForjIA Engine is the default for everything: any delivery, size and look. Another engine goes first
only when the person names it (--prefer); ForjIA never changes the engine by itself. What the
default lacks for this game (--needs, size) is in `default_engine.missing`, to tell the person and
program it in the game. When the default cannot reach a target, `recommended` is null and
`ask_person` holds the choice, which is the person's: the default without that target, or another
engine with it. The other engines follow by score, as alternatives. An engine with a blocker (its
editor does not run on this computer, or it cannot ship to a target) goes last.

The score orders the engines by the criteria in assets/engine-matrix.md: hardware (Unreal and
CryEngine deprioritised without a dedicated GPU or under 16 GB RAM), targets, scope, 2D/3D, cost
preference, the art style family, the engine the team already works in (--knows) and what is
installed. A style never takes points from an engine: the look asked for is the goal in all of them
(art-style-profiles/references/engine-fidelity.md).
Host data and installed engines come from a saved `forjia env detect` envelope (--env) or from
--os/--ram-gb/--gpu/--installed flags.

Exit codes: 0 an engine, or a choice for the person, 2 bad input.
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

ENGINES = ("godot", "unity", "unreal", "o3de", "cryengine", "threejs", "forjia")
EDITOR_OS = {
    "godot": {"windows", "macos", "linux"}, "unity": {"windows", "macos", "linux"},
    "unreal": {"windows", "macos", "linux"}, "o3de": {"windows", "linux"},
    "cryengine": {"windows"}, "threejs": {"windows", "macos", "linux"},
    "forjia": {"windows", "macos", "linux"},
}
HEAVY = {"unreal", "cryengine"}
MIN_RAM_GB = 16
OPEN_LICENCE = {"godot", "o3de", "threejs", "forjia"}
DESKTOP = {"windows", "linux", "macos", "steamdeck"}
PHONES = {"android", "ios"}
CONSOLES = {"switch", "playstation", "xbox"}
# Target support: True ships, None needs checking or a third party, False not available.
TARGETS = {
    "godot": {"web": True, "android": True, "ios": True, "console": None, "vr": True},
    "unity": {"web": True, "android": True, "ios": True, "console": True, "vr": True},
    "unreal": {"web": False, "android": True, "ios": True, "console": True, "vr": True},
    "o3de": {"web": False, "android": None, "ios": None, "console": None, "vr": None},
    "cryengine": {"web": False, "android": False, "ios": False, "console": True, "vr": None},
    "threejs": {"web": True, "android": True, "ios": True, "console": False, "vr": None},
    "forjia": {"web": True, "android": False, "ios": False, "console": False, "vr": False},
}
DESKTOP_TARGETS = {"o3de": {"windows", "linux"}, "cryengine": {"windows"}}
INSTALLED_BONUS = 3  # common practice: nothing to download, account and licence already set up
KNOWN_BONUS = 5  # common practice: a team is fastest in the engine it already works in
DEFAULT_ENGINE = "forjia"  # the project owner's rule: for everything, unless another is asked for
ONLINE_LACK = ("online play: the engine serves a game over the network and joins it from computers "
               "and browsers, but it does not find other players, has no accounts, and somebody "
               "has to keep the server running; no game has been made with it yet")
# What it lacks, from its manual and its docs/debt.md; engine-forjia says how to go on with it.
DEFAULT_LACKS = {
    "saves": "saved progress: the engine does not keep it, so the game has to",
    "pathfinding": "characters that find their own way: the engine has no navigation",
    "ragdolls": "ragdolls: its physics has no joints",
    "streamed-world": "a world too large to keep loaded: it loads the whole level",
    "server-netcode": ONLINE_LACK,
    "rollback": ONLINE_LACK,
}
# Said before anything starts for a target that it reaches with limits (its docs/debt.md, E151).
DEFAULT_WEB = ("proof in real browsers: the game needs one with WebGPU, and the engine was only "
               "tried in Chrome without a graphics card, so open the first playable on the "
               "person's device")
PROVED_SCOPES = ("jam", "indie")
PROTOTYPE_ENGINE = "threejs"  # the first alternative for a prototype, the last for a finished game
DELIVERABLES = ("full-game", "demo", "tech-demo", "prototype")  # as in game-completion
SCOPES = ("jam", "indie", "aa", "aaa")
# Style families from art-style-profiles/assets/profiles.json; kept here so this script runs alone.
STYLES = ("pixel-art", "illustrated-2d", "low-poly", "cartoon", "toon", "hand-painted", "voxel",
          "retro-3d", "realistic", "stylized-realism", "anime-3d", "hd-2d", "vector-flat",
          "silhouette", "painterly-3d", "papercraft", "noir", "retro-console")
REALISTIC_BONUS = {"unreal": 5, "unity": 1}  # common practice: Lumen, Nanite, scanned libraries
STYLIZED_BONUS = {"unreal": 2, "unity": 1}  # common practice: GI and a post stack for a graded look


def host_from_env(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    data = data.get("data") or data
    host = data.get("host") or {}
    if "os" not in host:
        raise ValueError(f"{path} has no data.host.os; save `forjia env detect` output")
    gpus = host.get("gpus") or []
    return {"os": host["os"], "ram_gb": host.get("ram_gb"), "dedicated_gpu": bool(gpus),
            "installed": {t["name"]: t.get("version") for t in data.get("tools") or []
                          if t.get("found") and t.get("name") in ENGINES}}


def target_key(target: str) -> str:
    return "console" if target in CONSOLES else target


def is_weak(host: dict) -> bool:
    """True when the computer cannot run a high-end 3D pipeline well."""
    ram = host.get("ram_gb")
    return not host.get("dedicated_gpu") or (ram is not None and ram < MIN_RAM_GB)


def score_engine(engine: str, host: dict, answers: dict) -> dict:
    score, reasons, blockers = 0, [], []
    weak_host = is_weak(host)
    if host["os"] not in EDITOR_OS[engine]:
        blockers.append(f"editor does not run on {host['os']}")
    if engine in HEAVY and weak_host:
        score -= 4
        reasons.append(f"deprioritised: needs a dedicated GPU and {MIN_RAM_GB}+ GB RAM")
    for target in answers["targets"]:
        if target in DESKTOP:
            allowed = DESKTOP_TARGETS.get(engine)
            if allowed is not None and target not in allowed and target != "steamdeck":
                blockers.append(f"cannot ship to {target}")
            continue
        support = TARGETS[engine].get(target_key(target))
        if support is False:
            blockers.append(f"no official export to {target}")
        elif support is None:
            score -= 1
            reasons.append(f"{target}: check current support or a porting partner")
    score += fit_score(engine, answers, reasons, weak_host)
    score += style_score(engine, answers, reasons, weak_host)
    installed = host.get("installed") or {}
    if engine in installed:
        score += INSTALLED_BONUS
        version = f" ({installed[engine]})" if installed[engine] else ""
        reasons.append(f"already installed on this computer{version}")
    if engine in answers["knows"] and engine != PROTOTYPE_ENGINE:
        score += KNOWN_BONUS
        reasons.append("the team already works in it")
    if engine == answers.get("prefer"):
        reasons.append("named by the person")
    return {"engine": engine, "score": score, "installed": engine in installed,
            "reasons": reasons, "blockers": blockers}


def fit_score(engine: str, answers: dict, reasons: list[str], weak_host: bool = False) -> int:
    scope, dims, score = answers["scope"], answers["dims"], 0
    if engine == "threejs":
        if answers["deliverable"] == "prototype":
            reasons.append("no editor or account, and a prototype opens in a browser")
        else:
            reasons.append("a finished game is better served by an engine with its own tools, "
                           "unless the person chooses three.js")
        shells = [name for name, group in (("Electron", DESKTOP), ("Capacitor", PHONES))
                  if group & set(answers["targets"])]
        if shells:
            reasons.append(f"ships to these targets inside {' and '.join(shells)}")
        if scope == "aaa":
            reasons.append("very large worlds are limited by browser memory: stream the world")
        return score + (2 if not answers["paid_ok"] else 0)
    # Unreal leads only at aaa on a computer that runs it; jam, indie and aa 3D, and aaa on a
    # weak computer, favour light, fully automated engines (Godot first).
    big = scope == "aaa" and not weak_host
    if dims == "2d":
        score += {"godot": 3, "unity": 2}.get(engine, -2)
        reasons.append("2D: Godot and Unity have dedicated 2D tools")
    elif big:
        score += {"unreal": 3, "unity": 2, "o3de": 1, "cryengine": 1}.get(engine, 0)
        reasons.append(f"{dims} at {scope} scope favours high-end 3D pipelines")
    else:
        score += {"godot": 3, "unity": 2}.get(engine, 0)
        why = "on this computer" if scope == "aaa" else "scope"
        reasons.append(f"{dims} at {scope} {why} favours light, fast-iteration engines")
    if not answers["paid_ok"]:
        if engine in OPEN_LICENCE:
            score += 2
        else:
            score -= 2
            reasons.append("revenue-based licence terms; the person prefers free and open tools")
    if engine == "godot":
        score += 1
        reasons.append("every engine-contract operation automated through the CLI")
    if engine == DEFAULT_ENGINE:
        reasons.append("the default: made for agents, every operation and the playing bot "
                       "automated; early, and no whole game has been made with it")
    if engine == "cryengine" and answers.get("prefer") != "cryengine":
        score -= 2
        reasons.append("mostly manual operations in forjia; choose only on request")
    return score


def style_score(engine: str, answers: dict, reasons: list[str], weak_host: bool) -> int:
    style = answers.get("style")
    if not style:
        return 0
    score = 0
    if style == "realistic" and answers["dims"] == "3d" and answers["scope"] in ("aa", "aaa"):
        if weak_host:
            reasons.append("realistic look kept as the goal: on this computer bake the light, "
                           "edit at low settings and capture on the target machine")
        elif engine in REALISTIC_BONUS:
            score += REALISTIC_BONUS[engine]
            reasons.append("realistic 3D at aa or aaa: real-time GI and dense geometry")
    if style == "stylized-realism" and answers["dims"] == "3d" \
            and answers["scope"] in ("aa", "aaa") and not weak_host and engine in STYLIZED_BONUS:
        score += STYLIZED_BONUS[engine]
        reasons.append("stylised realism at aa or aaa: real-time GI and a graded post stack")
    return score


def default_missing(answers: dict) -> list[str]:
    """What DEFAULT_ENGINE lacks for this game and the game has to bring, in plain words."""
    missing = [DEFAULT_LACKS[need] for need in answers["needs"]]
    if "web" in answers["targets"]:
        missing.append(DEFAULT_WEB)
    if answers["scope"] not in PROVED_SCOPES:
        missing.append(f"{answers['scope']} size: no game of that size has been made with it, so "
                       "build and measure one full level first")
    return list(dict.fromkeys(missing))


def rank(host: dict, answers: dict) -> list[dict]:
    results = [score_engine(e, host, answers) for e in ENGINES]
    prototype = answers["deliverable"] == "prototype"
    return sorted(results, key=lambda r: (
        bool(r["blockers"]), r["engine"] != answers.get("prefer"), r["engine"] != DEFAULT_ENGINE,
        (r["engine"] == PROTOTYPE_ENGINE) != prototype, -r["score"], r["engine"]))


def choice(ranking: list[dict], answers: dict) -> tuple[str | None, dict | None]:
    """The engine to use, or the question that only the person can answer."""
    fits = [r["engine"] for r in ranking if not r["blockers"]]
    if fits and fits[0] in (answers.get("prefer"), DEFAULT_ENGINE):
        return fits[0], None
    lost = [t for t in answers["targets"] if TARGETS[DEFAULT_ENGINE].get(target_key(t)) is False]
    kept = [t for t in answers["targets"] if t not in lost]
    options = [{"engine": DEFAULT_ENGINE, "targets": kept or sorted(DESKTOP - {"steamdeck"})}]
    options += [{"engine": engine, "targets": answers["targets"]} for engine in fits[:1]]
    return None, {"cannot_reach": lost, "options": options}


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--env", help="saved `forjia env detect` JSON")
    parser.add_argument("--os", choices=["windows", "macos", "linux"])
    parser.add_argument("--ram-gb", type=float)
    parser.add_argument("--gpu", choices=["yes", "no"], help="dedicated GPU present")
    parser.add_argument("--installed", default="", help="with --os: comma separated engines "
                        "installed on this computer")
    parser.add_argument("--dims", required=True, choices=["2d", "2.5d", "3d"])
    parser.add_argument("--scope", required=True, choices=SCOPES)
    parser.add_argument("--targets", default="", help="comma separated game.yaml targets")
    parser.add_argument("--paid-ok", choices=["yes", "no"], default="yes",
                        help="revenue-based or subscription licences acceptable")
    parser.add_argument("--prefer", choices=ENGINES, help="engine the person named")
    parser.add_argument("--deliverable", choices=DELIVERABLES, default="full-game",
                        help="what the person holds at the end (default: full-game)")
    parser.add_argument("--knows", default="", help="comma separated engines the person or the "
                        "team already works in, from their own words")
    parser.add_argument("--needs", default="", help="comma separated, what the game needs "
                        f"that the default engine lacks: {', '.join(DEFAULT_LACKS)}")
    parser.add_argument("--style", choices=STYLES, help="art style family (art-style-profiles)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.env:
            host = host_from_env(Path(args.env))
        elif args.os:
            host = {"os": args.os, "ram_gb": args.ram_gb, "dedicated_gpu": args.gpu == "yes",
                    "installed": dict.fromkeys(e.strip() for e in args.installed.split(",")
                                               if e.strip() in ENGINES)}
        else:
            raise ValueError("give --env FILE or --os")
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    knows = [e.strip() for e in args.knows.split(",") if e.strip()]
    unknown = sorted(set(knows) - set(ENGINES))
    if unknown:
        print(f"error: --knows: unknown engine {', '.join(unknown)}; use {', '.join(ENGINES)}",
              file=sys.stderr)
        return 2
    needs = [n.strip() for n in args.needs.split(",") if n.strip()]
    unknown = sorted(set(needs) - set(DEFAULT_LACKS))
    if unknown:
        print(f"error: --needs: unknown need {', '.join(unknown)}; use {', '.join(DEFAULT_LACKS)}",
              file=sys.stderr)
        return 2
    answers = {"dims": args.dims, "scope": args.scope, "paid_ok": args.paid_ok == "yes",
               "prefer": args.prefer, "style": args.style, "deliverable": args.deliverable,
               "knows": knows, "needs": needs,
               "targets": [t.strip() for t in args.targets.split(",") if t.strip()]}
    ranking = rank(host, answers)
    recommended, ask_person = choice(ranking, answers)
    missing = default_missing(answers)
    report = {"ok": True, "host": host, "answers": answers,
              "default_engine": {"engine": DEFAULT_ENGINE, "missing": missing},
              "recommended": recommended, "ask_person": ask_person, "ranking": ranking}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for item in ranking:
            state = "BLOCKED" if item["blockers"] else f"score {item['score']}"
            print(f"{item['engine']}: {state}" + (", installed" if item["installed"] else ""))
            for line in item["blockers"] + item["reasons"]:
                print(f"    - {line}")
        for line in missing:
            print(f"ForjIA Engine, the default, lacks {line}")
        if ask_person:
            print(f"ForjIA Engine cannot reach {', '.join(ask_person['cannot_reach'])}. "
                  "The person chooses:")
            for option in ask_person["options"]:
                print(f"    - {option['engine']}, for {', '.join(option['targets'])}")
        else:
            print(f"Recommended: {recommended}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
