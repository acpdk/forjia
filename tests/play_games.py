"""Fake games that speak the bridge protocol, for the tests of the bot."""

from __future__ import annotations

import json
import math
import shutil
import socket
import subprocess
import threading
from pathlib import Path
from typing import ClassVar

from forjia.play import route as routes
from forjia.play.brain import Bot
from forjia.play.session import Session

ROUTE = {
    "level": "level-01", "start": "res://level.tscn",
    "controls": {"move": ["move_left", "move_right", "move_up", "move_down"],
                 "interact": "interact"},
    "goal": {"level.complete": True}, "timeout_s": 60, "stuck_s": 3, "reach": 12,
    "steps": [{"go": "npc:keeper"}, {"talk": "npc:keeper"}, {"capture": "talked"},
              {"expect": {"quest.keeper": "done"}}, {"go": "exit:door"}],
}


class FakeGame(threading.Thread):
    """A top-down level speaking the bridge protocol: keeper, door, a wall at x = 300."""

    def __init__(self, address: str, rotate: float = 0.0, cheats: bool = False,
                 pit: tuple[float, float] | None = None, token: str | None = None):
        super().__init__(daemon=True)
        host, port, real_token = address.split(":")
        self.address = (host, int(port))
        self.token = token or real_token
        self.rotate = math.radians(rotate)
        self.cheats = cheats
        self.pit = pit
        self.x = self.y = 0.0
        self.lines = 0
        self.talked = self.complete = self.dead = False
        self.frame = 0
        self.pressed: set[str] = set()

    def step(self, hold: dict) -> None:
        if "interact" in hold and "interact" not in self.pressed:
            if self.lines:
                self.lines -= 1
                self.talked = self.lines == 0
            elif math.dist((self.x, self.y), (160, 40)) < 24:
                self.lines = 2
        self.pressed = set(hold)
        if not self.lines and not self.dead:
            dx = hold.get("move_right", 0) - hold.get("move_left", 0)
            dy = hold.get("move_down", 0) - hold.get("move_up", 0)
            c, s = math.cos(self.rotate), math.sin(self.rotate)
            nx = self.x + (dx * c - dy * s) * 2
            ny = self.y + (dx * s + dy * c) * 2
            if nx < 300:
                self.x, self.y = nx, ny
        if self.pit and math.dist((self.x, self.y), self.pit) < 10:
            self.dead = True
        if self.talked and math.dist((self.x, self.y), (160, 160)) < 24:
            self.complete = True
        self.frame += 1

    def run(self) -> None:
        conn = socket.create_connection(self.address)
        reader = conn.makefile("r")
        send = lambda m: conn.sendall((json.dumps(m) + "\n").encode())  # noqa: E731
        send({"hello": self.token, "engine": "fake", "fps": 60, "capture": True,
              "actions": self.actions})
        for line in reader:
            command = json.loads(line)
            if command.get("quit"):
                break
            for _ in range(command["frames"]):
                self.step(command["hold"])
            captured = None
            if command.get("capture"):
                Path(command["capture"]).write_bytes(b"\x89PNG fake")
                captured = command["capture"]
            send({"tick": command["tick"], "t": self.frame / 60, "state": self.state(),
                  "targets": self.targets(),
                  "events": [], "captured": captured, **self.extra()})
        conn.close()

    def targets(self) -> dict:
        return {"npc:keeper": [160, 40], "exit:door": [160, 160], "item:beyond-wall": [400, 0]}

    def extra(self) -> dict:
        """More reply fields, for subclasses (the bridge's audio measure, game events)."""
        return {}

    actions: ClassVar[list[str]] = ["move_left", "move_right", "move_up", "move_down",
                                    "interact"]

    def state(self) -> dict:
        return {"player.position": [self.x, self.y], "dialogue.open": self.lines > 0,
                "quest.keeper": "done" if self.talked else "todo",
                "level.complete": self.complete, "player.dead": self.dead,
                "debug.cheats": self.cheats}


def play(tmp_path: Path, route: dict, game_class=None, **game) -> dict:
    session = Session(accept_timeout=10, reply_timeout=10)
    (game_class or FakeGame)(session.address(), **game).start()
    try:
        session.accept()
        return Bot(session, {**routes.DEFAULTS, **route}, tmp_path / "run").run()
    finally:
        session.close()


def events(result: dict) -> list[dict]:
    return [json.loads(line) for line in Path(result["events"]).read_text().splitlines()]


def global_playwright() -> Path | None:
    npm = shutil.which("npm")  # npm.cmd on Windows, which subprocess cannot find by name
    if not npm or not shutil.which("node"):
        return None
    root = subprocess.run([npm, "root", "-g"], capture_output=True, text=True,
                          check=False).stdout.strip()
    found = Path(root) / "playwright"
    return found if root and found.is_dir() else None
