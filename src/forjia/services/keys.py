"""Keep the key of a service in the password store of the computer, never in a game.

Windows: Credential Manager. macOS: Keychain. Linux: the desktop's Secret Service through
`secret-tool`; without one, a file only this user can read. `~/.forjia/keys.json` says where each
key is, so nothing asks the store about a service nobody connected.
"""

from __future__ import annotations

import json
import os
import re

from forjia.env.system import os_name
from forjia.envelope import BadInput, ForjiaError
from forjia.locations import forjia_home
from forjia.proc import run, which

VARIABLES = {"elevenlabs": "ELEVENLABS_API_KEY", "retro-diffusion": "RD_API_KEY",
             "sketchfab": "SKETCHFAB_API_TOKEN"}
# Only these characters, so a key can be written in a command or a header without quoting.
SHAPE = re.compile(r"[A-Za-z0-9_-]{16,256}")
OWNER = "forjia"
STORE_TIMEOUT_S = 60  # the desktop may ask the person to unlock its store


def _index_path():
    return forjia_home() / "keys.json"


def _index() -> dict[str, dict]:
    path = _index_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {name: entry for name, entry in data.items() if entry["store"]}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ForjiaError(f"{path} cannot be read ({type(exc).__name__}). Delete it and connect "
                          "again.") from exc


def _write_index(index: dict[str, dict]) -> None:
    path = _index_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.unlink(missing_ok=True)
    # Created private: it may hold a key, and a later chmod would leave a moment to read it.
    with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w",
                   encoding="utf-8") as handle:
        json.dump(index, handle)
    temporary.replace(path)


def _store() -> str:
    system = os_name()
    if system in ("windows", "macos"):
        return system
    return "secret-tool" if which("secret-tool") else "file"


def save(service: str, key: str) -> str:
    """Store a key and return where it is."""
    if not SHAPE.fullmatch(key):
        raise BadInput("That does not look like a key.")
    store = _store()
    if store != "file" and not (_put(store, service, key) and _take(store, service) == key):
        if store != "secret-tool":
            raise ForjiaError("The password store of this computer did not keep the key.")
        store = "file"  # a Linux session without an unlocked store
    _write_index({**_index(), service: {"store": store,
                                        **({"key": key} if store == "file" else {})}})
    return {"windows": "Windows Credential Manager", "macos": "macOS Keychain",
            "secret-tool": "the password store of the desktop"}.get(
                store, f"{_index_path()}, a file only this user can read")


def get(service: str) -> str | None:
    """The key: its environment variable, else the stored one."""
    given = os.environ.get(VARIABLES[service], "").strip()
    return given or stored(service)


def stored(service: str) -> str | None:
    entry = _index().get(service)
    if not entry:
        return None
    return entry.get("key") if entry["store"] == "file" else _take(entry["store"], service)


def need(service: str) -> str:
    key = get(service)
    if not key:
        raise ForjiaError(f"{service} is not connected.",
                          next=f"forjia services connect {service}")
    if not SHAPE.fullmatch(key):
        raise BadInput(f"{VARIABLES[service]} does not hold a key.")
    return key


def forget(service: str) -> bool:
    index = _index()
    entry = index.pop(service, None)
    if not entry:
        return False
    if entry["store"] != "file" and not _drop(entry["store"], service) \
            and _take(entry["store"], service):
        raise ForjiaError("The password store of this computer did not delete the key.")
    _write_index(index)
    return True


def _put(store: str, service: str, key: str) -> bool:
    """The key goes through standard input: other programs can read a command line."""
    if store == "windows":
        return _windows_put(f"{OWNER}/{service}", key)
    if store == "macos":
        return run(["security", "-i"], timeout=STORE_TIMEOUT_S, input_text=(
            f"add-generic-password -U -s {OWNER} -a {service} -w {key}\n")).ok
    return run(["secret-tool", "store", f"--label={OWNER} {service}", "owner", OWNER,
                "service", service], timeout=STORE_TIMEOUT_S, input_text=key).ok


def _take(store: str, service: str) -> str | None:
    if store == "windows":
        return _windows_take(f"{OWNER}/{service}")
    command = (["security", "find-generic-password", "-s", OWNER, "-a", service, "-w"]
               if store == "macos" else
               ["secret-tool", "lookup", "owner", OWNER, "service", service])
    result = run(command, timeout=STORE_TIMEOUT_S)
    return (result.stdout.strip() or None) if result.ok else None


def _drop(store: str, service: str) -> bool:
    if store == "windows":
        return _windows_drop(f"{OWNER}/{service}")
    command = (["security", "delete-generic-password", "-s", OWNER, "-a", service]
               if store == "macos" else
               ["secret-tool", "clear", "owner", OWNER, "service", service])
    return run(command, timeout=STORE_TIMEOUT_S).ok


# https://learn.microsoft.com/windows/win32/api/wincred/ns-wincred-credentialw
_GENERIC, _THIS_COMPUTER = 1, 2


def _windows():
    import ctypes
    from ctypes import wintypes

    class Credential(ctypes.Structure):
        _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD),
                    ("TargetName", wintypes.LPWSTR), ("Comment", wintypes.LPWSTR),
                    ("LastWritten", wintypes.FILETIME), ("CredentialBlobSize", wintypes.DWORD),
                    ("CredentialBlob", ctypes.POINTER(ctypes.c_char)),
                    ("Persist", wintypes.DWORD), ("AttributeCount", wintypes.DWORD),
                    ("Attributes", ctypes.c_void_p), ("TargetAlias", wintypes.LPWSTR),
                    ("UserName", wintypes.LPWSTR)]

    library = ctypes.WinDLL("advapi32", use_last_error=True)
    pointer = ctypes.POINTER(Credential)
    library.CredWriteW.argtypes = [pointer, wintypes.DWORD]
    library.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                  ctypes.POINTER(pointer)]
    library.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
    library.CredFree.argtypes = [ctypes.c_void_p]
    library.CredFree.restype = None
    return ctypes, library, Credential, pointer


def _windows_put(target: str, key: str) -> bool:
    ctypes, library, credential, _ = _windows()
    blob = ctypes.create_string_buffer(key.encode(), len(key))
    entry = credential(Type=_GENERIC, TargetName=target, UserName=OWNER, Persist=_THIS_COMPUTER,
                       CredentialBlobSize=len(key),
                       CredentialBlob=ctypes.cast(blob, ctypes.POINTER(ctypes.c_char)))
    return bool(library.CredWriteW(ctypes.byref(entry), 0))


def _windows_take(target: str) -> str | None:
    ctypes, library, _, pointer = _windows()
    found = pointer()
    if not library.CredReadW(target, _GENERIC, 0, ctypes.byref(found)):
        return None
    try:
        entry = found.contents
        return ctypes.string_at(entry.CredentialBlob, entry.CredentialBlobSize).decode()
    finally:
        library.CredFree(found)


def _windows_drop(target: str) -> bool:
    return bool(_windows()[1].CredDeleteW(target, _GENERIC, 0))
