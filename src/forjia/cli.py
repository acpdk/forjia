"""Entry point: `forjia <command>` prints one JSON envelope and exits 0/1/2/3."""

from __future__ import annotations

import argparse
import logging
import sys
import traceback

from forjia import __version__
from forjia.access import cli as access_cli
from forjia.assets import cli as assets_cli
from forjia.audio import cli as audio_cli
from forjia.blender import cli as blender_cli
from forjia.bob import cli as bob_cli
from forjia.engines import cli as engines_cli
from forjia.env import cli as env_cli
from forjia.envelope import EXIT_FAILED, Envelope, ForjiaError, emit
from forjia.flow import cli as flow_cli
from forjia.graphics import cli as graphics_cli
from forjia.install import cli as install_cli
from forjia.lean import cli as lean_cli
from forjia.mcp import cli as mcp_cli
from forjia.play import cli as play_cli
from forjia.project import cli as project_cli
from forjia.review import cli as review_cli
from forjia.services import cli as services_cli
from forjia.setup import cli as setup_cli
from forjia.skills import cli as skills_cli
from forjia.texture import cli as texture_cli
from forjia.watch import cli as watch_cli

DOMAINS = (env_cli, install_cli, project_cli, setup_cli, assets_cli, texture_cli, audio_cli,
           blender_cli, bob_cli, engines_cli, review_cli, lean_cli, play_cli, flow_cli,
           skills_cli, mcp_cli, watch_cli, services_cli, graphics_cli, access_cli)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="forjia", description="Deterministic game-development commands for AI agents.")
    parser.add_argument("--version", action="version", version=f"forjia {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="print progress to stderr")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for domain in DOMAINS:
        domain.register(sub)
    return parser


def run_handler(args: argparse.Namespace) -> Envelope:
    try:
        return args.handler(args)
    except ForjiaError as exc:
        return exc.envelope()
    except Exception as exc:  # report unexpected failures as an envelope, with the traceback
        traceback.print_exc(file=sys.stderr)
        return Envelope(False, f"Internal error: {type(exc).__name__}: {exc}",
                        {"error": type(exc).__name__}, [], "Re-run with --verbose and report it.",
                        EXIT_FAILED)


# Commands that run another command given after `--`. Python 3.11's argparse refuses
# `TAG --input X -- CMD` with a positional list, so the tail is split off before parsing.
PASSTHROUGH = (("cache", "run"), ("supervise",))


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    tail = None
    if any(tuple(argv[:len(p)]) == p for p in PASSTHROUGH) and "--" in argv:
        cut = argv.index("--")
        argv, tail = argv[:cut], argv[cut + 1:]
    if argv[:1] == ["run"] and len(argv) > 1 and not argv[1].startswith("-"):
        args = build_parser().parse_args(argv[:2])
        args.args = argv[2:]  # the script's own options, whatever they are
        return args.handler(args)
    args = build_parser().parse_args(argv)
    if tail is not None:
        args.command = tail
    level = logging.INFO if getattr(args, "verbose", False) else logging.WARNING
    logging.basicConfig(level=level, stream=sys.stderr, format="forjia: %(message)s")
    if getattr(args, "raw_output", False):
        return args.handler(args)
    return emit(run_handler(args))


if __name__ == "__main__":
    sys.exit(main())
