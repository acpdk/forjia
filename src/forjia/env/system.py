"""Operating system, architecture, CPU and memory of the host."""

from __future__ import annotations

import ctypes
import os
import platform
import sys
from pathlib import Path

from forjia.proc import run

BYTES_PER_GB = 1024**3
SYSCTL_TIMEOUT_S = 5
ARCH_ALIASES = {"x86_64": "x64", "amd64": "x64", "aarch64": "arm64", "arm64": "arm64"}


def os_name() -> str:
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"


def arch() -> str:
    machine = platform.machine().lower()
    return ARCH_ALIASES.get(machine, machine)


def ram_gb() -> float | None:
    total = _ram_bytes()
    return round(total / BYTES_PER_GB, 1) if total else None


def _ram_bytes() -> int | None:
    current = os_name()
    if current == "linux":
        meminfo = Path("/proc/meminfo")
        if meminfo.is_file():
            for line in meminfo.read_text().splitlines():
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) * 1024
        return None
    if current == "macos":
        result = run(["sysctl", "-n", "hw.memsize"], timeout=SYSCTL_TIMEOUT_S)
        return int(result.stdout.strip()) if result.ok and result.stdout.strip() else None
    return _windows_ram_bytes()


def _windows_ram_bytes() -> int | None:
    status = _windows_memory()
    return int(status.total_phys) if status else None


def available_ram_bytes() -> int | None:
    """What Windows can still give to a program."""
    status = _windows_memory()
    return int(status.avail_phys) if status else None


def _windows_memory():
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                    ("total_phys", ctypes.c_ulonglong), ("avail_phys", ctypes.c_ulonglong),
                    ("total_page", ctypes.c_ulonglong), ("avail_page", ctypes.c_ulonglong),
                    ("total_virtual", ctypes.c_ulonglong), ("avail_virtual", ctypes.c_ulonglong),
                    ("avail_extended", ctypes.c_ulonglong)]

    status = MemoryStatus()
    status.length = ctypes.sizeof(MemoryStatus)
    kernel = getattr(ctypes, "windll", None)
    if kernel is None or not kernel.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    return status


def describe() -> dict:
    return {
        "os": os_name(),
        "os_release": platform.release(),
        "arch": arch(),
        "cpu_count": os.cpu_count(),
        "ram_gb": ram_gb(),
        "python": platform.python_version(),
    }
