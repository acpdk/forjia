"""The bot: plays a route through the game's own controls and reports what happened.

One brain for every engine. At the first step that walks it learns which way each move control
goes (calibration: press each for a moment and watch the player), then steers toward targets by
holding the controls that point that way, notices when it stops getting closer (stuck), talks to
NPCs by pressing the interact control until the dialogue closes, and stops on the goal, a death, a
stuck place or the time limit. Every tick is logged in the bot-run JSONL format of
`find-the-fun`, and the outcome goes to result.json.

Sound heard: a bridge that measures the game's real audio output (web, Godot, Unity) sends
`audio` on each tick: {"measured": true, "peak", "max_peak", "audible_s", "longest_s", "wall"},
where `audible_s` counts real seconds with sound above the silence floor, `longest_s` is the
longest such stretch, and `wall` is real seconds since the bridge started listening. The bot
splits the growth of `audible_s` and `wall` between ticks by the screen or state on show
(`ui.screen` when it is not "gameplay", else `game.state`), so result.json's `audio_out` also has
`states`: {name: {"seen_s", "audible_s"}}. The last measure goes to result.json as `audio_out`
and to the log as one `audio_out` event with `"source": "bridge"`. The game cannot write it:
game events named `audio_out` are dropped.
"""

from __future__ import annotations

import contextlib
import fnmatch
import itertools
import json
import math
import random
import statistics
from pathlib import Path

from forjia.play.route import (
    ADVISED,
    RESPONSE_FRAMES,
    WALK_OPS,
    held_controls,
    touch_controls,
)
from forjia.play.session import BridgeError

CALIBRATE_S = 0.3
MOVE_SHARE = 0.35          # a control helps when it points within ~70 degrees of the target
MIN_STEP = 1e-3
UNSTICK_TRIES = 2
DIALOGUE_PRESSES = 60
# Seconds between drawn frames on real screens: a 60 Hz one with a clock that wavers, then a
# 144 Hz one capped at 60 (every second or third refresh). Lockstep alone never shows them.
SCREEN_FRAMES = (0.0162, 0.0171, 0.0169, 0.0159, 0.0174, 2 / 144, 3 / 144, 2 / 144, 3 / 144)
SMOOTH_SETTLE_S = 0.5      # the player reaches full speed first
SMOOTH_LIMIT = 0.25        # a frame this far from the usual speed is seen as a tremble
SETTLE_S = 3.0
LOSS_LANDS_S = 3.0         # a death this soon after the plan belongs to it (common practice)
STILL_FRAMES = 6           # a state key that changes by itself in these measures no control
AUDIO_KEYS = ("peak", "max_peak", "audible_s", "longest_s", "sources")
BRIDGE_ONLY_EVENTS = {"audio_out"}  # measured by the bridge; a game may not report them
RESULTS = {"win": "win", "lose": "lose", "timeout": "timeout", "stuck": "quit", "error": "quit"}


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


def position_of(state: dict) -> list[float] | None:
    value = state.get("player.position")
    if isinstance(value, list) and len(value) in (2, 3):
        return [float(v) for v in value]
    axes = [state.get(f"player.{a}") for a in ("x", "y", "z")]
    if axes[0] is None or axes[1] is None:
        return None
    return [float(a) for a in axes if a is not None]


def sub(a: list[float], b: list[float]) -> list[float]:
    return [x - y for x, y in zip(a, b)]


def norm(v: list[float]) -> float:
    return math.sqrt(sum(x * x for x in v))


def unit(v: list[float]) -> list[float]:
    length = norm(v)
    return [x / length for x in v] if length > MIN_STEP else [0.0] * len(v)


def dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def one_finger(hold: dict[str, float]) -> dict[str, float]:
    """The same controls with only the first touch one: the bot has one finger."""
    extra = touch_controls(hold)[1:]
    return {name: value for name, value in hold.items() if name not in extra}


class Bot:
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

    # -- low level ------------------------------------------------------------------------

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
        self.state = reply.get("state") or {}
        self.targets = reply.get("targets") or {}
        self._hear(reply.get("audio"))
        self._note_state()  # before the events: a new state and its music start together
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

    # -- movement -------------------------------------------------------------------------

    def calibrate(self) -> None:
        """Press each move control and record where the player went. Once per run, and not
        before the bot has to walk: a route may start on a title screen."""
        if self.directions:
            return
        move = self.route["controls"]["move"]
        if isinstance(move, dict):
            options = [(f"axis:{v}", v) for v in ([1, 0], [-1, 0], [0, 1], [0, -1])]
        else:
            options = [(name, None) for name in move]
        for name, axis_value in options:
            start = self.position()
            if start is None:
                raise Outcome("error", "the game reports no player.position; add it to "
                              "forjia_state() (playthrough-bot, The bridge)")
            for _ in range(self.ticks(CALIBRATE_S)):
                if axis_value is None:
                    self.tick(hold={name: 1.0})
                else:
                    self.tick(axes={move["axis"]: axis_value})
            self.tick()
            delta = sub(self.position() or start, start)
            if norm(delta) > MIN_STEP:
                self.directions.append((name, unit(delta)))
        if not self.directions:
            raise Outcome("error", "no move control moved the player during calibration; "
                          "check controls.move and that the player can move when "
                          "the first step that walks begins")
        size = len(self.directions[0][1])
        self.movable = [any(abs(d[i]) > MOVE_SHARE for _, d in self.directions)
                        for i in range(size)]
        self.log("calibrated", directions={n: [round(x, 2) for x in d]
                                           for n, d in self.directions})

    def planar(self, v: list[float]) -> list[float]:
        return [x if self.movable[i] else 0.0 for i, x in enumerate(v)]

    def steer(self, toward: list[float]) -> tuple[dict, dict]:
        """The controls that point toward a direction: the best one, plus a second when both
        help (diagonals)."""
        scored = sorted(((dot(d, toward), name) for name, d in self.directions), reverse=True)
        chosen = [name for score, name in scored[:2] if score > MOVE_SHARE]
        hold, axes = {}, {}
        move = self.route["controls"]["move"]
        for name in chosen:
            if name.startswith("axis:"):
                value = json.loads(name[5:]) if name[5:].startswith("[") else None
                current = axes.get(move["axis"], [0, 0])
                axes[move["axis"]] = [current[0] + value[0], current[1] + value[1]]
            else:
                hold[name] = 1.0
        return one_finger(hold), axes

    def target_position(self, target) -> list[float]:
        if isinstance(target, list):
            return [float(v) for v in target]
        value = self.targets.get(target)
        if not (isinstance(value, list) and len(value) in (2, 3)):
            raise Stuck(str(target), f"target '{target}' is not in forjia_targets()")
        return [float(v) for v in value]

    def go(self, target, reach: float, limit: float) -> None:
        name = target if isinstance(target, str) else json.dumps(target)
        start_t = self.t
        best = math.inf
        best_t = self.t
        tries = 0
        while True:
            here = self.position()
            if here is None:
                raise Outcome("error", "player.position disappeared from the state")
            offset = self.planar(sub(self.target_position(target), here))
            distance = norm(offset)
            if distance <= reach:
                self.tick()
                return
            if distance < best - max(0.05 * reach, MIN_STEP):
                best, best_t = distance, self.t
            if self.t - best_t > float(self.route["stuck_s"]):
                if tries >= UNSTICK_TRIES:
                    raise Stuck(name, f"no closer to {name} for {self.route['stuck_s']} s "
                                f"({distance:.2f} away)")
                tries += 1
                self.unstick(offset)
                best, best_t = distance, self.t
                continue
            if self.t - start_t > limit:
                raise Stuck(name, f"did not reach {name} in {limit:.0f} s")
            hold, axes = self.steer(unit(offset))
            if not hold and not axes:
                raise Stuck(name, f"no control moves toward {name}")
            self.tick(hold=hold, axes=axes)

    def unstick(self, offset: list[float]) -> None:
        """Jump if the game has a jump, else side-step, then carry on."""
        jump = self.route["controls"].get("jump")
        side = [d for _, d in self.directions if abs(dot(d, unit(offset))) < MOVE_SHARE]
        if jump:
            hold, axes = self.steer(unit(offset))
            self.tick(hold=one_finger({jump: 1.0, **hold}), axes=axes)
            for _ in range(self.ticks(0.4)):
                self.tick(hold=hold, axes=axes)
        if side:
            hold, axes = self.steer(self.rng.choice(side))
            for _ in range(self.ticks(0.5)):
                self.tick(hold=hold, axes=axes)

    # -- steps ----------------------------------------------------------------------------

    def press(self, action: str) -> None:
        self.tick(hold={action: 1.0})
        self.tick()

    def sequence(self, parts: list) -> None:
        """Holds one after another with nothing released between them unless a part leaves it
        out: a run with jumps in it, or the recorded input of another player."""
        for held, seconds in parts:
            for _ in range(self.ticks(float(seconds))):
                self.tick(hold=dict.fromkeys(held_controls(held), 1.0))
        self.tick()

    def smooth(self, arg: list, name: str) -> None:
        """Holds the controls with the uneven frames of a real screen and measures where the
        player is drawn: its speed on screen must not change from one frame to the next."""
        held = dict.fromkeys(held_controls(arg[0]), 1.0)
        points, count, start = [], 0, self.t
        while self.t - start < SMOOTH_SETTLE_S + float(arg[1]):
            dt = SCREEN_FRAMES[count % len(SCREEN_FRAMES)]
            drawn = self.tick(hold=held, frame_dt=dt).get("drawn")
            count += 1
            if not isinstance(drawn, list) or not drawn:
                raise Stuck(name, "the game has no frame(dt) hook that returns where the player "
                            "is drawn (playthrough-bot, The bridge)")
            points.append((dt, [float(v) for v in drawn], self.t - start))
        speeds = [norm(sub(b[1], a[1])) / b[0] for a, b in itertools.pairwise(points)
                  if a[2] >= SMOOTH_SETTLE_S]
        usual = statistics.median(speeds) if speeds else 0.0
        if usual < MIN_STEP:
            raise Stuck(name, "the player did not move while the movement was measured")
        worst = max(abs(speed - usual) / usual for speed in speeds)
        self.log("smooth", usual_speed=round(usual, 3), worst=round(worst, 3))
        self.tick()
        if worst > SMOOTH_LIMIT:
            raise Stuck(name, f"the player trembles while moving: its speed on screen changes by "
                        f"{worst:.0%} between frames; draw it between its last two steps")

    def response(self, arg: list, name: str) -> None:
        """Presses the control and counts the game's frames until the state key changes: the part
        of the input latency that the game's own code adds, the same on every computer."""
        held, key = held_controls(arg[0]), arg[1]
        limit = arg[2] if len(arg) == 3 else RESPONSE_FRAMES
        self.tick(frames=1)  # lets go of the controls of the step before
        before = self.state.get(key)
        if key not in self.state:
            raise Stuck(name, f"the state has no key '{key}'")
        for _ in range(STILL_FRAMES):
            self.tick(frames=1)
            if self.state.get(key) != before:
                raise Stuck(name, f"'{key}' changes with nothing pressed, so it cannot show when "
                            "the game answers; use a key that only this control changes, or wait "
                            "until the player stands still")
        frames = 0
        while self.state.get(key) == before and frames < limit:
            self.tick(hold=dict.fromkeys(held, 1.0), frames=1)
            frames += 1
        answered = self.state.get(key) != before
        row = {"control": held, "key": key, "frames": frames if answered else None,
               "limit": limit}
        self.responses.append(row)
        self.log("response", **row)
        self.tick()
        if not answered:
            raise Stuck(name, f"'{key}' did not change within {limit} frames of pressing "
                        f"{' + '.join(held)}: the player feels that delay; read the input before "
                        "the rules run, in the same frame, and start the action at once")

    def talk(self, target, reach: float, limit: float) -> None:
        self.go(target, reach, limit)
        interact = self.route["controls"]["interact"]
        self.press(interact)
        if "dialogue.open" not in self.state:
            return
        presses = 0
        while self.state.get("dialogue.open") is True:
            if presses >= DIALOGUE_PRESSES:
                raise Stuck(str(target), f"the dialogue with {target} never closed")
            self.idle(0.2)
            self.press(interact)
            presses += 1

    def wait(self, wanted: dict, limit: float, name: str) -> None:
        start = self.t
        while not matches(self.state, wanted):
            if self.t - start > limit:
                raise Stuck(name, f"waited {limit:.0f} s for {json.dumps(wanted)}")
            self.tick()

    def capture(self, name: str) -> None:
        if not self.session.hello.get("capture"):
            self.log("capture", name=name, skipped="the game runs without rendering")
            return
        path = (self.out / "captures" / f"{name}.png").resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        reply = self.tick(capture=str(path))
        if reply.get("captured"):
            self.captures.append(str(path))
            self.log("capture", name=name, file=str(path))
            if reply.get("ui"):
                path.with_suffix(".ui.json").write_text(json.dumps(reply["ui"]), encoding="utf-8")

    def explore(self, talk: list[str], skip: list[str], reach: float) -> None:
        visited: set[str] = set()
        while True:
            here = self.position() or []
            options = [(norm(self.planar(sub(self.target_position(t), here))), t)
                       for t in sorted(self.targets)
                       if t not in visited and t not in self.unreachable
                       and not any(fnmatch.fnmatch(t, p) for p in skip)]
            if not options:
                break
            _, target = min(options)
            visited.add(target)
            try:
                limit = float(self.route["timeout_s"])
                if any(fnmatch.fnmatch(target, p) for p in talk):
                    self.talk(target, reach, limit)
                else:
                    self.go(target, reach, limit)
                self.log("success", what=f"reached {target}")
            except Stuck as stuck:
                self.unreachable.append(target)
                self.log("stuck", where=stuck.where, reason=stuck.reason,
                         room=self.state.get("room.id"))
        raise Stuck("explore", "visited every reachable target and the goal is not reached"
                    + (f"; unreachable: {', '.join(self.unreachable)}" if self.unreachable
                       else ""))

    def random_play(self) -> None:
        names = sorted(self._control_names())
        while True:
            if self.directions and self.targets and (self.rng.random() < 0.5 or not names):
                target = self.rng.choice(sorted(self.targets))
                hold, axes = self.steer(unit(self.planar(sub(self.target_position(target),
                                                             self.position() or [0, 0]))))
            elif names:
                hold, axes = {self.rng.choice(names): 1.0}, {}
            else:  # only an axis moves the player: push it any way that works
                hold, axes = self.steer(self.rng.choice(self.directions)[1])
            if touch_controls(hold) and touch_controls(self.held) and self.rng.random() < 0.5:
                self.tick()  # half the time a new tap, half the time a drag
            for _ in range(self.ticks(0.5)):
                self.tick(hold=hold, axes=axes)

    def advised(self, key: str) -> list[str] | str:
        """The controls the game's hook advises now: a name to tap, a list to hold for one tick, or
        an empty text or list for none."""
        advice = self.state.get(key)
        names = advice if isinstance(advice, list) else [advice] if advice else []
        if not isinstance(advice, str | list) or not all(isinstance(n, str) for n in names):
            raise Outcome("error", f"the game's hooks report no {key}: the control that player "
                          "presses now, a list to hold, or an empty text to wait")
        unknown = [n for n in names if n not in self._control_names()]
        if unknown:
            raise Outcome("error", f"{key} advises {unknown[0]!r}, which is not a control of the "
                          "route")
        return advice

    def greedy(self, key: str = "bot.greedy") -> None:
        """Press what the hook advises; now and then slip and press another control (or none, in a
        game with a single one), so that each seed is another player."""
        while True:
            advice = self.advised(key)
            if self.losing and advice == "":
                return
            if advice and self.rng.random() < float(self.route["slips"]):
                others = sorted(self._control_names().difference(
                    [advice] if isinstance(advice, str) else advice))
                advice = self.rng.choice(others) if others else []
            if advice and isinstance(advice, str):
                self.press(advice)
            else:
                self.tick(hold=one_finger(dict.fromkeys(advice or [], 1.0)))

    def single(self, action: str) -> None:
        self.idle(self.rng.random())  # each seed starts at another moment
        while True:
            self.press(action)

    def _control_names(self) -> set[str]:
        names = set()
        for key, value in self.route["controls"].items():
            if key == "move" and isinstance(value, dict):
                continue
            names.update(value if isinstance(value, list) else [value])
        return names

    def run_steps(self) -> None:
        for index, step in enumerate(self.route.get("steps", [])):
            op = next(k for k in step if k not in ("timeout_s", "reach", "note"))
            self.step_index, self.step_op = index, op
            arg = step[op]
            reach = float(step.get("reach", self.route["reach"]))
            limit = float(step.get("timeout_s", self.route["timeout_s"]))
            self.log("step", index=index + 1, op=op, arg=arg)
            if op in WALK_OPS:
                self.calibrate()
            if op == "go":
                self.go(arg, reach, limit)
            elif op == "talk":
                self.talk(arg, reach, limit)
            elif op == "press":
                self.press(arg)
            elif op == "hold":
                for _ in range(self.ticks(float(arg[1]))):
                    self.tick(hold=dict.fromkeys(held_controls(arg[0]), 1.0))
                self.tick()
            elif op == "sequence":
                self.sequence(arg)
            elif op == "smooth":
                self.smooth(arg, f"step {index + 1}")
            elif op == "response":
                self.response(arg, f"step {index + 1}")
            elif op == "wait":
                self.wait(arg, limit, f"step {index + 1}")
            elif op == "expect":
                if not matches(self.state, arg):
                    raise Stuck(f"step {index + 1}", f"expected {json.dumps(arg)}, state has "
                                + json.dumps({k: self.state.get(k) for k in arg}))
            elif op == "capture":
                self.capture(arg)
            elif op == "explore":
                self.explore(arg.get("talk", []), arg.get("skip", []), reach)
        self.step_index = self.step_op = None
        self.goal_armed = True
        self.idle(SETTLE_S)
        raise Stuck("end of route", "the steps ended and the goal was not reached")

    def play(self) -> None:
        policy = self.route["policy"]
        self.tick()
        # A game that is only touched has no move controls and nothing to learn.
        if policy not in ("scripted", *ADVISED) and "move" in self.route["controls"]:
            self.calibrate()
        if policy == "scripted":
            self.run_steps()
        elif policy == "explore":
            self.explore(["npc:*"], [], float(self.route["reach"]))
        elif policy == "random":
            self.random_play()
        elif policy == "single":
            self.single(self.route["action"])
        else:
            if policy == "rote":
                self.sequence(self.route["opening"])
            elif policy == "fail-first":
                if self.advised("bot.fail") == "":
                    raise Outcome("error", "bot.fail is empty from the start: the game plans no "
                                  "failure, so this run would measure the greedy player")
                self.losing = True
                self.greedy("bot.fail")
                self.losing, self.loss_lands_by = False, self.t + LOSS_LANDS_S
            self.greedy()

    # -- the whole run --------------------------------------------------------------------

    def run(self) -> dict:
        self.out.mkdir(parents=True, exist_ok=True)
        events = self.out / "events.jsonl"
        outcome: Outcome
        with events.open("w", encoding="utf-8") as handle:
            self.log_handle = handle
            repeats = {"repeats": self.route["action"]} if self.route["policy"] == "single" else {}
            self.log("run_start", policy=self.route["policy"], level=self.route["level"], **repeats,
                     actions_available=sorted(self._control_names()))
            try:
                self.play()
                outcome = Outcome("error", "the bot stopped without an outcome")
            except Outcome as done:
                outcome = done
            except Stuck as stuck:
                self.log("stuck", where=stuck.where, reason=stuck.reason,
                         room=self.state.get("room.id"))
                outcome = Outcome("stuck", stuck.reason, where=stuck.where)
            if outcome.result != "win":
                # The game may be gone or past its time limit; the log already says why.
                with contextlib.suppress(Outcome, Stuck, BridgeError):
                    self.capture("_failure")
            self.log("audio_out", source="bridge", **self.audio)
            broken = {"error": True} if outcome.result == "error" else {}
            self.log("run_end", result=RESULTS[outcome.result], reason=outcome.reason, **broken)
        return self.result(outcome, events)

    def result(self, outcome: Outcome, events: Path) -> dict:
        failed_step = None
        if self.step_index is not None and outcome.result != "win":
            failed_step = {"index": self.step_index + 1, "op": self.step_op,
                           "arg": self.route["steps"][self.step_index][self.step_op]}
        position = self.position()
        result = {
            "level": self.route["level"], "start": self.route["start"],
            "policy": self.route["policy"], "engine": self.session.hello.get("engine"),
            "outcome": outcome.result, "passed": outcome.result == "win" and not self.cheats,
            "reason": outcome.reason, "seconds": round(self.t, 2), "deaths": self.deaths,
            "cheats": self.cheats, "failed_step": failed_step,
            "position": [round(v, 2) for v in position] if position else None,
            "unreachable": self.unreachable, "untouched": self.untouched, "captures": self.captures,
            "responses": self.responses,
            "events": str(events), "audio_out": self.audio, **outcome.detail,
        }
        if self.cheats:
            result["reason"] += "; the game reported debug.cheats, so it does not count"
        return result
