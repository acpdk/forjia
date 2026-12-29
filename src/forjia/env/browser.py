"""The Chromium that forjia opens browser games in."""

from __future__ import annotations

import os
import re
from pathlib import Path

from forjia.env.system import os_name
from forjia.proc import which

CACHES = {"windows": "AppData/Local/ms-playwright", "macos": "Library/Caches/ms-playwright"}
LINUX_CACHE = ".cache/ms-playwright"
BUILD_RE = re.compile(r"chromium(_headless_shell)?-(\d+)$")
NAMES = {"chrome", "chrome.exe", "chromium", "google chrome for testing", "headless_shell",
         "headless_shell.exe", "chrome-headless-shell", "chrome-headless-shell.exe"}
# Browsers a person installs, by their usual place; Edge comes with Windows.
INSTALLED = {
    "windows": ("{programfiles}/Google/Chrome/Application/chrome.exe",
                "{localappdata}/Google/Chrome/Application/chrome.exe",
                "{programfiles86}/Microsoft/Edge/Application/msedge.exe",
                "{programfiles}/Microsoft/Edge/Application/msedge.exe"),
    "macos": ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
}
COMMANDS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
            "microsoft-edge")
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


def installed_browser() -> str | None:
    """The person's Chrome, Chromium or Edge."""
    folders = {"programfiles": os.environ.get("PROGRAMFILES", "C:/Program Files"),
               "programfiles86": os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)"),
               "localappdata": os.environ.get("LOCALAPPDATA", "")}
    for place in INSTALLED.get(os_name(), ()):
        path = Path(place.format(**folders))
        if path.is_file():
            return str(path)
    return which(*COMMANDS)


def find_browser() -> str | None:
    """FORJIA_CHROMIUM, else the browser of the person, whose card support is the one players have,
    else a downloaded one."""
    return os.environ.get("FORJIA_CHROMIUM") or installed_browser() or downloaded_chromium()
