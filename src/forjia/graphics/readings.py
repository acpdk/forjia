"""One reading of how busy the processor, the memory and each card are, by system.

A number that the system does not give is None, never a guess.
"""

from __future__ import annotations

import ctypes
import json
import re
from pathlib import Path

from forjia.env.system import os_name, ram_gb
from forjia.proc import run, which

TIMEOUT_S = 15
MB = 1024**2
NVIDIA = ("name", "driver_version", "utilization.gpu", "memory.used", "memory.total",
          "temperature.gpu", "power.draw")
DRM = Path("/sys/class/drm")
# English names: Windows translates those of Get-Counter, and not those of these classes.
WINDOWS = ("$e=Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine|"
           "Where-Object Name -like '*engtype_3D*'|Measure-Object UtilizationPercentage -Sum;"
           "$m=Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory|"
           "Measure-Object DedicatedUsage -Sum;"
           "@{busy=$e.Sum;memory=$m.Sum}|ConvertTo-Json -Compress")


def _number(text) -> float | None:
    try:
        return round(float(text), 1)
    except (TypeError, ValueError):
        return None  # nvidia-smi writes [N/A] for what a card does not measure


def nvidia() -> list[dict]:
    if not which("nvidia-smi"):
        return []
    said = run(["nvidia-smi", f"--query-gpu={','.join(NVIDIA)}",
                "--format=csv,noheader,nounits"], timeout=TIMEOUT_S)
    cards = []
    for line in said.stdout.splitlines() if said.ok else []:
        part = [it.strip() for it in line.split(",")]
        if len(part) == len(NVIDIA):
            busy, used, total, heat, power = map(_number, part[2:])
            cards.append({"name": part[0], "driver": part[1], "gpu_percent": busy,
                          "vram_used_mb": used, "vram_total_mb": total, "celsius": heat,
                          "watts": power})
    return cards


def _read(path: Path, share: float = 1) -> float | None:
    try:
        return round(int(path.read_text()) / share, 1)
    except (OSError, ValueError):
        return None


def linux_drm(root: Path = DRM) -> list[dict]:
    """AMD cards, whose driver writes these files. The one of Intel gives no use or memory there."""
    cards = []
    for device in sorted(root.glob("card[0-9]*/device")):
        if _read(device / "gpu_busy_percent") is None:
            continue
        sensor = next(iter(sorted((device / "hwmon").glob("hwmon*"))), device)
        power = _read(sensor / "power1_average", 1e6)
        cards.append({"name": f"AMD card ({device.parent.name})", "driver": "amdgpu",
                      "gpu_percent": _read(device / "gpu_busy_percent"),
                      "vram_used_mb": _read(device / "mem_info_vram_used", MB),
                      "vram_total_mb": _read(device / "mem_info_vram_total", MB),
                      "celsius": _read(sensor / "temp1_input", 1000),
                      "watts": power if power is not None else _read(sensor / "power1_input", 1e6)})
    return cards


def macos() -> list[dict]:
    said = run(["ioreg", "-r", "-d", "1", "-c", "IOAccelerator"], timeout=TIMEOUT_S).stdout
    cards = []
    for block in re.findall(r'"PerformanceStatistics" = \{(.*?)\}', said):
        value = dict(re.findall(r'"([^"]+)"=(\d+)', block))
        used = _number(value.get("In use system memory") or value.get("vramUsedBytes"))
        cards.append({"name": "card of this Mac", "driver": None,
                      "gpu_percent": _number(value.get("Device Utilization %")),
                      "vram_used_mb": round(used / MB, 1) if used else None, "vram_total_mb": None,
                      "celsius": _number(value.get("Temperature(C)")),
                      "watts": _number(value.get("Total Power(W)"))})
    return cards


def windows() -> list[dict]:
    """All cards together: the counters do not name them."""
    said = run(["powershell", "-NoProfile", "-Command", WINDOWS], timeout=TIMEOUT_S)
    try:
        value = json.loads(said.stdout)
    except ValueError:
        return []
    if value.get("busy") is None:
        return []
    return [{"name": "all cards", "driver": None, "gpu_percent": min(100, _number(value["busy"])),
             "vram_used_mb": round((value.get("memory") or 0) / MB, 1), "vram_total_mb": None,
             "celsius": None, "watts": None}]


def cards() -> list[dict]:
    """NVIDIA's own program says the most; the system's counters say the rest."""
    others = {"linux": linux_drm, "macos": macos, "windows": windows}[os_name()]
    return nvidia() or others()


def processor_times() -> tuple[float, float] | None:
    """(busy, all) since the computer started; None where another way is used."""
    if os_name() == "linux":
        try:
            held = [int(it) for it in
                    Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:9]]
        except (OSError, ValueError):
            return None
        return sum(held) - held[3] - held[4], sum(held)
    if os_name() == "windows":
        idle, kernel, user = (ctypes.c_uint64() for _ in range(3))
        if not ctypes.windll.kernel32.GetSystemTimes(*map(ctypes.byref, (idle, kernel, user))):
            return None
        whole = kernel.value + user.value  # the kernel's time holds the idle one
        return whole - idle.value, whole
    return None


def macos_processor() -> float | None:
    said = run(["top", "-l", "2", "-n", "0", "-s", "1"], timeout=TIMEOUT_S).stdout
    idle = re.findall(r"CPU usage:.*?([\d.]+)% idle", said)
    return round(100 - float(idle[-1]), 1) if idle else None


def memory_used_gb() -> float | None:
    system, total = os_name(), ram_gb()
    if total is None:
        return None
    if system == "linux":
        free = re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())
        return round(total - int(free[1]) / MB, 1) if free else None
    if system == "macos":
        said = run(["memory_pressure", "-Q"], timeout=TIMEOUT_S).stdout
        free = re.search(r"free percentage: (\d+)%", said)
        return round(total * (1 - int(free[1]) / 100), 1) if free else None
    from forjia.env.system import available_ram_bytes

    left = available_ram_bytes()
    return round(total - left / 1024**3, 1) if left else None
