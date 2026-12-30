"""Best-effort GPU detection: vendor, model, VRAM and driver, using each OS's own tools."""

from __future__ import annotations

import json
import re

from forjia.env.system import os_name
from forjia.proc import run, which

GPU_TIMEOUT_S = 10
MIB_PER_GB = 1024
VENDORS = ("nvidia", "amd", "intel", "apple", "qualcomm")


def _vendor(name: str) -> str:
    lowered = name.lower()
    if "radeon" in lowered or "advanced micro devices" in lowered:
        return "amd"
    return next((v for v in VENDORS if v in lowered), "unknown")


def _nvidia() -> list[dict]:
    if not which("nvidia-smi"):
        return []
    result = run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
                  "--format=csv,noheader,nounits"], timeout=GPU_TIMEOUT_S)
    gpus = []
    for line in result.stdout.splitlines() if result.ok else []:
        name, mib, driver = ([part.strip() for part in line.split(",")] + ["", ""])[:3]
        vram = round(int(mib) / MIB_PER_GB, 1) if mib.isdigit() else None
        gpus.append({"name": name, "vendor": "nvidia", "vram_gb": vram,
                     "driver": driver or None})
    return gpus


def _lspci() -> list[dict]:
    if not which("lspci"):
        return []
    result = run(["lspci", "-k"], timeout=GPU_TIMEOUT_S)
    pattern = re.compile(r"(VGA compatible controller|3D controller|Display controller): (.+)")
    gpus, ours = [], False
    for line in result.stdout.splitlines() if result.ok else []:
        match = pattern.search(line)
        if match:
            name = match.group(2).strip()
            gpus.append({"name": name, "vendor": _vendor(name), "vram_gb": None, "driver": None})
        if not line.startswith("\t"):
            ours = bool(match)
        elif ours and "Kernel driver in use:" in line:
            gpus[-1]["driver"] = line.split(":", 1)[1].strip()
    return gpus


def _macos() -> list[dict]:
    result = run(["system_profiler", "SPDisplaysDataType", "-json"], timeout=GPU_TIMEOUT_S)
    if not result.ok:
        return []
    try:
        entries = json.loads(result.stdout).get("SPDisplaysDataType", [])
    except json.JSONDecodeError:
        return []
    gpus = []
    for entry in entries:
        name = entry.get("sppci_model", "unknown")
        vram = entry.get("spdisplays_vram") or entry.get("spdisplays_vram_shared")
        gb = _parse_size_gb(vram) if isinstance(vram, str) else None
        gpus.append({"name": name, "vendor": _vendor(name), "vram_gb": gb,
                     "driver": None})
    return gpus


def _parse_size_gb(text: str) -> float | None:
    match = re.match(r"([\d.]+)\s*(GB|MB)", text)
    if not match:
        return None
    value = float(match.group(1))
    return value if match.group(2) == "GB" else round(value / MIB_PER_GB, 1)


def _windows() -> list[dict]:
    command = ("Get-CimInstance Win32_VideoController | "
               "Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json -Compress")
    result = run(["powershell", "-NoProfile", "-Command", command], timeout=GPU_TIMEOUT_S)
    if not result.ok or not result.stdout.strip():
        return []
    try:
        entries = json.loads(result.stdout)
    except json.JSONDecodeError:
        return []
    entries = entries if isinstance(entries, list) else [entries]
    gpus = []
    for entry in entries:
        name = entry.get("Name") or "unknown"
        ram = entry.get("AdapterRAM")
        # AdapterRAM is a 32-bit field and saturates at 4 GB; nvidia-smi is preferred when present.
        vram = round(ram / 1024**3, 1) if isinstance(ram, int) and ram > 0 else None
        gpus.append({"name": name, "vendor": _vendor(name), "vram_gb": vram,
                     "driver": entry.get("DriverVersion")})
    return gpus


def detect() -> list[dict]:
    """All GPUs found; NVIDIA details from nvidia-smi override the generic listing."""
    nvidia = _nvidia()
    current = os_name()
    if current == "macos":
        generic = _macos()
    elif current == "windows":
        generic = _windows()
    else:
        generic = _lspci()
    others = [g for g in generic if g["vendor"] != "nvidia" or not nvidia]
    return nvidia + others
