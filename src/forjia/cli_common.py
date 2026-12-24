"""Helpers shared by every domain's argument parser."""

from __future__ import annotations

import argparse
from collections.abc import Callable

from forjia.envelope import Envelope

Handler = Callable[[argparse.Namespace], Envelope]

_COMMON = argparse.ArgumentParser(add_help=False)
_COMMON.add_argument("-v", "--verbose", action="store_true", default=argparse.SUPPRESS,
                     help="print progress to stderr")
# The scripts of the skills need --json; an agent that adds it to a forjia command means no harm.
_COMMON.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                     help="accepted and ignored: the output is always one JSON object")


def leaf(sub, name: str, help_text: str, handler: Handler,
         dry_run: bool = False) -> argparse.ArgumentParser:
    """Add a command that runs handler(args) and returns an Envelope."""
    parser = sub.add_parser(name, help=help_text, description=help_text, parents=[_COMMON])
    parser.set_defaults(handler=handler)
    if dry_run:
        parser.add_argument("--dry-run", action="store_true",
                            help="report what would change without writing anything")
    return parser


def group(sub, name: str, help_text: str):
    """Add a command group and return its subparsers."""
    parser = sub.add_parser(name, help=help_text, description=help_text)
    return parser.add_subparsers(dest=f"{name}_command", required=True, metavar="COMMAND")
