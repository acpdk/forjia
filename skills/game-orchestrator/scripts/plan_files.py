"""Read and write the files of a run: whole or not at all, so an interrupted run resumes."""

from __future__ import annotations

import datetime
import json
import os
import tempfile
from pathlib import Path

from plan_schedule import InputError

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "plan-template.json"
MAX_BYTES = 5_000_000  # a plan for a large game is a few hundred kilobytes


def read_json(path: Path, what: str):
    if not path.is_file():
        raise InputError(f"{what} not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path.name}: larger than {MAX_BYTES // 1_000_000} MB; not a {what}")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:
        raise InputError(f"cannot read {path} as UTF-8 JSON: {exc}") from exc


def write_atomic(path: Path, text: str) -> None:
    """Write through a temporary file and rename, so a crash never leaves half a plan."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        mask = os.umask(0)
        os.umask(mask)
        os.chmod(temp, 0o666 & ~mask)  # mkstemp makes 0600; keep the user's usual permissions
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


def save_plan(path: Path, plan: dict) -> None:
    write_atomic(path, json.dumps(plan, indent=2, ensure_ascii=False) + "\n")


def now() -> str:
    utc = datetime.timezone.utc  # noqa: UP017 - skill scripts support Python 3.10
    return datetime.datetime.now(utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def text(value) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def project_root(plan_path: Path, root: str | None) -> Path:
    """The game project: --root, else the folder that holds the plan's .forjia/."""
    if root:
        return Path(root).resolve()
    folder = plan_path.resolve().parent
    return folder.parent if folder.name == ".forjia" else folder
