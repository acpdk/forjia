"""CLI for bob build."""

from __future__ import annotations

from forjia.bob.runner import DEFAULT_TIMEOUT_S, build
from forjia.cli_common import group, leaf


def register(sub) -> None:
    bob = group(sub, "bob", "Build models with Bob, a small scripted modeller.")
    parser = leaf(bob, "build", "Build a Bob script into a .glb (or .fbx with bob-fbx); fails on "
                  "open solids and on pictures missing from the file.", _build, dry_run=True)
    parser.add_argument("script", help="the .pipe file")
    parser.add_argument("--out", required=True, help=".glb or .fbx to write")
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                        help="replace a top-level value of the script; repeat for more")
    parser.add_argument("--last-only", action="store_true",
                        help="write the last part only (default: every part)")
    parser.add_argument("--allow-open", action="store_true",
                        help="open surfaces are a warning, not a problem")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S)


def _build(args):
    return build(args.script, args.out, args.set, args.last_only, args.allow_open, args.timeout,
                 args.dry_run)
