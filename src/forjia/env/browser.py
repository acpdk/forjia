"""The Chromium that forjia opens browser games in."""

from __future__ import annotations

import os
import re
from pathlib import Path

from forjia.env.system import os_name

CACHES = {"windows": "AppData/Local/ms-playwright", "macos": "Library/Caches/ms-playwright"}
LINUX_CACHE = ".cache/ms-playwright"
BUILD_RE = re.compile(r"chromium(_headless_shell)?-(\d+)$")
NAMES = {"chrome", "chrome.exe", "chromium", "google chrome for testing", "headless_shell",
         "headless_shell.exe", "chrome-headless-shell", "chrome-headless-shell.exe"}
PLACES = ("chrome-*/*", "chrome-*/*.app/Contents/MacOS/*")


def browsers_dir() -> Path:
    """Where Playwright keeps its downloads: PLAYWRIGHT_BROWSERS_PATH, else its default cache."""
    named = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if named and named != "0":  # 0: inside the package, which only that Playwright finds
        return Path(named)
    return Path.home() / CACHES.get(os_name(), LINUX_CACHE)


def downloaded_chromium() -> str | None:
    """The newest Chromium that any version of Playwright downloaded, the full browser first.

    Each version of Playwright looks only for its own build, so a browser of another version is
    there but not found; the newest build runs with any recent one."""
    folder = browsers_dir()
    builds = [(match[1] is None, int(match[2]), path) for path in
              (folder.iterdir() if folder.is_dir() else []) if (match := BUILD_RE.match(path.name))]
    for _, _, build in sorted(builds, reverse=True):
        for place in PLACES:
            for path in sorted(build.glob(place)):
                if path.is_file() and path.name.lower() in NAMES:
                    return str(path)
    return None


def find_chromium() -> str | None:
    """FORJIA_CHROMIUM, else a downloaded one."""
    return os.environ.get("FORJIA_CHROMIUM") or downloaded_chromium()
