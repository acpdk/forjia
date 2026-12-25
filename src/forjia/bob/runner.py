"""Build a model from a Bob script and turn Bob's report into the forjia envelope.

Bob (https://github.com/bndrwe/bob) reports leaks and near misses but still exits 0, and writes
some looks a game engine cannot show. This wrapper fails the first and says the second.
"""

from __future__ import annotations

import json
from pathlib import Path

from forjia.assets import gltf
from forjia.env.tools import require
from forjia.envelope import BadInput, Envelope, checked, failed
from forjia.proc import run

DEFAULT_TIMEOUT_S = 300
SUFFIXES = (".glb", ".fbx")
MISSING_PICTURES = ("bob_texture", "bob_rough_tex", "bob_bump_tex", "bob_normal_tex")


def bob_command(script: Path, out: Path, sets: list[str], last_only: bool,
                dry_run: bool) -> list[str]:
    fbx = out.suffix.lower() == ".fbx"
    program = require("bob-fbx" if fbx else "bob", "build models from Bob scripts")
    command = [program, "eval", "--json", "--strict"]
    if not last_only:
        command.append("--scene")
    for value in sets:
        command += ["--set", value]
    if not dry_run:
        command += ["--out", str(out)]
    return [*command, str(script)]


def parse_report(output: str) -> dict | None:
    """Bob's JSON line, wherever it stands in the output."""
    for line in output.splitlines():
        if line.startswith("{"):
            try:
                report = json.loads(line)
            except ValueError:
                continue
            if isinstance(report, dict) and "ok" in report:
                return report
    return None


def leaks(parts: dict) -> list[str]:
    return [f"{name}: not a closed solid (open or wrong at {part.get('open_at', 'unknown')})"
            for name, part in parts.items() if not part.get("watertight", True)]


def material_findings(path: Path) -> tuple[list[str], list[str]]:
    """Problems and warnings about looks that are in Bob's render but not in the .glb."""
    problems, warnings = [], []
    for material in gltf.read_document(path).get("materials", []):
        extras, name = material.get("extras") or {}, material.get("name", "?")
        lost = [str(extras[key]) for key in MISSING_PICTURES if extras.get(key)]
        if lost:
            problems.append(f"material {name}: {', '.join(lost)} is not in the file (picture "
                            "not found, or the part has no unwrap())")
        if extras.get("bob_shader"):
            warnings.append(f"material {name}: the {extras['bob_shader']} pattern exists only in "
                            "Bob's render; an engine shows one flat colour")
    return problems, warnings


def build(script: str, out: str, sets: list[str] | None = None, last_only: bool = False,
          allow_open: bool = False, timeout: float = DEFAULT_TIMEOUT_S,
          dry_run: bool = False) -> Envelope:
    source, target = Path(script), Path(out)
    if not source.is_file():
        raise BadInput(f"Bob script not found: {script}")
    if target.suffix.lower() not in SUFFIXES:
        raise BadInput(f"--out must end in {' or '.join(SUFFIXES)}: {out}")
    command = bob_command(source, target, sets or [], last_only, dry_run)
    if not dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
    result = run(command, timeout=timeout)
    if result.timed_out:
        return failed(f"Bob timed out after {timeout} s building {source.name}.")
    report = parse_report(result.stdout)
    if report is None:
        return failed(f"Bob gave no report for {source.name} (exit {result.returncode}).",
                      {"tail": result.output[-1500:]})
    if not report["ok"] or not result.ok:
        return failed(f"{source.name}: {report.get('error', 'Bob reported a failure')}")
    parts = report.get("parts", {})
    open_parts = leaks(parts)
    problems = [] if allow_open else open_parts
    warnings = [*report.get("warnings", []), *(open_parts if allow_open else [])]
    if not dry_run and target.suffix.lower() == ".glb":
        lost, flat = material_findings(target)
        problems, warnings = problems + lost, warnings + flat
    verb = "would build" if dry_run else "built"
    return checked(problems, f"{source.name} {verb} {len(parts)} part(s) as {target.name}.",
                   f"{source.name}: {len(problems)} problem(s) in the model.",
                   {"out": None if dry_run else str(target), "parts": parts,
                    "log": report.get("log", [])}, warnings,
                   next=None if dry_run else f"forjia review mesh {target}"
                   if target.suffix.lower() == ".glb" else None)
