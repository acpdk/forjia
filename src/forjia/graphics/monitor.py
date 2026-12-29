"""How busy the computer is during a time: `forjia graphics monitor`, and beside each measure."""

from __future__ import annotations

import threading
import time

from forjia.access import policy
from forjia.env.system import ram_gb
from forjia.envelope import BadInput, Envelope, ok
from forjia.graphics import readings

MAX_SECONDS = 600
STEP_S = 1.0
CARD_VALUES = ("gpu_percent", "vram_used_mb", "celsius", "watts")
HOT_CELSIUS = 85  # common practice: most cards slow down between 83 and 95


def _spread(values: list[float | None]) -> dict | None:
    known = [value for value in values if value is not None]
    if not known:
        return None
    return {"average": round(sum(known) / len(known), 1), "highest": max(known)}


class Watch:
    """Reads in a thread of its own from `with` until its end; `report()` says what it saw."""

    def __init__(self, step: float = STEP_S):
        self.step, self.busy, self.memory, self.seen = step, [], [], []
        self._end = threading.Event()
        self._thread = threading.Thread(target=self._read, daemon=True)

    def __enter__(self) -> Watch:
        self._thread.start()
        return self

    def __exit__(self, *_) -> None:
        self._end.set()
        self._thread.join(timeout=readings.TIMEOUT_S * 2)

    def _read(self) -> None:
        before = readings.processor_times()
        while not self._end.wait(self.step):
            now = readings.processor_times()
            if before and now and now[1] > before[1]:
                share = (now[0] - before[0]) / (now[1] - before[1])
                self.busy.append(round(100 * share, 1))
            elif now is None:
                self.busy.append(readings.macos_processor())
            before = now
            self.memory.append(readings.memory_used_gb())
            self.seen.append(readings.cards())

    def report(self) -> dict:
        first = next((it for it in self.seen if it), [])
        cards = [{"name": card["name"], "driver": card["driver"],
                  "vram_total_mb": card["vram_total_mb"],
                  **{name: _spread([it[place][name] for it in self.seen if len(it) > place])
                     for name in CARD_VALUES}} for place, card in enumerate(first)]
        return {"readings": len(self.seen), "cpu_percent": _spread(self.busy),
                "ram_used_gb": _spread(self.memory), "ram_total_gb": ram_gb(), "cards": cards,
                "of": "the whole computer, not only the game"}


def warnings_of(report: dict) -> list[str]:
    found = [] if report["cards"] else [
        "This system gives no use, memory or temperature of its card (it needs nvidia-smi, the "
        "amdgpu driver of Linux, Windows or macOS)."]
    for card in report["cards"]:
        heat, used, total = card["celsius"], card["vram_used_mb"], card["vram_total_mb"]
        if heat and heat["highest"] >= HOT_CELSIUS:
            found.append(f"{card['name']} reached {heat['highest']:g} °C: it may slow itself down, "
                         "so let it cool before measuring again")
        if used and total and used["highest"] > 0.95 * total:
            found.append(f"{card['name']} has its memory full: textures move to the computer's "
                         "memory and frames take longer")
    return found


def monitor(seconds: float = 5) -> Envelope:
    policy.require("graphics")
    if not 1 <= seconds <= MAX_SECONDS:
        raise BadInput(f"--seconds must be from 1 to {MAX_SECONDS}.")
    with Watch(min(STEP_S, seconds / 2)) as watch:
        time.sleep(seconds)
    report = watch.report()
    card = report["cards"][0] if report["cards"] else None
    busy = card and card["gpu_percent"]
    said = f"{card['name']} at {busy['average']:g} %" if busy else "no reading of the card"
    cpu = report["cpu_percent"]
    return ok(f"In {seconds:g} s: {said}, processor at {cpu['average'] if cpu else '?'} %.", report,
              warnings_of(report))
