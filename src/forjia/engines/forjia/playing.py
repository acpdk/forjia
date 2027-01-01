"""Play the game without a window: run, capture, measure and test."""

from __future__ import annotations

import re
import time
from pathlib import Path

from forjia.engines import speed
from forjia.engines.forjia import recording
from forjia.engines.forjia.files import existing_scene, path_inside, write_json
from forjia.engines.forjia.game import (
    ASK_TIMEOUT_S,
    BUILD_TIMEOUT_S,
    ask,
    built_game,
    cargo,
    write_project_log,
)
from forjia.envelope import EXIT_BAD_INPUT, BadInput, Envelope, checked, failed, ok
from forjia.graphics.card_test import is_software
from forjia.proc import run

DEFAULT_SECONDS = 5
MAX_SECONDS = 3600
CAPTURE_SECONDS = 1
FEW_PICTURES = 200  # with fewer, the slowest 1 % is one or two, and the first one is always slow
PROMISES = "promises.json"  # what must be true in every tick; `run` checks it when it is there
PLAYS = ".forjia/plays"  # what a person played, as input logs
DIRECTED = ("--orders", "--save-inputs")  # options of `play`
PHYSICS = "--physics"  # what is wrong in the physics; engines before 9d6670a refuse it
TESTS_RE = re.compile(r"^test result: \w+\. (\d+) passed; (\d+) failed", re.MULTILINE)
FAILED_RE = re.compile(r"^test (\S+) \.\.\. FAILED", re.MULTILINE)


class Playing:
    """The part of the backend that plays the game."""

    def op_run(self, p: dict) -> Envelope:
        project, scene, program = self._ready(p)
        seconds = _seconds(p, DEFAULT_SECONDS)
        log = self._input_log(project, program, p, seconds)
        shown = [part for name in (p.get("entity") or "").split(",") if name.strip()
                 for part in ("--entity", name.strip())]
        promises = ["--promises", PROMISES] if (project / PROMISES).is_file() else []
        asked = ["run", scene, "--inputs", log, *promises, *shown]
        played = ask(project, program, [*asked, PHYSICS], "run")
        if played.code == EXIT_BAD_INPUT and PHYSICS in played.summary:
            played = ask(project, program, asked, "run")
        problems = played.problems()
        if played.ok:
            repeated = ask(project, program, ["verify", scene, "--inputs", log])
            problems += repeated.problems()
        return checked(problems, f"{scene}: {played.summary}; it plays the same twice.",
                       f"{scene} did not play well.", played.data, played.warnings,
                       next="forjia engine capture" if not problems else None)

    def op_capture(self, p: dict) -> Envelope:
        from forjia.engines.godot.runtime import _resolution, blank_check

        project, scene, program = self._ready(p)
        if p.get("camera"):
            raise BadInput("A scene has one camera; move it in the scene file or in a script.")
        width, height = _resolution(p.get("resolution") or "1280x720")
        out = Path(p.get("out") or project / ".forjia" / "captures" / "capture.png").resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        # With an input log and no --seconds, what is seen at its end.
        ticks = self._ticks(project, program, _seconds(p, CAPTURE_SECONDS))
        log = self._input_log(project, program, p, _seconds(p, CAPTURE_SECONDS))
        if p.get("inputs") and not p.get("seconds"):
            ticks = _last_tick(project / log)
        taken = ask(project, program, ["capture", scene, "--inputs", log, "--tick", str(ticks),
                                       "--out", str(out), "--width", str(width),
                                       "--height", str(height)], "capture")
        problems, blank, unchecked = taken.problems(), None, []
        if taken.ok:
            blank, unchecked = blank_check(out)
            if blank:
                problems.append("the capture is a single flat colour (camera or light missing?)")
        return checked(problems, f"Captured {scene} at tick {taken.data.get('tick')} to "
                       f"{out.name}.", "Capture failed.",
                       {**taken.data, "png": str(out), "blank": blank},
                       [*taken.warnings, *unchecked])

    def op_measure(self, p: dict) -> Envelope:
        from forjia.engines.godot.runtime import _resolution

        project, scene, _ = self._ready(p, compiled=False)
        width, height = _resolution(p.get("resolution") or "1920x1080")
        target = float(p.get("target") or 60)
        if not 1 <= target <= 1000:
            raise BadInput("--target must be from 1 to 1000 frames a second.")
        program = self._program(project, release=True)
        seconds = _seconds(p, CAPTURE_SECONDS)
        log = self._input_log(project, program, p, seconds)
        ticks = self._ticks(project, program, seconds)
        if p.get("inputs") and not p.get("seconds"):
            ticks = _last_tick(project / log)
        size = ["--width", str(width), "--height", str(height)]
        with speed.Resources(project) as used:
            found = ask(project, program, ["measure", scene, "--inputs", log, "--tick",
                                           str(ticks), *size], "measure")
            # And every picture of the log, to find those that take long in one moment only.
            whole = log if p.get("inputs") or p.get("seconds") \
                else self._input_log(project, program, p, DEFAULT_SECONDS)
            play = ask(project, program, ["measure", scene, "--inputs", whole, *size]) \
                if found.ok else found
        problems, warnings = found.problems() or play.problems(), list(found.warnings)
        middle = (found.data.get("milliseconds") or {}).get("middle")
        if found.ok and play.ok:
            found.data["play"] = {name: play.data.get(name) for name in
                                  ("tick", "pictures", "draw_ms", "rules_ms", "late",
                                   "worst")}
            found.data["speed"] = _speed(found.data)
            if (play.data.get("pictures") or 0) < FEW_PICTURES:
                warnings.append(f"only {play.data.get('pictures')} pictures: the 1 % low is the "
                                "slowest one, often the first. Measure a longer play")
        used.add_to(found.data, warnings)
        if middle and middle > 1000 / target:
            problems.append(f"a picture takes {middle} ms, more than the {1000 / target:.1f} ms "
                            f"of {target:g} frames a second")
        card = str(found.data.get("adapter") or "")
        if is_software(card):
            warnings.append(f"measured on {card}, which draws without a graphics card: the times "
                            "say nothing of a real one")
        return checked(problems, f"A picture takes {middle} ms on {card}.",
                       f"The measure reported {len(problems)} problem(s).", found.data, warnings)

    def op_record(self, p: dict) -> Envelope:
        from forjia.engines.godot.runtime import _resolution

        project, scene, _ = self._ready(p, compiled=False)
        size = _resolution(p.get("resolution") or "1280x720")
        out = Path(p.get("out") or project / ".forjia" / "captures" / "play.mp4").resolve()
        # Every picture plays the log from its start, so the fast build.
        program = self._program(project, release=True)
        seconds = _seconds(p, DEFAULT_SECONDS)
        log = self._input_log(project, program, p, seconds)
        rate = self._ticks(project, program, 1)
        last = _last_tick(project / log)
        if p.get("seconds"):
            last = min(last, round(seconds * rate))
        return recording.record(project, program, scene, log, last, rate, size, out,
                                float(p.get("fps") or recording.FRAMES_A_SECOND))

    def op_play(self, p: dict) -> Envelope:
        """How a program such as ForjIA Editor opens the game for a person. It opens
        nothing."""
        project, scene, program = self._ready(p)
        options = run([str(program), "play", "--help"], timeout=ASK_TIMEOUT_S, cwd=project).stdout
        if any(option not in options for option in DIRECTED):
            return failed("The engine of this game is older than what lets another program pause a "
                          "play and keep it: use a newer version (engine-forjia, Changing the "
                          "engine's version).")
        sounds = ["--sounds", "sounds.json"] if (project / "sounds.json").is_file() else []
        files = [scene, "--bindings", "bindings.json", *sounds]
        checked_files = ask(project, program, ["check", *files])
        if not checked_files.ok:
            return checked(checked_files.problems(), "",
                           "The game has mistakes, so it cannot be played.", {})
        inputs = f"{PLAYS}/{time.strftime('%Y%m%d-%H%M%S')}.json"
        (project / PLAYS).mkdir(parents=True, exist_ok=True)
        return ok(f"{scene} is ready to be played.",
                  {"folder": str(project), "program": str(program), "inputs": inputs,
                   "play": ["play", *files, "--orders", "--save-inputs", inputs],
                   "repeat": ["run", scene, "--inputs", inputs]})

    def op_test(self, p: dict) -> Envelope:
        project = self._game()
        args = [cargo("run the tests"), "test", *([p["suite"]] if p.get("suite") else [])]
        result = run(args, timeout=BUILD_TIMEOUT_S, cwd=project)
        counts = [(int(m[1]), int(m[2])) for m in TESTS_RE.finditer(result.stdout)]
        passed, wrong = (sum(column) for column in zip(*counts, strict=True)) if counts else (0, 0)
        names = FAILED_RE.findall(result.stdout)
        errors = [line for line in result.stderr.splitlines() if line.startswith("error")]
        problems = [f"{name} failed" for name in names] or ([] if result.ok else errors)
        log = write_project_log(project, "test", problems, result.output)
        data = {"runner": "cargo test", "total": passed + wrong, "passed": passed, "failed": wrong,
                "exit_code": result.returncode, "problems": problems, "log": log}
        if result.ok and passed and not wrong:
            return ok(f"cargo test: {passed} tests passed.", data)
        reason = "no tests found" if result.ok else f"exit {result.returncode}"
        return failed(f"cargo test: tests failed ({reason}).", data)

    # ------------------------------------------------------------------ helpers

    def _program(self, project: Path, release: bool = False) -> Path:
        return built_game(project, release)

    def _ready(self, p: dict, compiled: bool = True) -> tuple[Path, str, Path | None]:
        project = self._game()
        scene = f"scenes/{existing_scene(project, p.get('scene')).name}"
        return project, scene, self._program(project) if compiled else None

    @staticmethod
    def _ticks(project: Path, program: Path, seconds: float) -> int:
        rate = ask(project, program, ["schema", "input"]).data.get("ticks_per_second") or 120
        return max(1, round(seconds * rate))

    def _input_log(self, project: Path, program: Path, p: dict, seconds: float) -> str:
        """The input log of --inputs, or one in which nobody touches anything."""
        if p.get("inputs"):
            path = path_inside(project, p["inputs"])
            if not path.is_file():
                raise BadInput(f"--inputs not found: {p['inputs']}")
            return path.relative_to(project.resolve()).as_posix()
        path = project / ".forjia" / "cache" / "idle.json"
        write_json(path, {"format": 1, "ticks": self._ticks(project, program, seconds),
                          "spans": []})
        return path.relative_to(project).as_posix()


def _speed(data: dict) -> dict:
    """The clock of the card says its part; the rules and the rest of a picture are of the
    processor."""
    whole, play = data["milliseconds"]["middle"], data["play"]
    card = next((it["ms"] for it in data.get("milliseconds_on_card")
                 or [] if it.get("part") == "all"), None)
    # A picture waits for the rules of every tick since the one before.
    each = play["tick"] / max(1, play["pictures"] or 1)
    rules = ((play["rules_ms"] or {}).get("middle") or 0) * each
    draw = play["draw_ms"] or {"middle": whole, "percentile_99": whole}
    cpu = None if card is None else round(max(0.0, whole - card) + rules, 2)
    slowest = round(max(draw["percentile_99"], whole) + rules, 2)
    return speed.speed(str(data.get("adapter") or ""), round(draw["middle"] + rules, 2), slowest,
                       slowest, cpu, card)


def _seconds(p: dict, default: float) -> float:
    seconds = float(p.get("seconds") or default)
    if not 0 < seconds <= MAX_SECONDS:
        raise BadInput(f"--seconds must be more than 0 and at most {MAX_SECONDS}.")
    return seconds


def _last_tick(log: Path) -> int:
    from forjia.engines.forjia.files import read_json

    ticks = read_json(log).get("ticks")
    return ticks if isinstance(ticks, int) else 1
