"""The local web server of `forjia watch`: this computer only, read only, this game only."""

from __future__ import annotations

import json
import os
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from forjia.envelope import BadInput
from forjia.watch.state import IMAGE_SUFFIXES, Watcher

HOST = "127.0.0.1"
PORT = 8765
PORT_TRIES = 20  # several games can be watched at once, each on the next free port
PAGE = Path(__file__).with_name("page.html")
# Written out: on Windows the system's own table can call a .js file text/plain, which browsers
# refuse to run as a module.
TYPES = {
    ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".json": "application/json", ".wasm": "application/wasm", ".svg": "image/svg+xml",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
    ".gif": "image/gif", ".ico": "image/x-icon", ".mp3": "audio/mpeg", ".ogg": "audio/ogg",
    ".wav": "audio/wav", ".m4a": "audio/mp4", ".mp4": "video/mp4", ".webm": "video/webm",
    ".woff": "font/woff", ".woff2": "font/woff2", ".ttf": "font/ttf", ".txt": "text/plain",
    ".glb": "model/gltf-binary", ".gltf": "model/gltf+json",
}
PAGE_POLICY = ("default-src 'none'; img-src 'self' data:; connect-src 'self'; style-src "
               "'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; "
               "form-action 'none'; frame-ancestors 'none'")
PICTURE_POLICY = "default-src 'none'; style-src 'unsafe-inline'; sandbox"  # an SVG runs nothing


class WatchServer(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows this option would let two servers take the same port.
    allow_reuse_address = os.name != "nt"

    def __init__(self, root: Path, port: int):
        self.watcher = Watcher(root)
        super().__init__((HOST, port), Handler)

    @property
    def url(self) -> str:
        return f"http://{HOST}:{self.server_port}/"


class Handler(BaseHTTPRequestHandler):
    server: WatchServer
    server_version = "forjia-watch"
    sys_version = ""

    def do_GET(self) -> None:
        if not self._from_this_computer():
            self.send_error(403)
            return
        path = unquote(urlsplit(self.path).path)
        if path == "/":
            self._send(PAGE.read_bytes(), ".html", {"Content-Security-Policy": PAGE_POLICY})
        elif path == "/state":
            self._send(json.dumps(self.server.watcher.state()).encode("utf-8"), ".json")
        elif path.startswith("/picture/"):
            self._picture(path.removeprefix("/picture/"))
        elif path.startswith("/play/"):
            self._game_file(path.removeprefix("/play/") or "index.html")
        else:
            self.send_error(404)

    do_HEAD = do_GET

    def _from_this_computer(self) -> bool:
        """A web page that points its own name at 127.0.0.1 still sends that name as the host."""
        port = self.server.server_port
        return self.headers.get("Host") in (f"{HOST}:{port}", f"localhost:{port}")

    def _picture(self, relative: str) -> None:
        file = inside(self.server.watcher.root, relative)
        if file is None or file.suffix.lower() not in IMAGE_SUFFIXES:
            self.send_error(404)
            return
        self._send_file(file, {"Content-Security-Policy": PICTURE_POLICY})

    def _game_file(self, relative: str) -> None:
        build = self.server.watcher.web_build()
        file = inside(build, relative) if build else None
        if file is None:
            self.send_error(404)
            return
        # Browser games with threads (Godot) only start on a page isolated this way.
        self._send_file(file, {"Cross-Origin-Opener-Policy": "same-origin",
                               "Cross-Origin-Embedder-Policy": "require-corp"})

    def _send_file(self, file: Path, headers: dict[str, str]) -> None:
        try:
            handle = file.open("rb")
        except OSError:
            self.send_error(404)
            return
        with handle:
            size = os.fstat(handle.fileno()).st_size
            self._head(size, file.suffix.lower(), headers)
            if self.command != "HEAD":
                self._write(lambda: shutil.copyfileobj(_Limited(handle, size), self.wfile))

    def _send(self, body: bytes, suffix: str, headers: dict[str, str] | None = None) -> None:
        self._head(len(body), suffix, headers or {})
        if self.command != "HEAD":
            self._write(lambda: self.wfile.write(body))

    def _head(self, size: int, suffix: str, headers: dict[str, str]) -> None:
        self.send_response(200)
        self.send_header("Content-Type", TYPES.get(suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()

    def _write(self, send) -> None:
        try:
            send()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True  # the browser left before the end

    def log_message(self, format: str, *args) -> None:
        pass  # a line per request would bury the address in the terminal


class _Limited:
    """The first `size` bytes of a file that may still be growing."""

    def __init__(self, handle, size: int):
        self.handle, self.left = handle, size

    def read(self, count: int = -1) -> bytes:
        data = self.handle.read(self.left if count < 0 else min(count, self.left))
        self.left -= len(data)
        return data


def inside(folder: Path, relative: str) -> Path | None:
    """The file at a relative path, or None when it is missing or lies outside the folder,
    also through a link."""
    try:
        base = folder.resolve()
        file = (base / relative).resolve()
        return file if file.is_relative_to(base) and file.is_file() else None
    except (OSError, ValueError):  # a name this system does not allow
        return None


def open_server(root: Path, port: int | None = None) -> WatchServer:
    """A server on the given port, or on the first free one from PORT."""
    last = port if port is not None else PORT + PORT_TRIES - 1
    for candidate in range(port if port is not None else PORT, last + 1):
        try:
            return WatchServer(root, candidate)
        except (OSError, OverflowError):
            continue
    raise BadInput(f"No free port from {port if port is not None else PORT} to {last}.",
                   next="forjia watch --port 0")
