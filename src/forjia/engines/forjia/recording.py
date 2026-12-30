"""A video of a play, picture by picture: every frame is there however slow the computer is."""

from __future__ import annotations

import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from forjia.engines.forjia.game import Answer, ask
from forjia.env.tools import require
from forjia.envelope import BadInput, Envelope, checked
from forjia.proc import run

MAX_PICTURES = 3600
FRAMES_A_SECOND = 30
AT_ONCE = 3  # each one is a program with its own memory in the card
ENCODE_TIMEOUT_S = 900
CODECS = {".mp4": ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac"],
          ".webm": ["-c:v", "libvpx-vp9", "-crf", "24", "-b:v", "0", "-c:a", "libopus"]}


def record(project: Path, program: Path, scene: str, log: str, last_tick: int, rate: int,
           size: tuple[int, int], out: Path, fps: float) -> Envelope:
    codec = CODECS.get(out.suffix.lower())
    if not codec:
        raise BadInput("--out must end in .mp4 or .webm.")
    if any(side % 2 for side in size):
        raise BadInput("A video needs an even width and height.")
    if not 1 <= fps <= rate:
        raise BadInput(f"--fps must be from 1 to {rate}, the ticks of this game in a second.")
    # Whole pictures only: two of the same tick would look like a stop.
    ticks = [round(number * rate / fps) for number in range(int(last_tick * fps / rate) + 1)]
    if len(ticks) > MAX_PICTURES:
        raise BadInput(f"That is {len(ticks)} pictures, over {MAX_PICTURES}: give less --seconds "
                       "or --fps, or shorter --inputs.")
    ffmpeg = require("ffmpeg", "make the video")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="forjia-record-") as folder:
        wrong, card = _pictures(project, program, scene, log, ticks, size, Path(folder))
        if wrong:
            return checked(wrong, "", "The video was not made: a picture failed.", {})
        sound, warnings = _sound(project, program, scene, log, Path(folder) / "sound.wav")
        done = run([ffmpeg, "-v", "error", "-y", "-framerate", f"{fps:g}", "-i",
                    str(Path(folder) / "%06d.png"), *sound, *codec, str(out)],
                   timeout=ENCODE_TIMEOUT_S)
    problems = [] if done.ok else [done.stderr.strip()[-400:] or "ffmpeg failed"]
    return checked(problems, f"Recorded {len(ticks) / fps:.1f} s of {scene} to {out.name}.",
                   "The video was not made.",
                   {"video": str(out), "pictures": len(ticks), "fps": fps, "adapter": card,
                    "sound": bool(sound), "width": size[0], "height": size[1]}, warnings)


def _pictures(project: Path, program: Path, scene: str, log: str, ticks: list[int],
              size: tuple[int, int], folder: Path) -> tuple[list[str], str | None]:
    def draw(item: tuple[int, int]) -> Answer:
        number, tick = item
        return ask(project, program, ["capture", scene, "--inputs", log, "--tick", str(tick),
                                      "--out", str(folder / f"{number:06d}.png"),
                                      "--width", str(size[0]), "--height", str(size[1])])

    first = draw((0, ticks[0]))  # alone: a mistake of the scene is said once
    if not first.ok:
        return first.problems(), None
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for answer in pool.map(draw, enumerate(ticks[1:], 1)):
            if not answer.ok:
                pool.shutdown(cancel_futures=True)
                return answer.problems(), None
    return [], first.data.get("adapter")


def _sound(project: Path, program: Path, scene: str, log: str,
           out: Path) -> tuple[list[str], list[str]]:
    if not (project / "sounds.json").is_file():
        return [], []
    heard = ask(project, program, ["listen", scene, "--inputs", log, "--sounds", "sounds.json",
                                   "--out", str(out)])
    if not heard.ok:
        return [], ["the video has no sound: " + heard.problems()[0]]
    return ["-i", str(out), "-shortest"], []
