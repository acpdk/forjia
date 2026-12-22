#!/usr/bin/env python3
"""Rank game engines for a new project from the host and the interview answers.

Applies the criteria in assets/engine-matrix.md: editor OS support, hardware (Unreal and
CryEngine deprioritised without a dedicated GPU or under 16 GB RAM), targets, scope, 2D/3D,
cost preference, the art style family and an engine the person named. Realistic 3D at aa
or aaa scope leans to Unreal (stylised realism a little); an engine the style family's
profile advises against loses points. A browser-only game (targets: web and nothing else)
gets three.js first; three.js is blocked for any other target. An engine already installed on
this computer gains points, so it wins over a close alternative but not over a much better fit.
Host data and installed engines come from a saved `forjia env detect` envelope (--env) or from
--os/--ram-gb/--gpu/--installed flags.

Exit codes: 0 at least one engine fits, 1 no engine fits, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ENGINES = ("godot", "unity", "unreal", "o3de", "cryengine", "threejs")
EDITOR_OS = {
    "godot": {"windows", "macos", "linux"}, "unity": {"windows", "macos", "linux"},
    "unreal": {"windows", "macos", "linux"}, "o3de": {"windows", "linux"},
    "cryengine": {"windows"}, "threejs": {"windows", "macos", "linux"},
}
HEAVY = {"unreal", "cryengine"}
MIN_RAM_GB = 16
OPEN_LICENCE = {"godot", "o3de", "threejs"}
DESKTOP = {"windows", "linux", "macos", "steamdeck"}
CONSOLES = {"switch", "playstation", "xbox"}
# Target support: True ships, None needs checking or a third party, False not available.
TARGETS = {
    "godot": {"web": True, "android": True, "ios": True, "console": None, "vr": True},
    "unity": {"web": True, "android": True, "ios": True, "console": True, "vr": True},
    "unreal": {"web": False, "android": True, "ios": True, "console": True, "vr": True},
    "o3de": {"web": False, "android": None, "ios": None, "console": None, "vr": None},
    "cryengine": {"web": False, "android": False, "ios": False, "console": True, "vr": None},
    "threejs": {"web": True, "android": False, "ios": False, "console": False, "vr": None},
}
DESKTOP_TARGETS = {"o3de": {"windows", "linux"}, "cryengine": {"windows"}, "threejs": set()}
INSTALLED_BONUS = 3  # common practice: nothing to download, account and licence already set up
BROWSER_ONLY_BONUS = 8  # outranks every fit score: the person's rule for web-only games
SCOPES = ("jam", "indie", "aa", "aaa")
# Style families from art-style-profiles/assets/profiles.json; kept here so this script runs alone.
STYLES = ("pixel-art", "illustrated-2d", "low-poly", "cartoon", "toon", "hand-painted", "voxel",
          "retro-3d", "realistic", "stylized-realism", "anime-3d", "hd-2d", "vector-flat",
          "silhouette", "painterly-3d", "papercraft", "noir", "retro-console")
STYLE_AVOID = {"pixel-art": {"unreal", "cryengine", "o3de"},
               "illustrated-2d": {"cryengine", "o3de"},
               "low-poly": {"cryengine"}, "cartoon": {"cryengine"}, "toon": {"cryengine"},
               "hand-painted": {"cryengine"}, "voxel": {"cryengine"},
               "retro-3d": {"unreal", "cryengine"}, "realistic": {"threejs"},
               "stylized-realism": {"cryengine"}, "anime-3d": {"cryengine"},
               "hd-2d": {"cryengine", "o3de"}, "vector-flat": {"unreal", "cryengine", "o3de"},
               "silhouette": {"cryengine"}, "painterly-3d": {"cryengine"},
               "papercraft": {"cryengine"}, "noir": {"cryengine"},
               "retro-console": {"unreal", "cryengine", "o3de"}}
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
            if allowed is not None and target not in allowed and (
                    target != "steamdeck" or not allowed):
                blockers.append(f"cannot ship to {target}")
            continue
        support = TARGETS[engine].get(target_key(target))
        if support is False:
            blockers.append(f"no official export to {target}")
        elif support is None:
            score -= 1
            reasons.append(f"{target}: check current support or a porting partner")
    if engine == "threejs" and not browser_only(answers):
        blockers.append("three.js is used only for games whose sole target is the web browser")
    score += fit_score(engine, answers, reasons, weak_host)
    score += style_score(engine, answers, reasons, weak_host)
    installed = host.get("installed") or {}
    if engine in installed:
        score += INSTALLED_BONUS
        version = f" ({installed[engine]})" if installed[engine] else ""
        reasons.append(f"already installed on this computer{version}")
    if engine == answers.get("prefer"):
        score += 10
        reasons.append("named by the person")
    return {"engine": engine, "score": score, "installed": engine in installed,
            "reasons": reasons, "blockers": blockers}


def browser_only(answers: dict) -> bool:
    return answers["targets"] == ["web"]


def fit_score(engine: str, answers: dict, reasons: list[str], weak_host: bool = False) -> int:
    scope, dims, score = answers["scope"], answers["dims"], 0
    if engine == "threejs":
        if browser_only(answers):
            score += BROWSER_ONLY_BONUS
            reasons.append("browser-only game: plain web tech, small download, runs on any "
                           "device with a browser, full CLI for forjia")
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
            reasons.append("realistic look wanted, but this computer cannot run it well; offer "
                           "grounded, stylised realism in the first engine instead")
        elif engine in REALISTIC_BONUS:
            score += REALISTIC_BONUS[engine]
            reasons.append("realistic 3D at aa or aaa: real-time GI and dense geometry")
    if style == "stylized-realism" and answers["dims"] == "3d" \
            and answers["scope"] in ("aa", "aaa") and not weak_host and engine in STYLIZED_BONUS:
        score += STYLIZED_BONUS[engine]
        reasons.append("stylised realism at aa or aaa: real-time GI and a graded post stack")
    if engine in STYLE_AVOID.get(style, set()):
        score -= 2
        reasons.append(f"a poor fit for the {style} look (art-style-profiles)")
    return score


def rank(host: dict, answers: dict) -> list[dict]:
    results = [score_engine(e, host, answers) for e in ENGINES]
    return sorted(results, key=lambda r: (bool(r["blockers"]), -r["score"], r["engine"]))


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
    answers = {"dims": args.dims, "scope": args.scope, "paid_ok": args.paid_ok == "yes",
               "prefer": args.prefer, "style": args.style,
               "targets": [t.strip() for t in args.targets.split(",") if t.strip()]}
    ranking = rank(host, answers)
    fits = [r for r in ranking if not r["blockers"]]
    report = {"ok": bool(fits), "host": host, "answers": answers,
              "recommended": fits[0]["engine"] if fits else None, "ranking": ranking}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for item in ranking:
            state = "BLOCKED" if item["blockers"] else f"score {item['score']}"
            print(f"{item['engine']}: {state}" + (", installed" if item["installed"] else ""))
            for line in item["blockers"] + item["reasons"]:
                print(f"    - {line}")
        print(f"Recommended: {report['recommended'] or 'none fits; relax targets or OS'}")
    return 0 if fits else 1


if __name__ == "__main__":
    sys.exit(main())
