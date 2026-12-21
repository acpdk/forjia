"""`forjia asset check`: dispatch each file to its reader and compare with game.yaml budgets."""

from __future__ import annotations

import wave
from pathlib import Path

from forjia.assets import gltf, hdr, png, probe, wav
from forjia.cache import cached
from forjia.envelope import BadInput, Envelope, ForjiaError, checked
from forjia.project.game_file import load_game_or_empty

READERS = {".gltf": gltf.analyse, ".glb": gltf.analyse, ".png": png.analyse,
           ".hdr": hdr.analyse}
MEDIA_EXTENSIONS = {".ogg", ".mp3", ".flac", ".opus", ".jpg", ".jpeg", ".webp", ".tga",
                    ".exr", ".mp4", ".webm", ".aiff", ".aif"}
SCANNED = set(READERS) | {".wav"} | MEDIA_EXTENSIONS


def analyse_file(path: Path) -> dict:
    suffix = path.suffix.lower()
    if suffix in READERS:
        return cached(f"asset-{suffix[1:]}", path, READERS[suffix])
    if suffix == ".wav":
        try:
            return cached("asset-wav", path, wav.analyse)
        except (wave.Error, EOFError):
            return probe.analyse(path)
    if suffix in MEDIA_EXTENSIONS:
        return probe.analyse(path)
    raise BadInput(f"Unsupported file type: {path.name}",
                   {"supported": sorted(SCANNED)})


def expand_paths(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files += sorted(p for p in path.rglob("*")
                            if p.suffix.lower() in SCANNED and ".forjia" not in p.parts)
        elif path.is_file():
            files.append(path)
        else:
            raise BadInput(f"Not found: {raw}")
    return files


def budget_problems(report: dict, key: str | None, budgets: dict) -> list[str]:
    if not key:
        return []
    if key not in budgets:
        raise BadInput(f"Budget '{key}' is not in game.yaml budgets.", {"budgets": budgets})
    limit = budgets[key]
    if key.startswith("triangles") and report.get("triangles", 0) > limit:
        return [f"{report['triangles']} triangles exceed {key} = {limit}"]
    if key.startswith("texture") and report.get("memory_mb_uncompressed", 0) > limit:
        return [f"{report['memory_mb_uncompressed']} MB exceeds {key} = {limit} MB"]
    return []


def check(paths: list[str], budget: str | None = None, strict: bool = False) -> Envelope:
    files = expand_paths(paths)
    if not files:
        raise BadInput("No supported assets found.", {"supported": sorted(SCANNED)})
    budgets = load_game_or_empty().get("budgets") or {}
    results, problems, warnings = [], [], []
    for path in files:
        try:
            report = analyse_file(path)
        except ForjiaError as exc:
            problems.append(f"{path}: {exc.summary}")
            continue
        report = {"path": str(path), **report}
        problems += [f"{path.name}: {p}" for p in budget_problems(report, budget, budgets)]
        file_warnings = [f"{path.name}: {w}" for w in report.get("warnings", [])]
        (problems if strict else warnings).extend(file_warnings)
        results.append(report)
    return checked(problems, f"{len(results)} asset(s) checked, no problems.",
                   f"{len(problems)} problem(s) in {len(files)} asset(s).",
                   {"assets": results}, warnings)
