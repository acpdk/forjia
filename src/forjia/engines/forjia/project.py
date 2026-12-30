"""Start a project: the engine's own `games/starter`, asking for the engine at one commit."""

from __future__ import annotations

import json
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from forjia.engines.forjia.game import BUILD_TIMEOUT_S, cargo
from forjia.envelope import BadInput, ForjiaError
from forjia.proc import run
from forjia.setup.repo_files import compose, templates

ENGINE_URL = "https://github.com/acpdk/forjia-engine"
# The version these operations are tested with. A new one goes here after its tests pass.
ENGINE_VERSION = "0.1.0"
ENGINE_COMMIT = "45fca089ab0b7ca60448969f3c673a3bcc907d9b"
CRATES = ("forja-cli", "forja-core", "forja-schema")
STARTER = "games/starter"
# Copied so that every game is compiled and checked as the engine is.
SHARED_FILES = ("rust-toolchain.toml", "clippy.toml", "Cargo.lock")

MANIFEST = """\
[package]
name = "{name}"
version = "0.1.0"
edition = "2024"
publish = false

[lib]
name = "rules"

# All the crates of the engine come from the same place. To change the engine, change it in each.
[dependencies]
{engine}
serde = {{ version = "1", features = ["derive"] }}

# Rules that depend on the computer do not play the same twice (clippy.toml says which).
[lints.clippy]
disallowed_methods = "deny"
disallowed_types = "deny"

[profile.dev]
debug = "line-tables-only"

[profile.dev.package."*"]
opt-level = 3
debug = false

[profile.dev.build-override]
opt-level = 0

# An overflow stops the game in both builds, so they never play differently.
[profile.release]
lto = "fat"
codegen-units = 1
strip = "symbols"
overflow-checks = true
"""


@dataclass(frozen=True)
class EngineSource:
    """Where the crates of the engine come from: a commit, or a folder to develop the engine."""

    commit: str | None = None
    folder: Path | None = None

    def dependency(self, crate: str) -> str:
        if self.folder:
            folder = json.dumps((self.folder / "crates" / crate).as_posix())
            return f"{crate} = {{ path = {folder} }}"
        return f'{crate} = {{ git = "{ENGINE_URL}", rev = "{self.commit}" }}'

    def __str__(self) -> str:
        return str(self.folder or f"commit {(self.commit or '')[:12]}")


def engine_source(version: str | None) -> EngineSource:
    if not version or version == ENGINE_VERSION:
        return EngineSource(commit=ENGINE_COMMIT)
    if re.fullmatch(r"[0-9a-f]{40}", version):
        return EngineSource(commit=version)
    folder = Path(version).expanduser()
    if (folder / "crates" / "forja-cli").is_dir():
        return EngineSource(folder=folder.resolve())
    raise BadInput(f"--version {version!r}: use {ENGINE_VERSION}, the 40 letters of a commit of "
                   f"{ENGINE_URL}, or the folder of a copy of it.")


def guide(dependency: dict) -> str:
    """The manual of the version that a game uses: its scenes, rules, sounds and limits."""
    if dependency.get("path"):
        return str(Path(dependency["path"]).parents[1] / "README.md")
    return f"{ENGINE_URL}/blob/{dependency.get('rev') or 'main'}/README.md"


def engine_of(manifest: dict) -> Path:
    """The folder with the engine that a game uses."""
    dependency = manifest["dependencies"]["forja-cli"]
    if isinstance(dependency, dict) and dependency.get("path"):
        return Path(dependency["path"]).parents[1]
    if isinstance(dependency, dict) and dependency.get("rev"):
        return fetch(EngineSource(commit=dependency["rev"]))
    raise BadInput("Cargo.toml does not name a commit of the engine (rev) for forja-cli.")


def crate_name(name: str) -> str:
    """Cargo refuses a name that starts with a digit or is a word of Rust or one of the engine's."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "game"
    taken = slug in ("test", "core", "std", "rules", "serde") or slug.startswith("forja-")
    return f"game-{slug}" if slug[0].isdigit() or taken else slug


def fetch(source: EngineSource) -> Path:
    """The folder with the engine's files; Cargo downloads and keeps them."""
    if source.folder:
        return source.folder
    with tempfile.TemporaryDirectory(prefix="forjia-") as temporary:
        folder = Path(temporary)
        (folder / "src").mkdir()
        (folder / "src" / "lib.rs").touch()
        (folder / "Cargo.toml").write_text(
            '[package]\nname = "fetch"\nedition = "2024"\n\n[dependencies]\n'
            + source.dependency("forja-cli") + "\n", encoding="utf-8")
        result = run([cargo("download ForjIA Engine"), "metadata", "--format-version=1"],
                     timeout=BUILD_TIMEOUT_S, cwd=folder)
    if not result.ok:
        raise ForjiaError(f"ForjIA Engine ({source}) could not be downloaded.",
                          {"output": result.stderr.strip()[-2000:]})
    packages = json.loads(result.stdout)["packages"]
    manifest = next(p["manifest_path"] for p in packages if p["name"] == "forja-cli")
    return Path(manifest).parents[2]


def write_project(target: Path, name: str, source: EngineSource, engine: Path) -> list[str]:
    """Write a new project and return the files that were already there, which are kept."""
    starter = engine / STARTER
    if not starter.is_dir():
        raise BadInput(f"ForjIA Engine ({source}) has no {STARTER}: use a newer version.")
    dependencies = "\n".join(source.dependency(crate) for crate in CRATES)
    texts = {"Cargo.toml": MANIFEST.format(name=crate_name(name), engine=dependencies),
             ".gitignore": compose(templates("gitignore", "forjia")),
             ".gitattributes": compose(templates("gitattributes", "forjia"))}
    copies = {path.relative_to(starter).as_posix(): path for path in starter.rglob("*")
              if path.is_file() and path.name != "Cargo.toml"}
    copies |= {shared: engine / shared for shared in SHARED_FILES}
    kept = [relative for relative in (*texts, *copies) if (target / relative).exists()]
    for relative in (*texts, *copies):
        out = target / relative
        if relative in kept:
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        if relative in texts:
            out.write_text(texts[relative], encoding="utf-8")
        else:
            shutil.copyfile(copies[relative], out)
    return kept
