"""CLI for `forjia watch`."""

from __future__ import annotations

import contextlib
import sys
import webbrowser
from pathlib import Path

from forjia.cli_common import leaf
from forjia.envelope import BadInput, ForjiaError, emit, ok
from forjia.flow.context import find_root
from forjia.locations import GAME_FILE, STATE_DIR_NAME
from forjia.watch.server import open_server


def register(sub) -> None:
    parser = leaf(sub, "watch", "Open a local page that shows the game being made, live. Reads "
                  "the game's files, writes nothing, and runs until Ctrl+C.", _watch)
    parser.add_argument("folder", nargs="?",
                        help="game folder (default: the nearest with game.yaml)")
    parser.add_argument("--port", type=int, help="port on 127.0.0.1 (default: the first free one "
                        "from 8765; 0: any)")
    parser.add_argument("--no-open", action="store_true",
                        help="only print the address, do not open the browser")
    parser.set_defaults(raw_output=True)


def _watch(args) -> int:
    try:
        root = game_root(args.folder)
        server = open_server(root, args.port)
    except ForjiaError as exc:
        return emit(exc.envelope())
    with server:
        emit(ok(f"Watching {root.name} at {server.url} until Ctrl+C.",
                {"url": server.url, "root": str(root)}))
        sys.stdout.flush()
        if not args.no_open:
            webbrowser.open(server.url)
        with contextlib.suppress(KeyboardInterrupt):
            server.serve_forever()
    return 0


def game_root(folder: str | None) -> Path:
    if folder is None:
        root = find_root()
        if root is None:
            raise BadInput("No game here: no game.yaml in this folder or a parent.",
                           next="forjia watch <game folder>")
        return root
    root = Path(folder).expanduser().resolve()
    if not (root / GAME_FILE).is_file() and not (root / STATE_DIR_NAME).is_dir():
        raise BadInput(f"No game in {root}: it has no game.yaml and no {STATE_DIR_NAME} folder.",
                       next="forjia watch <game folder>")
    return root
