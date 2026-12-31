"""The low level of the bot: ticks, what it sees and hears, and how a run ends."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

from forjia.play.vectors import position_of

AUDIO_KEYS = ("peak", "max_peak", "audible_s", "longest_s", "sources")
CHARACTER_FIELDS = {"kind", "state", "at", "to", "sees", "clear"}  # of ai-behavior-design's check
BRIDGE_ONLY_EVENTS = {"audio_out"}  # measured by the bridge; a game may not report them


class Outcome(Exception):
    def __init__(self, result: str, reason: str, **detail):
        super().__init__(reason)
        self.result = result
        self.reason = reason
        self.detail = detail


class Stuck(Exception):
    def __init__(self, where: str, reason: str):
        super().__init__(reason)
        self.where = where
        self.reason = reason


def matches(state: dict, wanted: dict) -> bool:
    return all(state.get(key) == value for key, value in wanted.items())


def with_open_menu(state: dict) -> dict:
    """ForjIA Engine stops the rules while one of its menus is open, so what they last said of the
    screen is old: the menu itself says which screen and item the player sees."""
    if not state.get("menu.name"):
        return state
    return {**state, "ui.screen": state["menu.name"], "ui.focus": state.get("menu.chosen")}


class Player:
    """The low level of the bot: one tick at a time, with all it sees and hears in the log."""

    def __init__(self, session, route: dict, out: Path, run_id: str = "run-1"):
        self.session = session
        self.route = route
        self.out = out
        self.run_id = run_id
        self.fps = int(route["fps"])
        self.frames = int(route["frames_per_tick"])
        self.dt = self.frames / self.fps
        self.rng = random.Random(route["seed"])
        self.state: dict = {}
        self.targets: dict = {}
        self.t = 0.0
        self.deaths = 0
        # The fail-first player loses on purpose, and a fall or a delayed blow lands a bit later.
        self.losing, self.loss_lands_by, self.planned_deaths = False, -1.0, 0
        self.cheats = False
        self.audio: dict = {"measured": False}
        self.audio_states: dict[str, dict[str, float]] = {}
        self.heard: dict[str, float] = {}
        self.held: dict[str, float] = {}
        self.axes: dict[str, list[float]] = {}
        self.directions: list[tuple[str, list[float]]] = []
        self.movable: list[bool] = []
        self.captures: list[str] = []
        self.responses: list[dict] = []
        self.unreachable: list[str] = []
        self.untouched: list[str] = []
        self.step_index: int | None = None
        self.step_op: str | None = None
        self.log_handle = None
        self.game_state = None
        # A route with goal_at "end" (a test case) may only win after every step passed.
        self.goal_armed = route.get("goal_at", "any") != "end"

    def log(self, event: str, **fields) -> None:
        record = {"event": event, "run": self.run_id, "t": round(self.t, 3), **fields}
        self.log_handle.write(json.dumps(record) + "\n")

    def tick(self, hold: dict[str, float] | None = None,
             axes: dict[str, list[float]] | None = None, capture: str | None = None,
             frame_dt: float | None = None, frames: int | None = None) -> dict:
        hold = hold or {}
        axes = axes or {}
        if hold != self.held or axes != self.axes:
            for action in sorted(set(hold) - set(self.held)):
                self.log("action", action=action)
            for action in sorted(set(axes) - set(self.axes)):
                self.log("action", action=action, value=axes[action])
        self.held, self.axes = hold, axes
        reply = self.session.step(frames or self.frames, hold, axes, capture, frame_dt)
        self.t = float(reply.get("t", self.t + self.dt))
        self.state = with_open_menu(reply.get("state") or {})
        self.targets = reply.get("targets") or {}
        self._hear(reply.get("audio"))
        self._note_state()  # before the events: a new state and its music start together
        self._note_characters()
        for event in reply.get("events") or []:
            if isinstance(event, dict) and isinstance(event.get("event"), str) \
                    and event["event"] not in BRIDGE_ONLY_EVENTS:
                self.log(**{k: v for k, v in event.items() if k not in ("run", "t")})
        self._watch()
        self._note_untouched(reply.get("untouched"))
        return reply

    def _note_untouched(self, missed) -> None:
        """A touch control whose target has no place on the screen now. A route that names it
        fails there; a random or single run goes on, as a player who sees no such button."""
        if not isinstance(missed, dict):
            return
        control, reason = str(missed.get("control")), str(missed.get("why"))
        fails = self.route["policy"] in ("scripted", "explore")
        if fails or control not in self.untouched:
            self.log("stuck" if fails else "untouched", where=control, reason=reason)
        if fails:
            raise Outcome("stuck", f"cannot press '{control}': {reason}", where=control)
        if control not in self.untouched:
            self.untouched.append(control)

    def _hear(self, audio) -> None:
        """Keep the bridge's latest measure of the sound the game really played."""
        if not isinstance(audio, dict) or audio.get("measured") is not True:
            return
        measure = {"measured": True}
        for key in AUDIO_KEYS:
            value = audio.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool) \
                    and math.isfinite(value) and value >= 0:
                measure[key] = round(float(value), 3)
        last = self.audio
        if last.get("measured") and isinstance(audio.get("wall"), (int, float)):
            name = self._screen()
            seen = max(float(audio["wall"]) - float(last.get("wall", 0.0)), 0.0)
            heard = max(measure.get("audible_s", 0.0) - last.get("audible_s", 0.0), 0.0)
            if name is not None:
                row = self.audio_states.setdefault(name, {"seen_s": 0.0, "audible_s": 0.0})
                # The probe measures now and then and the bot ticks often, so what was heard over
                # many ticks arrives in one: only the sum may not pass the time seen.
                self.heard[name] = self.heard.get(name, 0.0) + heard
                row["seen_s"] = round(row["seen_s"] + seen, 3)
                row["audible_s"] = round(min(self.heard[name], row["seen_s"]), 3)
        if isinstance(audio.get("wall"), (int, float)) and math.isfinite(audio["wall"]):
            measure["wall"] = round(float(audio["wall"]), 3)
        measure["states"] = self.audio_states
        self.audio = measure

    def _screen(self) -> str | None:
        """The screen or state the player sees: a menu screen, else the game state."""
        screen = self.state.get("ui.screen")
        if isinstance(screen, str) and screen and screen != "gameplay":
            return screen
        state = self.state.get("game.state")
        if isinstance(state, str) and state:
            return state
        return screen if isinstance(screen, str) and screen else None

    def _note_state(self) -> None:
        current = self.state.get("game.state")
        if current is not None and current != self.game_state:
            self.game_state = current
            self.log("state", state=current)

    def _note_characters(self) -> None:
        """What each character does (`npc.<id>.<field>` in the state), for check_ai_run.py."""
        seen: dict[str, dict] = {}
        for key, value in self.state.items():
            who, _, field = key.removeprefix("npc.").rpartition(".")
            if key.startswith("npc.") and who and field in CHARACTER_FIELDS and value is not None:
                seen.setdefault(who, {})[field] = value
        for who, fields in sorted(seen.items()):
            self.log("npc", id=who, **fields)

    def _watch(self) -> None:
        if self.state.get("debug.cheats") is True:
            self.cheats = True
        if self.state.get("player.dead") is True and not getattr(self, "_dead", False):
            self._dead = True
            self.deaths += 1
            self.log("fail", what="death", room=self.state.get("room.id"))
            if self.losing or self.t <= self.loss_lands_by:  # the point of this player
                self.planned_deaths += 1
            if self.deaths - self.planned_deaths > int(self.route["allow_deaths"]):
                raise Outcome("lose", "the player died", position=self.position())
        elif self.state.get("player.dead") is not True:
            self._dead = False
        if self.goal_armed and matches(self.state, self.route["goal"]):
            raise Outcome("win", "goal reached")
        if self.t >= float(self.route["timeout_s"]):
            if self.losing:
                raise Outcome("error", "bot.fail never ended: the planned failure took the whole "
                              "run, so nothing after it was measured")
            raise Outcome("timeout", f"the goal was not reached in {self.route['timeout_s']} s")

    def ticks(self, seconds: float) -> int:
        return max(1, math.ceil(seconds / self.dt - 1e-6))  # 0.3 s of 0.1 s ticks is 3, not 4

    def idle(self, seconds: float) -> None:
        for _ in range(self.ticks(seconds)):
            self.tick()

    def position(self) -> list[float] | None:
        return position_of(self.state)
