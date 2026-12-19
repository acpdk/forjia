"""CLI for install and uninstall."""

from __future__ import annotations

from forjia.cli_common import leaf
from forjia.install.installer import install, uninstall
from forjia.install.registry import SCOPES


def register(sub) -> None:
    parser = leaf(sub, "install", "Link the skills into each agent and register the MCP server.",
                  _install, dry_run=True)
    parser.add_argument("--agents", default="auto",
                        help="auto (detected agents) or a comma list, e.g. claude-code,codex")
    parser.add_argument("--scope", choices=SCOPES, default="user")
    parser.add_argument("--copy", action="store_true", help="copy folders instead of symlinks")
    parser.add_argument("--source", help="checkout or skills folder to install from")
    parser.add_argument("--project-dir", help="project root for --scope project (default: cwd)")
    parser.add_argument("--no-mcp", action="store_true", help="do not register the MCP server")
    parser.add_argument("--fast-model", metavar="PROVIDER/MODEL",
                        help="OpenCode model for the faster role agents (reviewer, art, audio, "
                             "ui, qa); default: the session's model")
    parser.add_argument("--strong-model", metavar="PROVIDER/MODEL",
                        help="OpenCode model for the role agents that need the strongest one "
                             "(design, code, guardian); default: the session's model")

    parser = leaf(sub, "uninstall", "Remove only what `forjia install` added.", _uninstall,
                  dry_run=True)
    parser.add_argument("--agents", help="comma list (default: all)")
    parser.add_argument("--scope", choices=SCOPES)


def _install(args):
    return install(args.agents, args.scope, args.copy, args.source, args.project_dir,
                   not args.no_mcp, args.dry_run, args.fast_model, args.strong_model)


def _uninstall(args):
    return uninstall(args.agents, args.scope, args.dry_run)
