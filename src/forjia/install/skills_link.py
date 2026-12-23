"""Link or copy one skill folder into an agent's skills folder, never replacing foreign folders."""

from __future__ import annotations

import hashlib
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from forjia.env.system import os_name

SKILL_FILE = "SKILL.md"
CACHE_DIR = "__pycache__"  # Python writes it beside a skill's scripts when one runs
CACHES = shutil.ignore_patterns(CACHE_DIR)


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
        shutil.copytree(source, dest, ignore=CACHES)
        return LinkResult("copied", dest, "copy")
    try:
        os.symlink(source, dest, target_is_directory=True)
    except OSError as exc:
        shutil.copytree(source, dest, ignore=CACHES)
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
    if not (dest.is_symlink() or (dest.is_dir() and (dest / SKILL_FILE).is_file())):
        return LinkResult("skipped", dest, "copy" if copy else "symlink",
                          f"{dest} is no longer a skill folder; left untouched.")
    if not dry_run:
        remove(dest)
        result = place(source, dest, copy, owned=False, dry_run=False)
        return LinkResult("refreshed", dest, result.mode, result.warning)
    return LinkResult("refreshed", dest, "copy" if copy else "symlink")


def tree_hash(folder: Path, caches: bool = False) -> str:
    """SHA-256 over every entry's relative path and content, in sorted order: file bytes,
    symlink targets and empty folders all count, so any edit changes the hash. Python's cache
    folders are left out: running a skill's script is not an edit. `caches` counts them, as
    older manifests did."""
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*")):
        if not caches and CACHE_DIR in path.relative_to(folder).parts:
            continue
        name = path.relative_to(folder).as_posix().encode("utf-8")
        if path.is_symlink():
            digest.update(b"L" + name + b"\0" + os.readlink(path).encode("utf-8") + b"\0")
        elif path.is_file():
            digest.update(b"F" + name + b"\0" + hashlib.sha256(path.read_bytes()).digest())
        elif path.is_dir():
            digest.update(b"D" + name + b"\0")
    return digest.hexdigest()


def edited_copy(dest: Path, entry: dict) -> bool:
    """True when dest is a copied folder whose files differ from what forjia copied.

    The manifest records `hash` for copies since 0.2; older entries are compared with their
    source folder, and a missing source counts as edited so nothing is lost.
    """
    if dest.is_symlink() or not dest.is_dir():
        return False
    expected = entry.get("hash")
    if expected is None:
        source = Path(entry.get("source", ""))
        if not source.is_dir():
            return True
        expected = tree_hash(source)
    return expected not in (tree_hash(dest), tree_hash(dest, caches=True))


def remove(dest: Path) -> None:
    """Remove a skill forjia placed: a symlink, or a copied folder holding a SKILL.md."""
    if dest.is_symlink():
        dest.unlink()
    elif dest.is_dir() and (dest / SKILL_FILE).is_file():
        shutil.rmtree(dest)
