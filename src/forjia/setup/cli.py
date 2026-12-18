"""CLI for setup plan and apply."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.setup.apply import apply
from forjia.setup.plan import plan


def _tools(raw: str | None) -> list[str]:
    return [t.strip() for t in raw.split(",") if t.strip()] if raw else []


def register(sub) -> None:
    setup = group(sub, "setup", "Install and configure the tools a project needs.")
    parser = leaf(setup, "plan", "List installs, plugins, settings and repository files.",
                  lambda a: plan(_tools(a.tools)))
    parser.add_argument("--tools", help="extra tools, comma separated (e.g. imagemagick,ffmpeg)")
    parser = leaf(setup, "apply", "Perform the safe actions (uses the network); the rest are "
                  "returned as steps.", lambda a: apply(a.yes, _tools(a.tools), a.dry_run),
                  dry_run=True)
    parser.add_argument("--yes", action="store_true", help="really perform the safe actions")
    parser.add_argument("--tools", help="extra tools, comma separated")
