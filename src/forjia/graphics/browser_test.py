"""Draw and compute in a real browser, to know what WebGPU and WebGL 2 run on."""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import signal
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from forjia.env.browser import find_browser
from forjia.env.system import os_name

PAGE = Path(__file__).with_name("draw_test.html")
TIMEOUT_S = 60
MAX_ANSWER = 1 << 20
# Never --disable-gpu-vsync: the card also draws the person's desktop.
FLAGS = ("--no-first-run", "--no-default-browser-check", "--disable-extensions",
         "--disable-sync", "--mute-audio", "--enable-gpu", "--ignore-gpu-blocklist",
         "--enable-unsafe-webgpu")
# https://chromium.googlesource.com/chromium/src/+/main/docs/gpu/using-gpu-hardware-in-headless-chrome.md
LINUX_FLAGS, NO_WINDOW_FLAGS = ("--enable-features=Vulkan",), ("--use-angle=vulkan",)


def _server(path: str, answer: list, arrived: threading.Event) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, code: int, body: bytes = b"") -> None:
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            here = self.path == path
            self._reply(200 if here else 404, PAGE.read_bytes() if here else b"")

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            if self.path != path or size > MAX_ANSWER:
                return self._reply(404)
            body = self.rfile.read(size)
            self._reply(204)
            try:
                answer.append(json.loads(body))
            except ValueError:
                return None
            return arrived.set()

        def log_message(self, *_):
            pass  # stderr is the log of the MCP server

    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


def command(browser: str, profile: str, address: str, window: bool = False) -> list[str]:
    flags = [*FLAGS, *(() if window else ("--headless=new",))]
    if os_name() == "linux":
        flags += [*LINUX_FLAGS, *(() if window else NO_WINDOW_FLAGS)]
        if os.geteuid() == 0:
            flags.append("--no-sandbox")  # Chromium refuses to start as root without it
    return [browser, *flags, f"--user-data-dir={profile}", address]


def _stop(process: subprocess.Popen) -> None:
    """The browser and the processes it started, and nothing else."""
    if os_name() == "windows":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], check=False,
                       stdin=subprocess.DEVNULL, capture_output=True)
    else:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
    process.wait(timeout=10)


def draw(timeout: float = TIMEOUT_S, window: bool = False) -> dict:
    """{'browser', 'webgpu', 'webgl'}, or {'problem'} when no browser answers."""
    browser = find_browser()
    if not browser:
        return {"problem": "no Chrome, Edge or Chromium was found"}
    answer: list[dict] = []
    arrived = threading.Event()
    path = f"/{secrets.token_urlsafe(16)}"
    server = _server(path, answer, arrived)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory(prefix="forjia-", ignore_cleanup_errors=True) as profile:
            address = f"http://127.0.0.1:{server.server_port}{path}"
            process = subprocess.Popen(command(browser, profile, address, window),
                                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, start_new_session=True)
            try:
                arrived.wait(timeout)
            finally:
                _stop(process)
    except OSError as exc:
        return {"problem": f"the browser did not start: {exc}"}
    finally:
        server.shutdown()
        server.server_close()
    if not answer:
        return {"problem": f"the browser gave no answer in {timeout:g} s"}
    return {"browser": Path(browser).name, **answer[0]}
