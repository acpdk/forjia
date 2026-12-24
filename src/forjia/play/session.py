"""The bot protocol: forjia listens on 127.0.0.1, the game's bridge connects and they play in
lockstep, one JSON line each way per tick.

bridge -> forjia  {"hello": TOKEN, "engine": "godot", "version": "4.8", "fps": 60,
                   "actions": ["move_left", ...], "capture": true}
forjia -> bridge  {"tick": 7, "frames": 6, "hold": {"move_right": 1.0},
                   "axes": {"/Game/Input/IA_Move": [1, 0]}, "capture": "/abs/shot.png"}
bridge -> forjia  {"tick": 7, "t": 0.7, "state": {...}, "targets": {...}, "events": [...],
                   "captured": "/abs/shot.png" | null}
forjia -> bridge  {"quit": true}

The bridge applies `hold` (every other action is released) and `axes`, advances `frames`
physics frames with the game paused between ticks, then answers. Game time therefore does not
depend on how fast the model, the machine or forjia are, and a run replays the same way. The
token, passed on the game's command line, keeps other local programs from driving the game.
"""

from __future__ import annotations

import contextlib
import json
import secrets
import socket
import subprocess
import time

from forjia.envelope import ForjiaError

ACCEPT_TIMEOUT_S = 120.0
REPLY_TIMEOUT_S = 60.0
MAX_LINE = 4 * 1024 * 1024


class BridgeError(ForjiaError):
    """The game's bridge did not connect, answered wrongly or went away."""


class Session:
    def __init__(self, accept_timeout: float = ACCEPT_TIMEOUT_S,
                 reply_timeout: float = REPLY_TIMEOUT_S):
        self.token = secrets.token_hex(16)
        self.accept_timeout = accept_timeout
        self.reply_timeout = reply_timeout
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.bind(("127.0.0.1", 0))
        self.server.listen(1)
        self.port = self.server.getsockname()[1]
        self.conn: socket.socket | None = None
        self.reader = None
        self.hello: dict = {}
        self.tick_number = 0
        self.real_waits = False  # a web page played fast waits for something in real time
        self.wall_s = 0.0  # real seconds the game took to play the ticks

    def address(self) -> str:
        """host:port:token, the one argument every bridge takes."""
        return f"127.0.0.1:{self.port}:{self.token}"

    def accept(self, process: subprocess.Popen | None = None) -> dict:
        deadline = time.monotonic() + self.accept_timeout
        self.server.settimeout(0.5)
        while True:
            try:
                conn, _ = self.server.accept()
                break
            except TimeoutError:
                if process is not None and process.poll() is not None:
                    raise BridgeError(f"The game exited (code {process.returncode}) before its "
                                      "bot bridge connected.") from None
                if time.monotonic() > deadline:
                    raise BridgeError("The game's bot bridge did not connect within "
                                      f"{self.accept_timeout:.0f} s.") from None
        conn.settimeout(self.reply_timeout)
        self.conn = conn
        self.reader = conn.makefile("r", encoding="utf-8", newline="\n")
        hello = self._read()
        if not secrets.compare_digest(str(hello.get("hello", "")), self.token):
            self.close(quit_game=False)
            raise BridgeError("A program connected without the session token; refused.")
        self.hello = hello
        return hello

    def _read(self) -> dict:
        try:
            line = self.reader.readline(MAX_LINE)
        except (TimeoutError, OSError) as exc:
            raise BridgeError(f"The game stopped answering ({type(exc).__name__}).") from exc
        if not line:
            raise BridgeError("The game closed the bot connection (crash or quit).")
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise BridgeError(f"The bridge sent a line that is not JSON: {line[:200]!r}") from exc
        if not isinstance(value, dict):
            raise BridgeError("The bridge sent JSON that is not an object.")
        return value

    def _send(self, message: dict) -> None:
        try:
            self.conn.sendall((json.dumps(message) + "\n").encode("utf-8"))
        except OSError as exc:
            raise BridgeError(f"The game closed the bot connection ({exc}).") from exc

    def step(self, frames: int, hold: dict[str, float] | None = None,
             axes: dict[str, list[float]] | None = None, capture: str | None = None,
             frame_dt: float | None = None) -> dict:
        self.tick_number += 1
        message = {"tick": self.tick_number, "frames": frames, "hold": hold or {},
                   "axes": axes or {}, "capture": capture}
        if frame_dt is not None:  # one drawn frame of this many seconds, not whole frames
            message["frame_dt"] = frame_dt
        asked = time.monotonic()
        self._send(message)
        reply = self._read()
        self.wall_s += time.monotonic() - asked
        if reply.get("tick") != self.tick_number:
            raise BridgeError(f"The bridge answered tick {reply.get('tick')} to tick "
                              f"{self.tick_number}.")
        self.real_waits = self.real_waits or reply.get("real_waits") is True
        return reply

    def close(self, quit_game: bool = True) -> None:
        if self.conn is not None:
            if quit_game:
                with contextlib.suppress(BridgeError):
                    self._send({"quit": True})
            with contextlib.suppress(OSError):
                self.conn.close()
            self.conn = None
        self.server.close()
