"""`forjia graphics test`: which graphics APIs of this computer run on a real card."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from forjia.access import policy
from forjia.env import gpu
from forjia.env.system import os_name
from forjia.envelope import Envelope, failed, ok
from forjia.graphics import browser_test
from forjia.proc import run

PROBE_TIMEOUT_S = 30
SOFTWARE_RE = re.compile(r"swiftshader|llvmpipe|lavapipe|softpipe|basic render|software", re.I)
HARDWARE, SOFTWARE, MISSING = "hardware", "software", "missing"
NATIVE = {"linux": {"vulkan": "vulkan"}, "macos": {},
          "windows": {"vulkan": "vulkan", "direct3d12": "direct3d"}}


def is_software(name: str | None) -> bool:
    return bool(SOFTWARE_RE.search(name or ""))


def _native(module: str) -> dict:
    """A list of the driver, read in another process: a broken driver would end this one."""
    said = run([sys.executable, "-m", f"forjia.graphics.{module}"], timeout=PROBE_TIMEOUT_S)
    try:
        return json.loads(said.stdout)
    except ValueError:
        reason = "did not answer in time" if said.timed_out else f"ended with {said.returncode}"
        return {"devices": [], "problem": f"the driver {reason} when it was asked for its cards"}


def _listed(answer: dict) -> dict:
    devices = answer.get("devices") or []
    real = [it for it in devices if it["kind"] != SOFTWARE and not is_software(it["name"])]
    if not devices:
        return {"runs_on": MISSING, "proof": "listed", "problem": answer.get("problem")}
    return {"runs_on": HARDWARE if real else SOFTWARE, "proof": "listed", "devices": devices}


def _metal() -> dict:
    said = run(["system_profiler", "SPDisplaysDataType", "-json"], timeout=PROBE_TIMEOUT_S)
    try:
        cards = json.loads(said.stdout)["SPDisplaysDataType"]
    except (ValueError, KeyError):
        cards = []
    found = [{"name": card.get("sppci_model", "unknown"), "kind": HARDWARE, "api": family}
             for card in cards
             if (family := card.get("spdisplays_mtlgpufamilysupport")
                 or card.get("spdisplays_metal"))]
    return _listed({"devices": found, "problem": "no card of this Mac supports Metal"})


def _drawn(part: dict | None, problem: str | None) -> dict:
    if not part or part.get("problem"):
        return {"runs_on": MISSING, "proof": "none",
                "problem": (part or {}).get("problem") or problem}
    soft = part.get("fallback") or is_software(part["name"])
    said = {"runs_on": SOFTWARE if soft else HARDWARE, "proof": "drawn", "name": part["name"],
            "ms": round(part["ms"], 1), "max_texture": part.get("max_texture")}
    if part.get("features"):
        said["features"] = [name for name in part["features"] if "experimental" not in name]
    if not part["right"]:
        said.update(proof="wrong", problem="the picture or the numbers it gave are wrong")
    return said


def diagnosis(apis: dict, cards: list[dict]) -> list[dict]:
    """Why there is no real card, most likely reason first, and what to do."""
    if any(it["runs_on"] == HARDWARE for it in apis.values()):
        return []
    found = []
    if os_name() == "linux":
        nodes = [p for p in (*Path("/dev/dri").glob("renderD*"), Path("/dev/nvidia0"),
                             Path("/dev/dxg")) if p.exists()]
        if not nodes:
            found.append({"cause": "this process sees no graphics device in /dev: it runs in a "
                                   "container, a virtual machine or a sandbox, or the driver is "
                                   "not loaded",
                          "fix": "Call the graphics_test tool of the forjia MCP server, which the "
                                 "agent's program starts outside its sandbox. If that is what "
                                 "failed, the whole agent is away from the card: run it on the "
                                 "person's computer"})
        elif not any(os.access(node, os.R_OK | os.W_OK) for node in nodes):
            found.append({"cause": "this user may not open the graphics device",
                          "fix": "The person adds their user to the groups video and render, and "
                                 "signs in again"})
    if cards and not found:
        found.append({"cause": f"the card is there ({cards[0]['name']}) and its driver gives no "
                               "graphics API",
                      "fix": "The person installs or updates the driver of its maker and restarts"})
    if not cards and not found:
        found.append({"cause": "the system lists no graphics card",
                      "fix": "Judge the picture here, and measure speed on a computer with a card"})
    return found


def test(browser: bool = True, window: bool = False) -> Envelope:
    policy.require("graphics")
    system = os_name()
    apis = {name: _listed(_native(module)) for name, module in NATIVE[system].items()}
    if system == "macos":
        apis["metal"] = _metal()
    said = browser_test.draw(window=window) if browser else {}
    if browser:
        apis["webgpu"] = _drawn(said.get("webgpu"), said.get("problem"))
        apis["webgl2"] = _drawn(said.get("webgl"), said.get("problem"))
    cards = gpu.detect()
    real = [name for name, it in apis.items() if it["runs_on"] == HARDWARE]
    drawn = [name for name in real if apis[name]["proof"] == "drawn"]
    data = {"hardware": bool(real), "drawn_on_hardware": drawn, "apis": apis, "cards": cards,
            "browser": said.get("browser"), "window": window,
            "diagnosis": diagnosis(apis, cards)}
    warnings = [f"{name}: {it['problem']}" for name, it in apis.items() if it.get("problem")]
    soft = [name for name, it in apis.items() if it["runs_on"] == SOFTWARE]
    if real and soft and not window:
        # Seen on 2026-12-29: Chrome 159 on Linux gave WebGPU the real card only with a window.
        warnings.append(f"{', '.join(soft)} draws in software in a browser without a window, "
                        "which proves nothing about one with a window, where a player plays: "
                        "`forjia graphics test --window` proves it")
    elif real and soft:
        warnings.append(f"{', '.join(soft)} draws in software although there is a card: a game "
                        "that uses it is slow in this browser")
    if not real:
        return failed("No graphics API runs on a real card here"
                      + (f": {', '.join(soft)} draws in software." if soft else "."), data,
                      warnings)
    if browser and not drawn:
        warnings.append("The driver lists a real card, and nothing was drawn on it: `forjia engine "
                        "measure` in a game proves it")
    return ok(f"A real card answers in {', '.join(real)}"
              + (f"; drawn and checked in {', '.join(drawn)}." if drawn else "."), data, warnings,
              next="forjia engine measure")
