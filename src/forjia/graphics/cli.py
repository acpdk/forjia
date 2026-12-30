"""CLI for `forjia graphics`."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.graphics.card_test import test
from forjia.graphics.monitor import monitor


def register(sub) -> None:
    graphics = group(sub, "graphics", "The graphics card: does it draw, and how busy it is.")
    parser = leaf(graphics, "test", "Which graphics APIs run on a real card and which in software. "
                  "Opens a browser for a few seconds.",
                  lambda a: test(not a.no_browser, a.window))
    parser.add_argument("--no-browser", action="store_true", help="only ask the drivers")
    parser.add_argument("--window", action="store_true",
                        help="open the browser with a window on the screen, as a player has it")
    parser = leaf(graphics, "monitor", "Use, memory, temperature and power of the card, and use of "
                  "the processor and the memory.", lambda a: monitor(a.seconds))
    parser.add_argument("--seconds", type=float, default=5)
