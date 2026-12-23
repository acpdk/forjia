"""`forjia cache run`: skip a check whose inputs and command have not changed since it passed.

The key is the command plus the content hash of every input file and of every script the
command names, so an updated check runs again. A passing run stores its
exit code and output under `.forjia/cache/runs/<tag>.json`; the next call with the same key
returns the stored result without running anything (`data.cached: true`). A failing run is
never stored, so a failure is always re-checked. --force runs anyway. CLI only: it runs a
command, so the MCP server does not expose it.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

from forjia.cache import file_hash
from forjia.envelope import BadInput, Envelope, failed, ok
from forjia.lean.projmap import SKIP_DIRS
from forjia.locations import STATE_DIR_NAME, cache_dir
from forjia.proc import run

TAG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
SCRIPT_EXT = {".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".ps1", ".bat", ".cmd", ".gd"}
TAIL_CHARS = 2000
DEFAULT_TIMEOUT_S = 1800


def input_files(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_file():
            found.append(path)
        elif path.is_dir():
            for folder, dirs, files in os.walk(path):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                found += [Path(folder) / f for f in sorted(files)]
        else:
            raise BadInput(f"Input not found: {raw}.", {"missing": raw})
    return found


def run_key(command: list[str], files: list[Path]) -> str:
    digest = hashlib.sha256("\0".join(command).encode())
    files = [*files, *(Path(part) for part in command[1:] if _is_script(part))]
    for path in sorted(files, key=lambda p: p.as_posix()):
        digest.update(f"\n{path.as_posix()}={file_hash(path)}".encode())
    return digest.hexdigest()


def _is_script(part: str) -> bool:
    try:
        return Path(part).suffix.lower() in SCRIPT_EXT and Path(part).is_file()
    except (OSError, ValueError):  # a long text argument is no path
        return False


def _stored(store: Path) -> dict:
    """The last pass of a tag; a damaged file counts as no pass."""
    try:
        value = json.loads(store.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _envelope_of(stdout: str) -> dict | None:
    try:
        value = json.loads(stdout)
    except ValueError:
        return None
    return value if isinstance(value, dict) and {"ok", "summary"} <= set(value) else None


def cached_run(tag: str, inputs: list[str], command: list[str], force: bool = False,
               timeout: float = DEFAULT_TIMEOUT_S, dry_run: bool = False) -> Envelope:
    if not TAG_RE.match(tag):
        raise BadInput("The tag must be letters, digits, '.', '_' or '-' (up to 64).")
    if not command:
        raise BadInput("Give the command after --, e.g. forjia cache run mesh --input art -- "
                       "forjia asset check art --strict")
    if not inputs:
        raise BadInput("Give at least one --input file or folder the check depends on.")
    files = input_files(inputs)
    key = run_key(command, files)
    store = cache_dir() / "runs" / f"{tag}.json"
    stored = _stored(store)
    if stored.get("key") == key and not force:
        return ok(f"Skipped '{tag}': its {len(files)} inputs and command are unchanged since it "
                  f"passed at {stored.get('time')}.",
                  {"cached": True, "tag": tag, "inputs": len(files),
                   "result": stored.get("envelope") or stored.get("tail")},
                  next=f"Add --force to run '{tag}' anyway.")
    if dry_run:
        return ok(f"Would run '{tag}': inputs or command changed.",
                  {"cached": False, "tag": tag, "inputs": len(files), "command": command,
                   "dry_run": True})
    result = run(command, timeout=timeout)
    envelope = _envelope_of(result.stdout)
    data = {"cached": False, "tag": tag, "inputs": len(files), "exit_code": result.returncode,
            "result": envelope or (result.output[-TAIL_CHARS:])}
    if not result.ok:
        what = "timed out" if result.timed_out else f"exited {result.returncode}"
        summary = envelope["summary"] if envelope else f"'{tag}' {what}."
        return failed(summary, data, next="Fix the cause; failures are never cached.")
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps({"key": key, "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                 "envelope": envelope, "tail": result.output[-TAIL_CHARS:]}),
                     encoding="utf-8")
    return ok(envelope["summary"] if envelope else f"'{tag}' passed; cached until its inputs "
              "change.", data)


def status() -> Envelope:
    folder = cache_dir() / "runs"
    entries = []
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        stored = _stored(path)
        if stored:
            entries.append({"tag": path.stem, "passed_at": stored.get("time")})
    return ok(f"{len(entries)} cached checks in {STATE_DIR_NAME}/cache/runs.",
              {"checks": entries})
