"""Ask the person for a key on a page of their own computer, so it never passes through the chat.

The page is served on 127.0.0.1 at an address nobody can guess, for one key and a few minutes.
"""

from __future__ import annotations

import secrets
import sys
import threading
import webbrowser
from collections.abc import Callable
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from forjia.envelope import ForjiaError

MAX_BODY = 4096
PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Connect {label}</title>
<meta name="viewport" content="width=device-width">
<style>body{{font:18px system-ui;max-width:32rem;margin:4rem auto;padding:0 1rem}}
input,button{{font:inherit;padding:.6rem;width:100%;box-sizing:border-box;margin:.4rem 0}}
.problem{{color:#b00020}}</style><h1>Connect {label}</h1>{content}</html>"""
FORM = """<p>Create a key on <a href="{site}" target="_blank" rel="noreferrer">{site}</a> and paste
it here. It stays on this computer, outside your games. The chat never sees it.</p>
<p class="problem" role="alert">{problem}</p><form method="post"><label for="key">Key</label>
<input id="key" name="key" type="password" autocomplete="off" required autofocus>
<button>Connect</button></form>"""
DONE = "<p>Connected. Close this page and go back to the chat.</p>"


def ask(label: str, site: str, accept: Callable[[str], str | None], wait_s: float) -> None:
    """Show the page until accept(key) returns no problem; ForjiaError when the time ends."""
    done = threading.Event()
    one_at_a_time = threading.Lock()
    path = f"/{secrets.token_urlsafe(24)}"

    class Handler(BaseHTTPRequestHandler):
        timeout = 30

        def _allowed(self) -> bool:
            here = f"127.0.0.1:{self.server.server_port}"
            origin = self.headers.get("Origin")
            if (secrets.compare_digest(self.path.encode(), path.encode())
                    and self.headers.get("Host") == here
                    and origin in (None, "null", f"http://{here}")):
                return True
            self.send_error(404)
            return False

        def _show(self, content: str) -> None:
            page = PAGE.format(label=escape(label), content=content).encode()
            self.send_response(200)
            for name, value in (
                    ("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-store"),
                    ("Content-Length", str(len(page))), ("Referrer-Policy", "no-referrer"),
                    ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; "
                     "form-action 'self'; frame-ancestors 'none'")):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(page)

        def _form(self, problem: str = "") -> None:
            self._show(FORM.format(site=escape(site), problem=escape(problem)))

        def do_GET(self) -> None:
            if self._allowed():
                self._form()

        def do_POST(self) -> None:
            if not self._allowed():
                return
            size = self.headers.get("Content-Length", "")
            if not size.isdigit() or int(size) > MAX_BODY:
                self.send_error(413)
                return
            sent = parse_qs(self.rfile.read(int(size)).decode("utf-8", "replace"))
            with one_at_a_time:
                problem = None if done.is_set() else accept(sent.get("key", [""])[0].strip())
                if problem:
                    self._form(problem)
                    return
                try:
                    self._show(DONE)
                finally:
                    done.set()

        def log_message(self, *args) -> None:
            """Standard error belongs to the agent; the address must not fill it."""

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}{path}"
    try:
        opened = webbrowser.open(address)
        print(f"{'Opened' if opened else 'Open'} {address} on this computer to give the key.",
              file=sys.stderr, flush=True)
        if not done.wait(wait_s):
            raise ForjiaError(f"Nobody gave a key in {wait_s:.0f} seconds. Nothing was stored.",
                              next="Ask the person to be ready, then run it again")
    finally:
        server.shutdown()
        server.server_close()
