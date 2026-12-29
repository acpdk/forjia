"""CLI for `forjia access`: the person says what ForjIA may do."""

from __future__ import annotations

from pathlib import Path

from forjia.access import policy
from forjia.cli_common import group, leaf
from forjia.envelope import Envelope, ok


def show(project: str | None = None) -> Envelope:
    denied = policy.denials(project)
    return ok(f"{len(denied)} thing(s) denied: {', '.join(sorted(denied)) or 'none'}.",
              {"capabilities": {name: {"what": what, "allowed": name not in denied}
                                for name, what in policy.CAPABILITIES.items()},
               "denied": denied, "file": str(policy.policy_file())},
              next="forjia access deny network|graphics|run|blender|domain:<site> [--project .]")


def change(what: str, allow: bool, project: str | None, dry_run: bool) -> Envelope:
    name, data = policy.checked_name(what), policy.load()
    if project:
        folder = str(Path(project).resolve())
        names = data["projects"].setdefault(folder, [])
    else:
        names = data["denied"]
    if allow and name in names:
        names.remove(name)
    elif not allow and name not in names:
        names.append(name)
    data["projects"] = {folder: held for folder, held in data["projects"].items() if held}
    where = "in that game" if project else "on this computer"
    if not dry_run:
        policy.save(data)
    left = policy.denials(project).get(name) if allow and not dry_run else None
    return ok(f"{'Would be' if dry_run else 'Now'} {'allowed' if allow else 'denied'} {where}: "
              f"{name}.", {"what": name, "allowed": allow, "project": project},
              [f"It is still denied in the {left}: allow it there too."] if left else [])


def register(sub) -> None:
    access = group(sub, "access", "What ForjIA may do on this computer. The person decides.")
    listed = leaf(access, "show", "What is allowed and denied here.", lambda a: show(a.project))
    listed.add_argument("--project", help="folder of a game (default: this one)")
    for name, text in (("deny", "Deny a capability or a site."),
                       ("allow", "Undo a denial. Only the person runs it.")):
        parser = leaf(access, name, text, lambda a, allow=name == "allow": change(
            a.what, allow, a.project, a.dry_run), dry_run=True)
        parser.add_argument("what", help=", ".join(policy.CAPABILITIES) + " or domain:<site>")
        parser.add_argument("--project", help="only in the game of this folder")
