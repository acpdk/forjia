"""The Vulkan devices of this computer, asked of its own loader: `python -m forjia.graphics.vulkan`.

It needs no program installed. It runs in a process of its own because a broken driver ends the
process that loads it. Structures: https://registry.khronos.org/vulkan/specs/latest/html/vkspec.html
"""

from __future__ import annotations

import ctypes
import json
import struct
import sys

LIBRARIES = {"win32": ("vulkan-1.dll",),
             "darwin": ("libvulkan.dylib", "libvulkan.1.dylib", "libMoltenVK.dylib",
                        "/opt/homebrew/lib/libvulkan.dylib", "/usr/local/lib/libvulkan.dylib")}
LINUX = ("libvulkan.so.1", "libvulkan.so")
KINDS = {0: "other", 1: "integrated", 2: "discrete", 3: "virtual", 4: "software"}
SUCCESS, INCOMPLETE = 0, 5
INSTANCE_INFO, APPLICATION_INFO = 1, 0  # VkStructureType
API_1_1 = (1 << 22) | (1 << 12)
PROPERTIES_BYTES = 4096  # VkPhysicalDeviceProperties takes 824; a driver writes only its part
MEMORY_BYTES = 1024  # VkPhysicalDeviceMemoryProperties takes 520
HEAPS_AT, HEAP_BYTES, DEVICE_LOCAL = 4 + 32 * 8 + 4, 16, 1
EXTENSION_BYTES = 260
FEATURES = {"ray_tracing": "VK_KHR_ray_tracing_pipeline", "ray_query": "VK_KHR_ray_query",
            "mesh_shaders": "VK_EXT_mesh_shader",
            "variable_rate_shading": "VK_KHR_fragment_shading_rate"}


class _Application(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_uint32), ("next", ctypes.c_void_p), ("name", ctypes.c_char_p),
                ("version", ctypes.c_uint32), ("engine", ctypes.c_char_p),
                ("engine_version", ctypes.c_uint32), ("api", ctypes.c_uint32)]


class _Instance(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_uint32), ("next", ctypes.c_void_p), ("flags", ctypes.c_uint32),
                ("application", ctypes.POINTER(_Application)), ("layers", ctypes.c_uint32),
                ("layer_names", ctypes.c_void_p), ("extensions", ctypes.c_uint32),
                ("extension_names", ctypes.c_void_p)]


def _loader():
    for name in LIBRARIES.get(sys.platform, LINUX):
        try:
            return ctypes.CDLL(name)
        except OSError:
            continue
    return None


def _version(number: int) -> str:
    return f"{number >> 22 & 0x7f}.{number >> 12 & 0x3ff}.{number & 0xfff}"


def driver_version(vendor: int, number: int) -> str:
    """NVIDIA writes its number in a way of its own; the others follow Vulkan or nearly."""
    if vendor == 0x10DE:
        return f"{number >> 22}.{number >> 14 & 0xff}.{number >> 6 & 0xff}"
    return _version(number)


def _extensions(library, device) -> set[str]:
    count = ctypes.c_uint32()
    ask = library.vkEnumerateDeviceExtensionProperties
    ask.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_uint32),
                    ctypes.c_void_p]
    ask(device, None, ctypes.byref(count), None)
    held = ctypes.create_string_buffer(EXTENSION_BYTES * max(1, count.value))
    ask(device, None, ctypes.byref(count), held)
    return {held.raw[at:at + 256].split(b"\0")[0].decode("ascii", "replace")
            for at in range(0, count.value * EXTENSION_BYTES, EXTENSION_BYTES)}


def _memory_mb(library, device) -> int:
    """The card's own biggest heap. In an integrated one it is memory of the computer."""
    held = ctypes.create_string_buffer(MEMORY_BYTES)
    library.vkGetPhysicalDeviceMemoryProperties.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    library.vkGetPhysicalDeviceMemoryProperties(device, held)
    heaps = struct.unpack_from("=I", held, HEAPS_AT - 4)[0]
    sizes = [size for size, flags in (struct.unpack_from("=QI", held, HEAPS_AT + n * HEAP_BYTES)
                                      for n in range(min(heaps, 16))) if flags & DEVICE_LOCAL]
    return max(sizes, default=0) // 1024**2


def _device(library, device) -> dict:
    held = ctypes.create_string_buffer(PROPERTIES_BYTES)
    library.vkGetPhysicalDeviceProperties.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    library.vkGetPhysicalDeviceProperties(device, held)
    api, driver, vendor, _, kind = struct.unpack_from("=5I", held)
    extensions = _extensions(library, device)
    return {"name": held.raw[20:276].split(b"\0")[0].decode("utf-8", "replace"),
            "kind": KINDS.get(kind, "other"), "api": _version(api),
            "driver": driver_version(vendor, driver), "memory_mb": _memory_mb(library, device),
            "features": {name: extension in extensions for name, extension in FEATURES.items()}}


def devices() -> dict:
    library = _loader()
    if library is None:
        return {"devices": [], "problem": "no Vulkan loader is installed"}
    application = _Application(APPLICATION_INFO, None, b"forjia", 1, b"forjia", 1, API_1_1)
    wanted = _Instance(INSTANCE_INFO, None, 0, ctypes.pointer(application), 0, None, 0, None)
    instance = ctypes.c_void_p()
    result = library.vkCreateInstance(ctypes.byref(wanted), None, ctypes.byref(instance))
    if result != SUCCESS:
        return {"devices": [], "problem": f"no Vulkan driver answers (VkResult {result})"}
    count = ctypes.c_uint32()
    library.vkEnumeratePhysicalDevices.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p]
    library.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), None)
    held = (ctypes.c_void_p * max(1, count.value))()
    result = library.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), held)
    found = [_device(library, held[n]) for n in range(count.value)] \
        if result in (SUCCESS, INCOMPLETE) else []
    library.vkDestroyInstance.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    library.vkDestroyInstance(instance, None)
    return {"devices": found, **({} if found else {"problem": "Vulkan lists no device"})}


if __name__ == "__main__":
    print(json.dumps(devices()))
