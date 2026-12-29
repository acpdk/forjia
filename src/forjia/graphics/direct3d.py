"""The Direct3D 12 adapters of a Windows computer: `python -m forjia.graphics.direct3d`.

A process of its own, because a broken driver ends the process that loads it. Each adapter is asked
to make a device, which is what a game does first.
https://learn.microsoft.com/windows/win32/api/dxgi/ and .../api/d3d12/nf-d3d12-d3d12createdevice
"""

from __future__ import annotations

import ctypes
import json
import uuid

FACTORY = "770aae78-f26f-4dba-a829-253c83d1b387"
DEVICE = "189819f1-1db6-4b57-be54-1821339b85f7"
DXGI_DEVICE = "54ec77fa-1377-44e6-8c32-88fd5f44c84c"
# Places in the tables of functions of each object (dxgi.h).
RELEASE, SUPPORT, DESCRIBE, NEXT_ADAPTER = 2, 9, 10, 12
SOFTWARE = 2  # DXGI_ADAPTER_FLAG_SOFTWARE
LEVELS = {"12_2": 0xC200, "12_1": 0xC100, "12_0": 0xC000, "11_1": 0xB100, "11_0": 0xB000}
MAX_ADAPTERS = 16


class _Description(ctypes.Structure):
    _fields_ = [("name", ctypes.c_wchar * 128), ("vendor", ctypes.c_uint32),
                ("device", ctypes.c_uint32), ("system", ctypes.c_uint32),
                ("revision", ctypes.c_uint32), ("video_memory", ctypes.c_size_t),
                ("system_memory", ctypes.c_size_t), ("shared_memory", ctypes.c_size_t),
                ("low", ctypes.c_uint32), ("high", ctypes.c_int32), ("flags", ctypes.c_uint32)]


def _id(text: str):
    return ctypes.create_string_buffer(uuid.UUID(text).bytes_le, 16)


def _method(thing, place: int, *kinds):
    table = ctypes.cast(thing, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    kind = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *kinds)
    return lambda *given: kind(table[place])(thing, *given)


def _level(library, adapter) -> str | None:
    """The highest feature level with which the adapter would make a device."""
    make = library.D3D12CreateDevice
    make.restype = ctypes.c_long
    make.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
    return next((name for name, number in LEVELS.items()
                 if make(adapter, number, _id(DEVICE), None) >= 0), None)


def _driver(adapter) -> str | None:
    version = ctypes.c_int64()
    ask = _method(adapter, SUPPORT, ctypes.c_void_p, ctypes.c_void_p)
    if ask(_id(DXGI_DEVICE), ctypes.byref(version)) < 0:
        return None
    return ".".join(str(version.value >> shift & 0xFFFF) for shift in (48, 32, 16, 0))


def _adapter(library, adapter) -> dict:
    said = _Description()
    _method(adapter, DESCRIBE, ctypes.c_void_p)(ctypes.byref(said))
    level = _level(library, adapter)
    # What level 12_2 promises: https://microsoft.github.io/DirectX-Specs/d3d/D3D12_FeatureLevel12_2.html
    ultimate = level == "12_2"
    return {"name": said.name, "kind": "software" if said.flags & SOFTWARE else "hardware",
            "api": level, "driver": _driver(adapter), "memory_mb": said.video_memory // 1024**2,
            "features": {"ray_tracing": ultimate, "mesh_shaders": ultimate,
                         "variable_rate_shading": ultimate}}


def devices() -> dict:
    try:
        dxgi, direct3d = ctypes.WinDLL("dxgi"), ctypes.WinDLL("d3d12")
    except OSError as exc:
        return {"devices": [], "problem": f"Direct3D 12 is not in this Windows ({exc})"}
    factory = ctypes.c_void_p()
    dxgi.CreateDXGIFactory1.restype = ctypes.c_long
    if dxgi.CreateDXGIFactory1(_id(FACTORY), ctypes.byref(factory)) < 0:
        return {"devices": [], "problem": "DXGI does not answer"}
    found = []
    for number in range(MAX_ADAPTERS):
        adapter = ctypes.c_void_p()
        ask = _method(factory, NEXT_ADAPTER, ctypes.c_uint, ctypes.c_void_p)
        if ask(number, ctypes.byref(adapter)) < 0:
            break
        found.append(_adapter(direct3d, adapter))
        _method(adapter, RELEASE)()
    _method(factory, RELEASE)()
    usable = [it for it in found if it["api"]]
    return {"devices": usable, **({} if usable else {"problem": "no adapter makes a Direct3D 12 "
                                                                "device"})}


if __name__ == "__main__":
    print(json.dumps(devices()))
