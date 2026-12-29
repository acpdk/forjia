"""What a measure means: the slowest frames, what holds them back, and which settings fit a target.

Every engine that measures gives the same `speed`, so its numbers compare and `profile` needs no
code of its own in each engine.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from forjia.access import policy
from forjia.envelope import BadInput, Envelope, failed, ok
from forjia.graphics.card_test import is_software
from forjia.graphics.monitor import Watch, warnings_of

RESOLUTIONS = ("1280x720", "1920x1080", "2560x1440", "3840x2160")
TARGETS = (30, 60, 120)
# common practice: a frame that fills its whole time misses it as soon as anything else happens
SPARE = 0.15
LIKE = 0.10  # closer than this, neither the processor nor the card is the one that waits
PARTS_SHOWN = 5
COMPARED = ("fps", "low_1_fps", "work_ms", "cpu_ms", "gpu_ms", "vram_mb")


def per_second(ms: float | None) -> float | None:
    return round(1000 / ms, 1) if ms else None


def bottleneck(cpu_ms: float | None, gpu_ms: float | None) -> str:
    """Which one the other waits for, whether or not the game is fast enough."""
    if cpu_ms is None or gpu_ms is None:
        return "unknown"
    if abs(cpu_ms - gpu_ms) <= LIKE * max(cpu_ms, gpu_ms):
        return "both"
    return "cpu" if cpu_ms > gpu_ms else "gpu"


def speed(card: str, frame_ms: float | None, slowest_1_ms: float | None, work_ms: float | None,
          cpu_ms: float | None, gpu_ms: float | None) -> dict:
    """`slowest_1_ms`: 99 of 100 frames take less, so its inverse is the 1 % low. `work_ms`: what
    those frames cost without waiting for the screen."""
    return {"card": card, "hardware": bool(card) and not is_software(card),
            "fps": per_second(frame_ms), "low_1_fps": per_second(slowest_1_ms),
            "work_ms": work_ms, "cpu_ms": cpu_ms, "gpu_ms": gpu_ms,
            "bottleneck": bottleneck(cpu_ms, gpu_ms)}


class Resources:
    """Use of the computer during a measure, when the person allows to read it."""

    def __init__(self, project: Path):
        self.watch = None if "graphics" in policy.denials(project) else Watch()

    def __enter__(self) -> Resources:
        if self.watch:
            self.watch.__enter__()
        return self

    def __exit__(self, *error) -> None:
        if self.watch:
            self.watch.__exit__(*error)

    def add_to(self, data: dict, warnings: list[str]) -> None:
        report = self.watch.report() if self.watch else None
        if report and report["readings"]:  # a short measure ends before the first one
            data["resources"] = report
            warnings += [line for line in warnings_of(report) if report["cards"]]


FULL_HD = "1920x1080"  # what every backend measures when nobody says a size


def _numbers(data: dict) -> dict:
    found = {name: data["speed"].get(name) for name in COMPARED if name != "vram_mb"}
    cards = (data.get("resources") or {}).get("cards") or [{}]
    return {**found, "vram_mb": (cards[0].get("vram_used_mb") or {}).get("highest")}


def keep_and_compare(envelope: Envelope, p: dict) -> Envelope:
    """--save FILE keeps the numbers of this measure; --baseline FILE compares with kept ones."""
    if "speed" not in envelope.data:
        return envelope
    now = {"numbers": _numbers(envelope.data), "card": envelope.data["speed"]["card"],
           "resolution": p.get("resolution") or envelope.data.get("resolution") or FULL_HD}
    if p.get("baseline"):
        try:
            before = json.loads(Path(p["baseline"]).read_text(encoding="utf-8"))
            old = before["numbers"]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise BadInput(f"--baseline {p['baseline']} is not a file that --save wrote.") from exc
        envelope.data["compared"] = {
            name: {"before": old.get(name), "now": value, "change": round(value - old[name], 2)}
            for name, value in now["numbers"].items()
            if value is not None and old.get(name) is not None}
        if (before.get("card"), before.get("resolution")) != (now["card"], now["resolution"]):
            envelope.warnings.append("The baseline is of another card or resolution, so the "
                                     "change is not of the game alone")
    if p.get("save"):
        path = Path(p["save"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(now, indent=2), encoding="utf-8")
    return envelope


def _asked(p: dict) -> tuple[list[str], list[float]]:
    sizes = [part.strip() for part in p["resolution"].split(",")] if p.get("resolution") \
        else list(RESOLUTIONS)
    targets = [float(p["target"])] if p.get("target") else [float(it) for it in TARGETS]
    if not all(1 <= target <= 1000 for target in targets):
        raise BadInput("--target must be from 1 to 1000 frames a second.")
    return sorted(sizes, key=lambda size: [int(n) for n in size.split("x")]
                  if size.replace("x", "", 1).isdigit() else [0]), targets


def _fits(work_ms: float, target: float) -> bool:
    return work_ms * (1 + SPARE) <= 1000 / target


def _dearest(data: dict) -> list[dict]:
    """What the picture would save without each of its parts, when the engine says it."""
    whole = (data.get("milliseconds") or {}).get("middle")
    without = data.get("milliseconds_without") or {}
    if not whole:
        return []
    saved = [{"part": name, "saves_ms": round(whole - ms, 2)} for name, ms in without.items()]
    return sorted((it for it in saved if it["saves_ms"] > LIKE * whole),
                  key=lambda it: -it["saves_ms"])[:PARTS_SHOWN]


def profile(measure: Callable[[dict], Envelope], p: dict) -> Envelope:
    """Measure one view at several resolutions, and say which fits each target."""
    sizes, targets = _asked(p)
    rows, found, dearest = [], Envelope(True, ""), []
    for size in sizes:
        # A target of 1: here a slow picture is an answer and not a failure.
        found = measure({**p, "resolution": size, "target": 1})
        if found.data.get("access") in ("manual", "computer-use"):
            return found
        now = found.data.get("speed")
        if not found.ok or not now or not now["work_ms"]:
            if rows:
                break
            return failed(f"Nothing could be measured at {size}.", found.data, found.warnings,
                          found.next)
        if not now["hardware"]:
            return failed(f"No profile: {now['card'] or 'the browser'} draws without a graphics "
                          "card, and its times say nothing of a real one.", {"speed": now},
                          found.warnings, next="forjia graphics test")
        rows.append({"resolution": size, **now,
                     "fits": [target for target in targets if _fits(now["work_ms"], target)]})
        dearest = dearest or _dearest(found.data)
        if not rows[-1]["fits"]:
            break  # a larger one is slower
    best = {f"{target:g}": next((row["resolution"] for row in reversed(rows)
                                 if target in row["fits"]), None) for target in targets}
    data = {"card": rows[0]["card"], "measured": rows, "profiles": best, "dearest_parts": dearest,
            "spare": SPARE, "of": "one view on this computer: measure the heaviest one, and each "
                                  "kind of computer that the game is for"}
    missed = [target for target, size in best.items() if not size]
    said = "; ".join(f"{target} fps: {size or 'at none of them'}" for target, size in best.items())
    warnings = found.warnings if not found.ok else []
    if missed:
        slow = rows[0]["bottleneck"]
        warnings.append(f"{', '.join(missed)} fps do not fit even at {rows[0]['resolution']}: "
                        + {"cpu": "the processor is what is slow, so a smaller picture does not "
                                  "help", "gpu": "the card is what is slow: start with "
                                                 "dearest_parts"}.get(slow, "see measured"))
    return ok(f"Largest resolution that fits. {said}.", data, warnings,
              next="skill gpu-profiling: write the settings of each profile in the game")
