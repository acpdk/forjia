"""How the bot moves: calibrating the controls, steering and getting unstuck."""

from __future__ import annotations

import json
import math

from forjia.play.player import Outcome, Player, Stuck
from forjia.play.route import touch_controls
from forjia.play.vectors import MIN_STEP, dot, norm, sub, unit

CALIBRATE_S = 0.3
MOVE_SHARE = 0.35          # a control helps when it points within ~70 degrees of the target
UNSTICK_TRIES = 2
TAKEN_REACH = 2             # a target that goes away this near, in reaches, was taken


def one_finger(hold: dict[str, float]) -> dict[str, float]:
    """The same controls with only the first touch one: the bot has one finger."""
    extra = touch_controls(hold)[1:]
    return {name: value for name, value in hold.items() if name not in extra}


class Walker(Player):
    """The bot on its feet: which way each control goes, and steering by them to a target."""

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
                              "forjia_state(), or call the entity `player` in ForjIA Engine "
                              "(playthrough-bot, The bridge)")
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
            raise Stuck(str(target), f"target '{target}' is not in forjia_targets(); in ForjIA "
                        "Engine an entity with a tag is tag:id")
        return [float(v) for v in value]

    def go(self, target, reach: float, limit: float) -> None:
        name = target if isinstance(target, str) else json.dumps(target)
        start_t = self.t
        best = math.inf
        best_t = self.t
        distance = math.inf
        tries = 0
        while True:
            if distance <= TAKEN_REACH * reach and isinstance(target, str) \
                    and target not in self.targets:
                return  # the player touched it and the game took it away, as with a coin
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
