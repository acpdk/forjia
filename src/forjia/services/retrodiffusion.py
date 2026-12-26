"""Retro Diffusion: pixel art. https://github.com/Retro-Diffusion/api-examples"""

from __future__ import annotations

import base64
import binascii
import re
import time
import uuid
from pathlib import Path

from forjia.envelope import BadInput, Envelope, failed, ok
from forjia.services import keyed, keys, ledger, origin, web

NAME = "retro-diffusion"
API = "https://api.retrodiffusion.ai/v2"
WAIT_S, POLL_S = 900, 2
PNG, GIF = b"\x89PNG\r\n\x1a\n", b"GIF8"
STYLE_FACTS = ("prompt_style", "min_width", "max_width", "min_height", "max_height",
               "max_number_of_images", "require_input_image", "supports_reference_images",
               "prompt_requirement")
BUSY = ("pending", "running")


def _head(key: str) -> dict[str, str]:
    return {"X-RD-Token": key}


def _balance(key: str) -> web.Answer:
    return web.call(f"{API}/inferences/credits", _head(key))


def connect(wait_s: float, dry_run: bool = False) -> Envelope:
    def check(key: str) -> tuple[str | None, dict]:
        answer = _balance(key)
        if answer.ok:
            return None, {"balance_usd": answer.json().get("balance")}
        return f"Retro Diffusion did not accept it. {answer.error()}", {}

    return keyed.connect(NAME, check, wait_s, dry_run)


def status() -> Envelope:
    answer = _balance(keys.need(NAME))
    usd = answer.json().get("balance")
    if not answer.ok or usd is None:
        return keyed.refused(NAME, "is not ready", answer)
    return ok(f"Retro Diffusion is connected, with {usd:.2f} USD of balance.",
              {"balance_usd": usd, **ledger.totals(ledger.read())})


def options(search: str | None) -> Envelope:
    """The styles this account can use, with their limits."""
    answer = web.call(f"{API}/styles/selector", _head(keys.need(NAME)))
    if not answer.ok:
        return keyed.refused(NAME, "gave no styles", answer)
    styles = [{k: style[k] for k in STYLE_FACTS if k in style}
              for style in answer.json().get("styles", [])
              if not search or search.lower() in str(style).lower()]
    return ok(f"{len(styles)} style(s).", {"styles": styles})


def _picture(file: str) -> str:
    try:
        data = Path(file).read_bytes()
    except OSError as exc:
        raise BadInput(f"Cannot read {file}: {exc}") from exc
    if not data.startswith(PNG):
        raise BadInput(f"Not a PNG picture: {file}")
    return base64.b64encode(data).decode()


def _request(args) -> dict:
    size = re.fullmatch(r"(\d{1,4})x(\d{1,4})", args.size)
    if not size:
        raise BadInput("--size must be WIDTHxHEIGHT in pixels.")
    if args.count < 1:
        raise BadInput("--count must be 1 or more.")
    if args.strength is not None and not (args.input and 0 <= args.strength <= 1):
        raise BadInput("--strength goes from 0 to 1, with --input.")
    body = {"prompt": args.prompt, "prompt_style": args.style, "width": int(size[1]),
            "height": int(size[2]), "num_images": args.count}
    chosen = {"seed": args.seed, "strength": args.strength, "frames_duration": args.frames,
              "extra_prompt": args.extra_prompt}
    body |= {name: value for name, value in chosen.items() if value is not None}
    flags = {"remove_bg": args.transparent, "tile_x": args.tile in ("x", "xy"),
             "tile_y": args.tile in ("y", "xy"), "return_spritesheet": args.sheet}
    body |= {name: True for name, value in flags.items() if value}
    pictures = {"input_image": args.input, "extra_input_image": args.extra_input,
                "input_palette": args.palette}
    body |= {name: _picture(file) for name, file in pictures.items() if file}
    if args.reference:
        body["reference_images"] = [_picture(file) for file in args.reference]
    return body


def make(args) -> Envelope:
    body = _request(args)
    key = keys.need(NAME)
    answer = web.call(f"{API}/inferences", _head(key), {**body, "check_cost": True})
    if not answer.ok:
        return keyed.refused(NAME, "refuses this request; nothing was spent", answer)
    usd = answer.json().get("balance_cost")
    if not isinstance(usd, int | float) or not 0 < usd < float("inf"):
        return failed("Retro Diffusion gives no price for this request, so forjia does not run it.")
    if args.dry_run:
        return keyed.price(NAME, usd, {"style": args.style}, [])
    out = origin.free_place(args.out, (".png", ".gif"))
    # The same key on a second try returns the first task instead of charging again.
    once = str(uuid.uuid4())
    source = {"style": args.style, "size": args.size, "prompt": args.prompt, "seed": args.seed}
    index = ledger.reserve(NAME, usd, {**source, "idempotency_key": once})
    for _ in range(2):
        answer = web.call(f"{API}/inferences", {**_head(key), "Idempotency-Key": once}, body)
        if answer.ok or answer.refused:
            break
    task = answer.json().get("task_id")
    if not answer.ok or not task:
        return keyed.lost(NAME, index, answer, {}, free=answer.refused)
    ledger.settle(index, "started", None, {"task_id": task})
    return _deliver(index, task, key, usd, out, source)


def _wait(task: str, key: str) -> tuple[str, dict, web.Answer]:
    """State, task and last answer. A lost connection is no news about the task: keep asking."""
    deadline = time.monotonic() + WAIT_S
    while True:
        answer = web.call(f"{API}/inferences/tasks/{task}", _head(key))
        data = answer.json()
        state = data.get("status", "")
        waiting = state in BUSY or (not answer.ok and not (
            answer.refused and answer.status != 429))
        if not waiting:
            return state, data, answer
        if time.monotonic() > deadline:
            return "timeout", data, web.Answer(0, problem="it did not finish in time")
        time.sleep(POLL_S)


def _files(result: dict) -> tuple[list[bytes], int]:
    """The pictures, and how many could not be read. Big results come as addresses."""
    found, missing = [], 0
    encoded = result.get("base64_images") or []
    for text in encoded:
        try:
            found.append(base64.b64decode(text.rpartition(",")[2], validate=True))
        except (binascii.Error, ValueError):
            missing += 1
    for url in [] if encoded else result.get("output_urls") or []:
        answer = web.call(url) if str(url).startswith("https://") else web.Answer(0)
        if answer.ok:
            found.append(answer.body)
        else:
            missing += 1
    return found, missing


def _deliver(index: int, task: str, key: str, estimate: float, out: Path,
             source: dict) -> Envelope:
    state, data, answer = _wait(task, key)
    details = {"task_id": task}
    if state == "failed":  # the service gives the money back
        return keyed.lost(NAME, index, answer, details, free=True)
    if state != "succeeded":
        return keyed.lost(NAME, index, answer, details, free=False)
    result = data.get("result") or {}
    cost = result.get("balance_cost")
    usd = cost if isinstance(cost, int | float) else None
    pictures, missing = _files(result)
    names = _names(out, pictures)
    now = ledger.settle(index, "done", usd, {**details, "files": [str(n) for n in names]})
    warnings = []
    if usd is None:
        warnings.append(f"It did not say the cost; the estimate of {estimate} stays in the ledger")
    if (now["left_usd"] or 0) < 0:
        warnings.append("It cost more than its estimate and passed the cap: tell the person")
    tool = f"Retro Diffusion {result.get('model') or ''} {source['style']}"
    records = []
    for name, picture in zip(names, pictures, strict=True):
        origin.write(name, picture)
        records.append(origin.record(name, NAME, tool, usd and round(usd / len(names), 4),
                                     task_id=task, **source))
    paid = {"files": [str(n) for n in names], "records": records, "spent_now_usd": usd,
            "task_id": task, **now}
    if missing or not pictures:
        return failed(f"Retro Diffusion made it, but {missing or 'all'} picture(s) could not be "
                      "read.", paid, warnings, next="The person downloads them from API Activity "
                      "on the site, in the next 24 hours; do not make them again")
    return ok(f"Retro Diffusion made {len(names)} file(s).", paid, warnings)


def _names(out: Path, pictures: list[bytes]) -> list[Path]:
    """One free name for each picture, with the ending its content has."""
    names: list[Path] = []
    for picture in pictures:
        suffix = ".gif" if picture.startswith(GIF) else ".png"
        number, name = 1, out.with_suffix(suffix)
        while name.exists() or name in names:
            number += 1
            name = out.with_name(f"{out.stem}_{number}{suffix}")
        names.append(name)
    return names
