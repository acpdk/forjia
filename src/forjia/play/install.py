"""`forjia play bridge`: copy the bot bridge (and a hooks template) into the game project.

Godot plays through a `-s` script and needs only the hooks node; Unity and Unreal compile the
bridge into the game (development builds only); web games import the hooks module. Existing
files are never overwritten.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ok
from forjia.locations import find_project

BRIDGES = Path(__file__).resolve().parent / "bridges"
NEXT = {
    "godot": "Add tools/bot/forjia_bot_hooks.gd as a node of each level scene (or an autoload) "
             "and fill its three methods.",
    "unity": "Implement Forjia.Bot.IForjiaBotHooks on one MonoBehaviour of each level and make a "
             "development build.",
    "unreal": "Add \"Sockets\", \"Networking\", \"Json\" and \"EnhancedInput\" to the module's "
              "Build.cs, implement IForjiaBotHooks on one actor of each level, and build a "
              "Development target.",
    "web": "Call installForjiaBot(game) from tools/bot/forjia_bot.js, imported only when "
           "import.meta.env.VITE_RELEASE is not set: a release build then leaves it out.",
    "forjia": "Nothing to install: the game has its bridge. The bot reads the fields of State in "
              "src/lib.rs, so add there what a route waits for, and a tag to each place to go to.",
}


def _unreal_module(project: Path) -> Path:
    modules = sorted(p.parent for p in (project / "Source").glob("*/*.Build.cs"))
    if not modules:
        raise BadInput(f"No game module (Source/<Module>/<Module>.Build.cs) in {project}.")
    return modules[0]


def plan(engine: str, project: Path) -> list[tuple[Path, Path]]:
    if engine == "godot":
        return [(BRIDGES / "godot" / "forjia_bot_hooks.gd",
                 project / "tools" / "bot" / "forjia_bot_hooks.gd")]
    if engine == "unity":
        return [(BRIDGES / "unity" / "ForjiaBotBridge.cs",
                 project / "Assets" / "ForjiaBot" / "ForjiaBotBridge.cs")]
    if engine == "unreal":
        target = _unreal_module(project) / "ForjiaBot"
        return [(BRIDGES / "unreal" / name, target / name)
                for name in ("ForjiaBotBridge.h", "ForjiaBotBridge.cpp")]
    if engine in ("web", "threejs"):
        return [(BRIDGES / "web" / "forjia_bot.js", project / "tools" / "bot" / "forjia_bot.js")]
    if engine == "forjia":
        return []  # every game of this engine has a `bot` command
    raise BadInput(f"No bot bridge for '{engine}'; use godot, unity, unreal, web or forjia.")


def install(engine: str, project: str | None = None, dry_run: bool = False) -> Envelope:
    root = Path(project).resolve() if project else (find_project() or Path.cwd())
    if not root.is_dir():
        raise BadInput(f"Project folder not found: {root}.")
    written, kept = [], []
    for source, target in plan(engine, root):
        if target.exists():
            kept.append(str(target))
            continue
        written.append(str(target))
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    verb = "Would add" if dry_run else "Added"
    return ok(f"{verb} {len(written)} bridge files; kept {len(kept)} that already exist.",
              {"written": written, "kept": kept, "dry_run": dry_run},
              next=NEXT["web" if engine == "threejs" else engine])
