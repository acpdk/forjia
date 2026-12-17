#!/usr/bin/env python3
"""Send scripting commands to a running Audacity through mod-script-pipe.

Usage:
  python audacity_pipe.py "Help: Command=Help"            # one command
  python audacity_pipe.py --file commands.txt              # one command per line
  python audacity_pipe.py --check                          # are the pipes there?

Audacity must be running with Edit > Preferences > Modules > mod-script-pipe set to Enabled
(restart Audacity once after enabling). Pipes: Windows \\\\.\\pipe\\ToSrvPipe and FromSrvPipe;
Linux and macOS /tmp/audacity_script_pipe.to.<uid> and .from.<uid> (from Audacity's
pipe_test.py). Each command returns text ending in "BatchCommand finished: OK" or "Failed".
Commands use Audacity's scripting syntax, e.g. `Import2: Filename="/abs/in.wav"`,
`SelectAll:`, `Normalize: PeakLevel=-1`, `Export2: Filename="/abs/out.wav"`, `RemoveTracks:`.
Prints one JSON object. Exit codes: 0 all OK, 1 a command failed, 2 bad input, 3 no pipe
(Audacity not running or module disabled). Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

END_MARKER = "BatchCommand finished:"


def pipe_exists(name: str) -> bool:
    """True when the pipe exists. On Windows the pipe folder is listed instead of opening the
    pipe, because opening it would take Audacity's only client connection."""
    if name.startswith("\\\\.\\pipe\\"):
        try:
            return name.rsplit("\\", 1)[-1] in os.listdir("\\\\.\\pipe\\")
        except OSError:
            return False
    return os.path.exists(name)


def pipe_names() -> tuple[str, str]:
    if sys.platform == "win32":
        return "\\\\.\\pipe\\ToSrvPipe", "\\\\.\\pipe\\FromSrvPipe"
    uid = str(os.getuid())
    return f"/tmp/audacity_script_pipe.to.{uid}", f"/tmp/audacity_script_pipe.from.{uid}"


def read_commands(args) -> list[str]:
    lines = args.commands[:]
    if args.file:
        lines += Path(args.file).read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def send(to_pipe, from_pipe, command: str) -> str:
    to_pipe.write(command + ("\r\n\0" if sys.platform == "win32" else "\n"))
    to_pipe.flush()
    lines = []
    while True:
        line = from_pipe.readline()
        if not line:
            break
        lines.append(line.rstrip("\r\n"))
        if line.startswith(END_MARKER):
            from_pipe.readline()  # blank line after the marker
            break
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("commands", nargs="*", help="Audacity scripting commands")
    parser.add_argument("--file", help="text file with one command per line (# comments)")
    parser.add_argument("--check", action="store_true", help="only check the pipes exist")
    parser.add_argument("--pipes", nargs=2, metavar=("TO", "FROM"),
                        help="override the pipe paths (non-default setups, tests)")
    args = parser.parse_args(argv)
    to_name, from_name = args.pipes or pipe_names()
    present = pipe_exists(to_name) and pipe_exists(from_name)
    if args.check or not present:
        ok = present
        print(json.dumps({"ok": ok, "summary": "Audacity pipes found." if ok else
                          "No Audacity pipe: start Audacity with mod-script-pipe enabled.",
                          "data": {"to": to_name, "from": from_name}, "warnings": [],
                          "next": None}))
        return 0 if ok else 3
    commands = read_commands(args)
    if not commands:
        print(json.dumps({"ok": False, "summary": "No commands given.", "data": {},
                          "warnings": [], "next": None}))
        return 2
    results = []
    try:
        with open(to_name, "w", encoding="utf-8") as to_pipe, \
                open(from_name, encoding="utf-8") as from_pipe:
            for command in commands:
                reply = send(to_pipe, from_pipe, command)
                results.append({"command": command, "ok": f"{END_MARKER} OK" in reply,
                                "reply": reply[-500:]})
                if not results[-1]["ok"]:
                    break
    except OSError as exc:
        print(json.dumps({"ok": False, "summary": f"Pipe error: {exc}", "data": {},
                          "warnings": [], "next": None}))
        return 3
    ok = all(r["ok"] for r in results) and len(results) == len(commands)
    print(json.dumps({"ok": ok, "summary": f"{sum(r['ok'] for r in results)}/{len(commands)} "
                      "command(s) OK.", "data": {"results": results}, "warnings": [],
                      "next": None}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
