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
import statistics
from pathlib import Path

from forjia.play.player import Outcome, Stuck, matches
from forjia.play.route import ADVISED, RESPONSE_FRAMES, WALK_OPS, held_controls, touch_controls
from forjia.play.session import BridgeError
from forjia.play.vectors import MIN_STEP, norm, sub, unit
from forjia.play.walker import Walker, one_finger

DIALOGUE_PRESSES = 60

# Seconds between drawn frames on real screens: a 60 Hz one with a clock that wavers, then a
# 144 Hz one capped at 60 (every second or third refresh). Lockstep alone never shows them.
SCREEN_FRAMES = (0.0162, 0.0171, 0.0169, 0.0159, 0.0174, 2 / 144, 3 / 144, 2 / 144, 3 / 144)
SMOOTH_SETTLE_S = 0.5      # the player reaches full speed first
SMOOTH_LIMIT = 0.25        # a frame this far from the usual speed is seen as a tremble
SETTLE_S = 3.0
LOSS_LANDS_S = 3.0         # a death this soon after the plan belongs to it (common practice)
STILL_FRAMES = 6           # a state key that changes by itself in these measures no control
RESULTS = {"win": "win", "lose": "lose", "timeout": "timeout", "stuck": "quit", "error": "quit"}


class Bot(Walker):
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
