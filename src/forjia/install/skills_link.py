"""Link or copy one skill folder into an agent's skills folder, never replacing foreign folders."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from forjia.env.system import os_name

SKILL_FILE = "SKILL.md"


@dataclass
class LinkResult:
    action: str          # linked | copied | present | refreshed | skipped
    path: Path
    mode: str            # symlink | copy
    warning: str | None = None


def skill_folders(source: Path) -> list[Path]:
    return sorted(p for p in source.iterdir() if (p / SKILL_FILE).is_file())


def points_to(link: Path, target: Path) -> bool:
    try:
        return link.resolve() == target.resolve()
    except OSError:
        return False


def place(source: Path, dest: Path, copy: bool, owned: bool, dry_run: bool) -> LinkResult:
    """Put source at dest. `owned` means the manifest says forjia created dest earlier."""
    mode = "copy" if copy else "symlink"
    if dest.is_symlink() or dest.exists():
        return _existing(source, dest, copy, owned, dry_run)
    if dry_run:
        return LinkResult("linked" if not copy else "copied", dest, mode)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if copy:
        shutil.copytree(source, dest)
        return LinkResult("copied", dest, "copy")
    try:
        os.symlink(source, dest, target_is_directory=True)
    except OSError as exc:
        shutil.copytree(source, dest)
        note = "" if os_name() == "windows" else f" ({exc})"
        return LinkResult("copied", dest, "copy",
                          f"Symlinks are not available here{note}; copied {dest.name} instead. "
                          "Re-run `forjia install` after updating to refresh the copy.")
    return LinkResult("linked", dest, "symlink")


def _existing(source: Path, dest: Path, copy: bool, owned: bool, dry_run: bool) -> LinkResult:
    if dest.is_symlink() and points_to(dest, source) and not copy:
        return LinkResult("present", dest, "symlink")
    if not owned:
        return LinkResult("skipped", dest, "copy" if copy else "symlink",
                          f"{dest} already exists and was not installed by forjia; left untouched.")
    if not dry_run:
        remove(dest)
        result = place(source, dest, copy, owned=False, dry_run=False)
        return LinkResult("refreshed", dest, result.mode, result.warning)
    return LinkResult("refreshed", dest, "copy" if copy else "symlink")


def remove(dest: Path) -> None:
    """Remove a skill forjia placed: a symlink, or a copied folder holding a SKILL.md."""
    if dest.is_symlink():
        dest.unlink()
    elif dest.is_dir() and (dest / SKILL_FILE).is_file():
        shutil.rmtree(dest)
