"""Pack a game for a browser with the engine's own script, and open the package once."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import tomllib
from pathlib import Path

from forjia.engines.forjia.files import read_manifest
from forjia.engines.forjia.game import BUILD_TIMEOUT_S, cargo, last_errors, write_project_log
from forjia.engines.forjia.project import engine_of
from forjia.env.browser import find_chromium
from forjia.env.system import os_name
from forjia.envelope import BadInput, Envelope, ToolMissing, checked
from forjia.proc import ProcResult, run, which

TARGET = "wasm32-unknown-unknown"
PACKER = "scripts/package_web.py"
PLAYER = "scripts/play_web.py"
FILES = "files"  # the folder of the package with what the game reads
PLAY_TIMEOUT_S = 300
NEEDS = ("it opens in a browser with WebGPU, from a web server with https or from localhost, not "
         "as a file; the engine was only tried in Chrome, without a real graphics card")


def build(project: Path, out: Path, arguments: list[str], kept: tuple[str, ...],
          debug: bool) -> Envelope:
    """`kept` names what the game reads: the engine's script would also publish the notes and the
    art sources of the project."""
    engine = engine_of(read_manifest(project))
    if not (engine / PACKER).is_file():
        raise BadInput("The engine of this game has no build for browsers: use a newer version "
                       "(engine-forjia, Changing the engine's version).")
    tools = _tools(project)
    with tempfile.TemporaryDirectory(prefix="forjia-") as temporary:
        made = Path(temporary) / "web"
        result = run([sys.executable, str(engine / PACKER), str(project), "--out", str(made),
                      *(["--debug"] if debug else []), "--", *arguments],
                     timeout=BUILD_TIMEOUT_S, cwd=project, env=tools)
        problems = [] if result.ok else last_errors(result)
        log = write_project_log(project, "web", problems, result.output)
        if problems:
            return checked(problems, "", "The game was not packed for browsers.", {"log": log})
        _leave_only(made, (*kept, "arguments.txt"))
        if out.exists():
            shutil.rmtree(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(made, out)
    problems, unsure = _open(engine, out, arguments)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    return checked(problems, f"Built {out.name}/ ({size / 1024**2:.1f} MB) for browsers.",
                   "The package does not work in a browser.",
                   {"artifact": str(out / "index.html"), "folder": str(out), "bytes": size,
                    "log": log}, [NEEDS, *unsure])


def _tools(project: Path) -> dict[str, str]:
    """The variables that let the script find its programs, or what the person has to install."""
    folder = str(Path(cargo("compile the game for browsers")).parent)
    path = os.pathsep.join([folder, os.environ.get("PATH", "")])
    missing = []
    library = run(["rustc", "--print", "target-libdir", "--target", TARGET], cwd=project,
                  env={"PATH": path})
    if not library.ok or not Path(library.stdout.strip()).is_dir():
        missing.append(f"rustup target add {TARGET}")
    version = _locked(project, "wasm-bindgen")
    program = shutil.which("wasm-bindgen", path=path)
    said = run([program, "--version"]).stdout.split() if program else []
    if said[-1:] != [version]:
        missing.append(f"cargo install wasm-bindgen-cli --locked --version {version}")
    if missing:
        raise ToolMissing("what Rust needs to build for browsers",
                          f"Run in the project folder: {' && '.join(missing)}",
                          "pack the game for browsers")
    return {"PATH": path}


def _locked(project: Path, crate: str) -> str:
    try:
        packages = tomllib.loads((project / "Cargo.lock").read_text(encoding="utf-8"))["package"]
        return next(it["version"] for it in packages if it["name"] == crate)
    except (OSError, ValueError, KeyError, StopIteration) as exc:
        raise BadInput(f"Cargo.lock does not have {crate}: run forjia engine run first, or use a "
                       "newer version of the engine.") from exc


def _leave_only(package: Path, names: tuple[str, ...]) -> None:
    files = package / FILES
    for path in files.iterdir():
        if path.name in names:
            continue
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
    listed = sorted(it.relative_to(files).as_posix() for it in files.rglob("*") if it.is_file())
    (package / "files.json").write_text(json.dumps(listed), encoding="utf-8")


def _open(engine: Path, package: Path, arguments: list[str]) -> tuple[list[str], list[str]]:
    """The mistakes that the game finds in its files inside a browser, and what was not checked."""
    browser = find_chromium() or which("google-chrome", "google-chrome-stable", "chromium")
    if os_name() == "windows" or not browser:
        return [], ["the package was not opened: that needs Chrome or Chromium, on Linux or macOS"]
    result = run([sys.executable, str(engine / PLAYER), str(package), "--", "check",
                  *arguments[1:]], timeout=PLAY_TIMEOUT_S, env={"CHROME": browser})
    return ([] if result.ok else [_said(result)]), []


def _said(result: ProcResult) -> str:
    try:
        return json.loads(result.stdout)["summary"]
    except (ValueError, KeyError, TypeError):
        return result.stderr.strip()[-400:] or "the browser did not answer"
