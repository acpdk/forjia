"""Where the skills to install come from: a checkout, or the copy bundled in the package."""

from __future__ import annotations

import shutil
from pathlib import Path

from forjia.envelope import BadInput
from forjia.locations import BUNDLE_DIR, REPO_POINTER, find_repo, forjia_home

MANAGED_SKILLS = "skills"


def resolve(source: str | None, dry_run: bool) -> tuple[Path, Path | None]:
    """Return (skills folder to link from, checkout root or None)."""
    if source:
        root = Path(source).expanduser().resolve()
        if (root / "skills").is_dir():
            return root / "skills", root
        if root.is_dir():
            return root, None
        raise BadInput(f"--source {source} is not a folder.")
    repo = find_repo()
    if repo:
        return repo / "skills", repo
    bundled = BUNDLE_DIR / "skills"
    if not bundled.is_dir():
        raise BadInput("No skills found: run from a forjia checkout or pass --source.")
    return _stable_copy(bundled, dry_run), None


def _stable_copy(bundled: Path, dry_run: bool) -> Path:
    """Copy the bundled skills to ~/.forjia/skills so links survive package upgrades."""
    target = forjia_home() / MANAGED_SKILLS
    if dry_run:
        # Nothing is copied in a dry run; report from the bundle so the counts are real.
        return bundled
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(bundled, target)
    return target


def remember_repo(repo: Path, dry_run: bool) -> None:
    if dry_run:
        return
    pointer = forjia_home() / REPO_POINTER
    pointer.parent.mkdir(parents=True, exist_ok=True)
    pointer.write_text(str(repo) + "\n", encoding="utf-8")
