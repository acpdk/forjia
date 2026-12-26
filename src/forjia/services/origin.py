"""Say beside a file which service made it; the asset list and the store form need it."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from forjia.envelope import BadInput, ForjiaError
from forjia.services import catalog


def record(file: str | Path, service: str, tool: str, usd: float | None, **source) -> str:
    target = Path(f"{file}.service.json")
    target.write_text(json.dumps({
        "service": service, "source": "ai-generated", "ai_tool": tool,
        "date": datetime.now(UTC).date().isoformat(), "spent_usd": usd,
        "terms": catalog.get(service)["terms"], **source}, indent=2) + "\n", encoding="utf-8")
    return str(target)


def free_place(file: str, suffixes: tuple[str, ...]) -> Path:
    """The path to write, checked before paying: its folder exists and it replaces nothing."""
    path = Path(file)
    if path.suffix.lower() not in suffixes:
        raise BadInput(f"--out must be a file ending in {' or '.join(suffixes)}: {file}")
    if path.exists():
        raise BadInput(f"{file} exists; choose another name.")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise BadInput(f"Cannot write in {path.parent}: {exc}") from exc
    return path


def write(path: Path, data: bytes) -> None:
    try:
        path.write_bytes(data)
    except OSError as exc:
        raise ForjiaError(f"It was made and paid, but {path} could not be written: {exc}. Get it "
                          "from the person's account on the site; do not make it again.") from exc
