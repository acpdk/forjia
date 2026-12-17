"""Write long tool output to a log file so the envelope only carries its path."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from forjia.locations import STATE_DIR_NAME, find_project


def write_log(name: str, text: str) -> str:
    project = find_project()
    fallback = Path(tempfile.gettempdir()) / "forjia"
    folder = project / STATE_DIR_NAME / "logs" if project else fallback
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}.log"
    path.write_text(text, encoding="utf-8", errors="replace")
    return str(path)
