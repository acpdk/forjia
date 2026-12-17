"""The tools forjia looks for: executable names, common install folders and version flags.

Folder patterns use {home}, {programfiles}, {localappdata} and are globbed; the newest match wins.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class KnownTool:
    name: str
    executables: tuple[str, ...]
    version_args: tuple[str, ...] | None = ("--version",)
    globs: dict[str, tuple[str, ...]] = field(default_factory=dict)
    install_hint: str = ""


WIN_PF = "{programfiles}"
TOOLS: tuple[KnownTool, ...] = (
    KnownTool("godot", ("godot", "godot4", "Godot", "godot-mono"), globs={
        "windows": (WIN_PF + "/Godot*/Godot*.exe", "{localappdata}/Programs/Godot*/Godot*.exe",
                    "{home}/scoop/apps/godot/current/godot.exe"),
        "macos": ("/Applications/Godot*.app/Contents/MacOS/Godot",
                  "{home}/Applications/Godot*.app/Contents/MacOS/Godot"),
        "linux": ("{home}/.local/bin/Godot*", "/opt/godot*/Godot*", "{home}/Applications/Godot*"),
    }, install_hint="https://godotengine.org/download"),
    KnownTool("blender", ("blender",), globs={
        "windows": (WIN_PF + "/Blender Foundation/Blender*/blender.exe",),
        "macos": ("/Applications/Blender*.app/Contents/MacOS/Blender",),
        "linux": ("/snap/bin/blender", "/opt/blender*/blender", "{home}/blender*/blender",
                  "{home}/Applications/blender*/blender"),
    }, install_hint="https://www.blender.org/download/"),
    KnownTool("unity-hub", ("unityhub", "unity-hub"), None, globs={
        "windows": (WIN_PF + "/Unity Hub/Unity Hub.exe",),
        "macos": ("/Applications/Unity Hub.app/Contents/MacOS/Unity Hub",),
        "linux": ("/opt/unityhub/unityhub", "{home}/Applications/Unity Hub*.AppImage"),
    }, install_hint="https://unity.com/download"),
    KnownTool("unity", (), None, globs={
        "windows": (WIN_PF + "/Unity/Hub/Editor/*/Editor/Unity.exe",),
        "macos": ("/Applications/Unity/Hub/Editor/*/Unity.app/Contents/MacOS/Unity",),
        "linux": ("{home}/Unity/Hub/Editor/*/Editor/Unity",),
    }, install_hint="Install an editor version from Unity Hub: https://unity.com/download"),
    KnownTool("unreal", ("UnrealEditor-Cmd",), None, globs={
        "windows": (WIN_PF + "/Epic Games/UE_*/Engine/Binaries/Win64/UnrealEditor-Cmd.exe",),
        "macos": ("/Users/Shared/Epic Games/UE_*/Engine/Binaries/Mac/"
                  "UnrealEditor.app/Contents/MacOS/UnrealEditor",),
        "linux": ("{home}/UnrealEngine*/Engine/Binaries/Linux/UnrealEditor-Cmd",
                  "/opt/UnrealEngine*/Engine/Binaries/Linux/UnrealEditor-Cmd"),
    }, install_hint="Epic Games Launcher: https://www.unrealengine.com/download"),
    KnownTool("o3de", ("o3de",), None, globs={
        "windows": ("C:/O3DE/*/scripts/o3de.bat",),
        "linux": ("/opt/O3DE/*/scripts/o3de.sh", "{home}/O3DE/*/scripts/o3de.sh"),
    }, install_hint="https://o3de.org/download/"),
    KnownTool("krita", ("krita",), globs={
        "windows": (WIN_PF + "/Krita (x64)/bin/krita.exe",),
        "macos": ("/Applications/krita.app/Contents/MacOS/krita",),
    }, install_hint="https://krita.org/en/download/"),
    KnownTool("gimp", ("gimp", "gimp-3.0", "gimp-2.10"), globs={
        "windows": (WIN_PF + "/GIMP */bin/gimp-*.exe",),
        "macos": ("/Applications/GIMP*.app/Contents/MacOS/gimp",),
    }, install_hint="https://www.gimp.org/downloads/"),
    KnownTool("inkscape", ("inkscape",), globs={
        "windows": (WIN_PF + "/Inkscape/bin/inkscape.exe",),
        "macos": ("/Applications/Inkscape.app/Contents/MacOS/inkscape",),
    }, install_hint="https://inkscape.org/release/"),
    KnownTool("tiled", ("tiled",), globs={
        "windows": (WIN_PF + "/Tiled/tiled.exe",),
        "macos": ("/Applications/Tiled.app/Contents/MacOS/Tiled",),
    }, install_hint="https://www.mapeditor.org/download.html"),
    KnownTool("audacity", ("audacity",), None, globs={
        "windows": (WIN_PF + "/Audacity/Audacity.exe",),
        "macos": ("/Applications/Audacity.app/Contents/MacOS/Audacity",),
    }, install_hint="https://www.audacityteam.org/download/"),
    KnownTool("ffmpeg", ("ffmpeg",), ("-version",), install_hint="https://ffmpeg.org/download.html"),
    KnownTool("ffprobe", ("ffprobe",), ("-version",), install_hint="Comes with ffmpeg."),
    KnownTool("sox", ("sox",), install_hint="https://sourceforge.net/projects/sox/"),
    KnownTool("toktx", ("toktx",),
              install_hint="https://github.com/KhronosGroup/KTX-Software/releases"),
    KnownTool("basisu", ("basisu",), ("-version",),
              install_hint="https://github.com/BinomialLLC/basis_universal/releases"),
    KnownTool("astcenc", ("astcenc", "astcenc-avx2", "astcenc-sse4.1", "astcenc-neon"), ("-help",),
              install_hint="https://github.com/ARM-software/astc-encoder/releases"),
    KnownTool("git", ("git",), install_hint="https://git-scm.com/downloads"),
    KnownTool("git-lfs", ("git-lfs",), ("version",), install_hint="https://git-lfs.com"),
    KnownTool("python", ("python3", "python"), install_hint="https://www.python.org/downloads/"),
    KnownTool("uv", ("uv",), install_hint="https://docs.astral.sh/uv/"),
    KnownTool("node", ("node",), install_hint="https://nodejs.org/"),
    KnownTool("dotnet", ("dotnet",), install_hint="https://dotnet.microsoft.com/download"),
)

PACKAGE_MANAGERS: tuple[str, ...] = (
    "winget", "scoop", "choco", "brew", "apt", "dnf", "pacman", "flatpak",
)

BY_NAME = {tool.name: tool for tool in TOOLS}
