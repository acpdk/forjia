#!/usr/bin/env python3
"""Check a folder of mods: manifests, versions, dependencies, load order, conflicts, code.

    mod_check.py MODS_DIR --game-version 1.4.0 [--allow-native] [--json]

Each mod is a sub-folder with `mod.json`: `id`, `name`, `version` (semantic version),
`game_version` (a range such as ">=1.2.0, <2.0.0" or "^1.2"), optional `dependencies`
({id: range}), `load_after` (ids) and `files` (paths the mod adds or overrides, relative to the
game's data root). Ranges are comma-separated comparisons: >=, >, <=, <, ==, ^ (same major
version and at least the given one; for 0.x the same minor).

The check fails when: a manifest is missing or invalid; two mods share an id; a mod does not
support the game version; a dependency is missing or its version is out of range; dependencies
and load_after form a cycle; a mod folder holds native code (.dll, .so, .dylib, .exe) and
--allow-native is not given. Warning: two mods override the same file and neither loads after
the other (the result depends on the player's order). Prints the resolved load order.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
TERM_RE = re.compile(r"^(>=|<=|==|>|<|\^)?\s*(\d+)(?:\.(\d+))?(?:\.(\d+))?$")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
NATIVE = {".dll", ".so", ".dylib", ".exe"}


class InputError(Exception):
    pass


def version(text: str) -> tuple[int, int, int] | None:
    match = SEMVER_RE.match(text.strip()) if isinstance(text, str) else None
    return tuple(int(g) for g in match.groups()[:3]) if match else None


def satisfies(ver: tuple[int, int, int], spec: str) -> bool:
    for term in (t.strip() for t in spec.split(",") if t.strip()):
        match = TERM_RE.match(term)
        if not match:
            raise ValueError(term)
        op = match.group(1) or "=="
        want = tuple(int(g or 0) for g in match.groups()[1:])
        if op == "^":
            same = ver[0] == want[0] if want[0] else ver[:2] == want[:2]
            if not (same and ver >= want):
                return False
        elif not {">=": ver >= want, "<=": ver <= want, ">": ver > want, "<": ver < want,
                  "==": ver == want}[op]:
            return False
    return True


def read_mods(root: Path) -> tuple[dict, list[str]]:
    if not root.is_dir():
        raise InputError(f"Mods folder not found: {root}")
    mods, problems = {}, []
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        manifest = folder / "mod.json"
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except FileNotFoundError:
            problems.append(f"{folder.name}: no mod.json")
            continue
        except json.JSONDecodeError as exc:
            problems.append(f"{folder.name}: mod.json is not valid JSON ({exc.msg})")
            continue
        mod_id = data.get("id") if isinstance(data, dict) else None
        if not isinstance(mod_id, str) or not ID_RE.match(mod_id):
            problems.append(f"{folder.name}: id must be lowercase letters, digits, . _ -")
            continue
        if mod_id in mods:
            problems.append(f"{mod_id}: two mods share this id")
            continue
        if not version(data.get("version", "")):
            problems.append(f"{mod_id}: version must be semantic (1.2.3)")
            continue
        data["_folder"] = folder
        mods[mod_id] = data
    return mods, problems


def load_order(mods: dict) -> tuple[list[str], list[str]]:
    edges = {m: set(mods[m].get("dependencies", {})) | set(mods[m].get("load_after", []))
             for m in mods}
    edges = {m: {d for d in deps if d in mods} for m, deps in edges.items()}
    order, state, problems = [], {}, []

    def visit(node, path):
        if state.get(node) == "done":
            return
        if state.get(node) == "active":
            problems.append(f"load order cycle: {' -> '.join([*path, node])}")
            return
        state[node] = "active"
        for dep in sorted(edges[node]):
            visit(dep, [*path, node])
        state[node] = "done"
        order.append(node)

    for mod_id in sorted(mods):
        visit(mod_id, [])
    return order, problems


def check(mods: dict, game: tuple[int, int, int], allow_native: bool):
    problems, warnings = [], []
    for mod_id, mod in mods.items():
        try:
            if not satisfies(game, str(mod.get("game_version", ""))):
                problems.append(f"{mod_id}: does not support game {'.'.join(map(str, game))} "
                                f"(needs {mod.get('game_version')})")
            for dep, spec in (mod.get("dependencies") or {}).items():
                if dep not in mods:
                    problems.append(f"{mod_id}: needs missing mod {dep}")
                elif not satisfies(version(mods[dep]["version"]), str(spec)):
                    problems.append(f"{mod_id}: needs {dep} {spec}, found "
                                    f"{mods[dep]['version']}")
        except ValueError as exc:
            problems.append(f"{mod_id}: bad version range term {exc}")
        if not allow_native:
            native = [p.name for p in mod["_folder"].rglob("*") if p.suffix.lower() in NATIVE]
            if native:
                problems.append(f"{mod_id}: native code not allowed ({', '.join(native[:3])})")
    order, cycle_problems = load_order(mods)
    problems += cycle_problems
    position = {m: i for i, m in enumerate(order)}
    owners: dict[str, list[str]] = {}
    for mod_id in order:
        for path in mods[mod_id].get("files", []):
            owners.setdefault(str(path), []).append(mod_id)
    after = {m: set(mods[m].get("dependencies", {})) | set(mods[m].get("load_after", []))
             for m in mods}
    for path, ids in sorted(owners.items()):
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                if a not in after[b] and b not in after[a]:
                    winner = max((a, b), key=position.get)
                    warnings.append(f"{a} and {b} both change {path}; {winner} wins by id "
                                    "order only")
    return {"load_order": order, "mods": len(mods)}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a folder of mods.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("mods", help="folder holding one sub-folder per mod")
    parser.add_argument("--game-version", required=True)
    parser.add_argument("--allow-native", action="store_true",
                        help="full code mods were chosen; native libraries are allowed")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        game = version(args.game_version)
        if not game:
            raise InputError("--game-version must be semantic (1.2.3)")
        mods, read_problems = read_mods(Path(args.mods))
        data, problems, warnings = check(mods, game, args.allow_native)
        problems = read_problems + problems
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"{data['mods']} mod(s) load in order." if ok
                   else f"{len(problems)} mod problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        if data.get("load_order"):
            print("  load order: " + " -> ".join(data["load_order"]))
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
