#!/usr/bin/env python3
"""Check a build folder before it is uploaded: launcher present, nothing that must not ship,
size against a budget, and a manifest of every file with its SHA-256.

Usage:
  python ship_check.py BUILD_DIR --platform windows|linux|macos|web|android
                       [--budget-mb 2000] [--manifest OUT.json] [--json]

Fails on: no launcher for the platform (Windows .exe, Linux executable or .x86_64, macOS .app,
web index.html with .wasm or .js, Android .apk or .aab); files that must not ship (source art
such as .blend .psd .kra .xcf .ptex .aup3 .mmp .ase, version control folders, .env and key
files, editor caches); a total size over --budget-mb. Warns on debug symbols (.pdb, .dSYM,
.debug), logs and very large single files; for web builds, also on itch.io's HTML5 limits
(more than 1,000 files, over 500 MB extracted, a file over 200 MB, a path over 240 chars).
The manifest lists path, bytes and SHA-256 so the uploaded build can be compared with what was
tested. Exit codes: 0 pass, 1 problems, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SOURCE_SUFFIXES = {".blend", ".blend1", ".psd", ".kra", ".xcf", ".ptex", ".aup3", ".mmp",
                   ".mmpz", ".ase", ".aseprite", ".spp", ".arm", ".max", ".ma", ".mb", ".ztl"}
SECRET_NAMES = {".env", "credentials.json", "id_rsa", "id_ed25519", "service-account.json"}
SECRET_SUFFIXES = {".pem", ".key", ".p12", ".keystore", ".jks", ".pfx"}
FORBIDDEN_DIRS = {".git", ".svn", ".hg", ".godot", ".import", "Library", "Intermediate",
                  "Saved", "DerivedDataCache", "__pycache__", ".forjia"}
DEBUG_SUFFIXES = {".pdb", ".debug", ".dsym", ".ilk", ".map"}
LOG_SUFFIXES = {".log"}
LARGE_FILE_MB = 1024
# itch.io HTML5 zip limits: https://itch.io/docs/creators/html5
WEB_MAX_FILES, WEB_MAX_TOTAL_MB, WEB_MAX_FILE_MB, WEB_MAX_PATH = 1000, 500, 200, 240
MB = 1024 ** 2


def launcher_problem(root: Path, platform: str, files: list[Path]) -> str | None:
    names = {p.name.lower() for p in files}
    suffixes = {p.suffix.lower() for p in files}
    if platform == "windows" and ".exe" not in suffixes:
        return "no .exe found"
    if platform == "linux" and not any(
            p.suffix.lower() in (".x86_64", ".arm64", ".x86_32")
            or (p.suffix == "" and os.access(p, os.X_OK) and p.stat().st_mode & stat.S_IXUSR)
            for p in files):
        return "no Linux executable (.x86_64 or an executable file) found"
    if platform == "macos" and not any(p.suffix.lower() == ".app" for p in root.rglob("*.app")) \
            and not any(s in suffixes for s in (".dmg", ".zip")):
        return "no .app bundle (or .dmg/.zip containing one) found"
    if platform == "web" and ("index.html" not in names or not suffixes & {".wasm", ".js"}):
        return "web build needs index.html plus .wasm/.js files"
    if platform == "android" and not suffixes & {".apk", ".aab"}:
        return "no .apk or .aab found"
    return None


def classify(path: Path, root: Path) -> tuple[str | None, str | None]:
    """(problem, warning) for one file."""
    rel = path.relative_to(root)
    parts = set(rel.parts[:-1])
    suffix = path.suffix.lower()
    if parts & FORBIDDEN_DIRS:
        return f"{rel}: inside {sorted(parts & FORBIDDEN_DIRS)[0]}/ (editor or VCS data)", None
    if suffix in SOURCE_SUFFIXES:
        return f"{rel}: source art file must not ship", None
    if path.name.lower() in SECRET_NAMES or suffix in SECRET_SUFFIXES:
        return f"{rel}: looks like a secret or signing key", None
    if suffix in DEBUG_SUFFIXES or ".dsym" in {p.lower()[-5:] for p in rel.parts}:
        return None, f"{rel}: debug symbols (keep them, but upload them separately)"
    if suffix in LOG_SUFFIXES:
        return None, f"{rel}: log file in the build"
    if path.stat().st_size > LARGE_FILE_MB * MB:
        return None, f"{rel}: larger than {LARGE_FILE_MB} MB (some stores and patchers limit files)"
    return None, None


def web_limit_warnings(files: list[Path], base: Path, total_mb: float) -> list[str]:
    """itch.io HTML5 limits (other web hosts differ); warnings because limits can be lifted."""
    out = []
    if len(files) > WEB_MAX_FILES:
        out.append(f"{len(files)} files; itch.io HTML5 allows {WEB_MAX_FILES}")
    if total_mb > WEB_MAX_TOTAL_MB:
        out.append(f"{total_mb} MB extracted; itch.io HTML5 allows {WEB_MAX_TOTAL_MB} MB")
    for path in files:
        rel = str(path.relative_to(base))
        if path.stat().st_size > WEB_MAX_FILE_MB * MB:
            out.append(f"{rel}: over {WEB_MAX_FILE_MB} MB (itch.io HTML5 per-file limit)")
        if len(rel) > WEB_MAX_PATH:
            out.append(f"{rel[:40]}...: path over {WEB_MAX_PATH} characters (itch.io HTML5)")
    return out


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build")
    parser.add_argument("--platform", required=True,
                        choices=("windows", "linux", "macos", "web", "android"))
    parser.add_argument("--budget-mb", type=float, help="fail above this total size")
    parser.add_argument("--manifest", help="write the file manifest JSON here")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.build)
    if not root.exists():
        print(f"Not found: {root}", file=sys.stderr)
        return 2
    files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
    base = root.parent if root.is_file() else root
    problems, warnings = [], []
    missing = launcher_problem(base, args.platform, files)
    if missing:
        problems.append(missing)
    for path in files:
        problem, warning = classify(path, base)
        problems += [problem] if problem else []
        warnings += [warning] if warning else []
    total = sum(p.stat().st_size for p in files)
    total_mb = round(total / MB, 1)
    if args.platform == "web":
        warnings += web_limit_warnings(files, base, total_mb)
    if args.budget_mb is not None and total_mb > args.budget_mb:
        problems.append(f"build is {total_mb} MB, budget {args.budget_mb:g} MB")
    largest = sorted(files, key=lambda p: p.stat().st_size, reverse=True)[:10]
    if args.manifest:
        manifest = [{"path": str(p.relative_to(base)), "bytes": p.stat().st_size,
                     "sha256": sha256(p)} for p in files]
        Path(args.manifest).write_text(json.dumps({"platform": args.platform,
                                                   "total_bytes": total, "files": manifest},
                                                  indent=2), encoding="utf-8")
    result = {"ok": not problems, "platform": args.platform, "files": len(files),
              "total_mb": total_mb,
              "largest": [{"path": str(p.relative_to(base)),
                           "mb": round(p.stat().st_size / MB, 1)} for p in largest],
              "problems": problems, "warnings": warnings, "manifest": args.manifest}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(("PASS" if not problems else "FAIL") + f" {len(files)} files, {total_mb} MB")
        for line in problems + [f"(warning) {w}" for w in warnings]:
            print(f"- {line}")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
