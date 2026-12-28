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
    parser.add_argument("--engines", metavar="LIST",
                        help="also list the skills of these engines: godot, unity, unreal, o3de, "
                             "cryengine, threejs, all or none. Default: only ForjIA Engine, plus "
                             "what an earlier --engines chose; the rest load on demand")
    parser.add_argument("--no-mcp", action="store_true", help="do not register the MCP server")
    parser.add_argument("--no-instructions", action="store_true",
                        help="do not add the ForjIA block to CLAUDE.md or AGENTS.md")
    parser.add_argument("--no-hooks", action="store_true",
                        help="do not add the `forjia flow hook` commands that hold the agent "
                             "to ForjIA's steps (Claude Code, Codex, Gemini CLI, Cursor)")
    parser.add_argument("--budget", choices=("max", "balanced", "min"), default="balanced",
                        help="token budget of the role agents: model tier and effort per role "
                             "(Models table of game-orchestrator); default: balanced")
    parser.add_argument("--model", action="append", metavar="HOST:TIER=MODEL",
                        help="model of a tier (strongest, strong, fast, cheap) in one host, "
                             "e.g. opencode:fast=anthropic/claude-sonnet-5-5 or "
                             "codex:cheap=gpt-6-luna; repeat for more")
    parser.add_argument("--fast-model", metavar="PROVIDER/MODEL",
                        help="OpenCode shortcut for the fast and cheap tiers")
    parser.add_argument("--strong-model", metavar="PROVIDER/MODEL",
                        help="OpenCode shortcut for the strong and strongest tiers")

    parser = leaf(sub, "uninstall", "Remove only what `forjia install` added.", _uninstall,
                  dry_run=True)
    parser.add_argument("--agents", help="comma list (default: all)")
    parser.add_argument("--scope", choices=SCOPES)


def _install(args):
    return install(args.agents, args.scope, args.copy, args.source, args.project_dir,
                   not args.no_mcp, args.dry_run, args.fast_model, args.strong_model,
                   args.budget, args.model, not args.no_instructions,
                   not args.no_hooks, args.engines)


def _uninstall(args):
    return uninstall(args.agents, args.scope, args.dry_run)
