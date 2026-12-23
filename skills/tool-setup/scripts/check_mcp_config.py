#!/usr/bin/env python3
"""Review an agent's MCP server configuration for common security problems.

Reads JSON (`mcpServers`, `servers`, or OpenCode `mcp`) or TOML (`mcp_servers`) config files
and reports, per server:
  problems: secrets written in plain text, plain-HTTP to a non-loopback host, servers bound to
            all interfaces (0.0.0.0), `@latest` or `:latest` versions;
  warnings: launcher packages without a pinned version (uvx, npx, pipx, docker), remote servers
            that need a trust review.
Exit codes: 0 no problems (warnings allowed unless --strict), 1 problems, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path
from urllib.parse import urlparse

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

LOOPBACK = {"localhost", "127.0.0.1", "::1", "[::1]"}
SECRET_NAME_RE = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL)", re.IGNORECASE)
SECRET_VALUE_RE = re.compile(r"^(sk-|ghp_|gho_|github_pat_|xox[bp]-|AKIA|AIza)[A-Za-z0-9_\-]{8,}")
REFERENCE_RE = re.compile(r"^\$\{?[A-Za-z_][A-Za-z0-9_:]*\}?$|^\{env:[A-Za-z_]+\}$")
PIN_RULES = {
    "uvx": lambda pkg: "==" in pkg or "@" in pkg.lstrip("@"),
    "pipx": lambda pkg: "==" in pkg,
    "npx": lambda pkg: re.search(r".@\d", pkg) is not None,
    "bunx": lambda pkg: re.search(r".@\d", pkg) is not None,
}


def load_servers(path: Path) -> dict[str, dict]:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".toml":
        try:
            import tomllib
        except ModuleNotFoundError as error:
            raise ValueError("TOML needs Python 3.11+") from error
        data = tomllib.loads(text)
    else:
        data = json.loads(text)
    for key in ("mcpServers", "servers", "mcp", "mcp_servers"):
        if isinstance(data.get(key), dict):
            return {name: entry for name, entry in data[key].items() if isinstance(entry, dict)}
    raise ValueError(f"{path} has no mcpServers, servers, mcp or mcp_servers table")


def command_line(entry: dict) -> list[str]:
    command = entry.get("command")
    parts = list(command) if isinstance(command, list) else ([command] if command else [])
    return [str(p) for p in parts + list(entry.get("args") or [])]


def first_package(argv: list[str]) -> str | None:
    """The package argument after the launcher, skipping flags (and pipx's `run`)."""
    skip_value = {"--from", "--with", "-p", "--package", "--python"}
    rest, i = argv[1:], 0
    while i < len(rest):
        arg = rest[i]
        if arg in skip_value:
            i += 2
            continue
        if arg.startswith("-") or arg == "run":
            i += 1
            continue
        return arg
    return None


def review_command(argv: list[str]) -> tuple[list[str], list[str]]:
    problems, warnings = [], []
    if not argv:
        return problems, warnings
    launcher = Path(argv[0]).name.lower().removesuffix(".exe")
    joined = " ".join(argv)
    if "@latest" in joined or ":latest" in joined:
        problems.append("uses 'latest'; pin an exact version")
    if re.search(r"(--host|--bind|-H)[ =]0\.0\.0\.0|\b0\.0\.0\.0:\d+", joined):
        problems.append("binds to 0.0.0.0; use 127.0.0.1 so only this computer can connect")
    if launcher in PIN_RULES:
        package = first_package(argv)
        if package and not PIN_RULES[launcher](package):
            warnings.append(f"{launcher} package '{package}' has no pinned version")
    if launcher == "docker" and "run" in argv:
        image = next((a for a in reversed(argv) if not a.startswith("-") and "/" in a), None)
        if image and ":" not in image.split("/")[-1] and "@sha256" not in image:
            warnings.append(f"docker image '{image}' has no tag or digest")
    for arg in argv:
        if SECRET_VALUE_RE.match(arg):
            problems.append("a secret appears in the command arguments; "
                            "use an environment reference")
    return problems, warnings


def review_entry(entry: dict) -> tuple[list[str], list[str]]:
    problems, warnings = review_command(command_line(entry))
    url = entry.get("url") or entry.get("serverUrl") or entry.get("httpUrl")
    if url:
        parsed = urlparse(str(url))
        host = (parsed.hostname or "").lower()
        if host in LOOPBACK:
            pass
        elif parsed.scheme == "http":
            problems.append(f"plain HTTP to remote host {host}; use HTTPS or a local server")
        else:
            warnings.append(f"remote server {host}: review who runs it and what it can access")
        if host == "0.0.0.0":
            problems.append("URL uses 0.0.0.0; use 127.0.0.1")
    env = {**(entry.get("env") or {}), **(entry.get("environment") or {}),
           **(entry.get("headers") or {})}
    for name, value in env.items():
        text = str(value)
        if REFERENCE_RE.match(text) or not text:
            continue
        if SECRET_NAME_RE.search(name) or SECRET_VALUE_RE.match(text) or \
                text.lower().startswith("bearer "):
            problems.append(f"'{name}' holds a literal secret; reference an environment variable")
    return problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("configs", nargs="+", help="agent MCP config files (.json or .toml)")
    parser.add_argument("--strict", action="store_true", help="treat warnings as problems")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    report: dict[str, dict] = {}
    try:
        for config in map(Path, args.configs):
            for name, entry in load_servers(config).items():
                problems, warnings = review_entry(entry)
                report[f"{config}:{name}"] = {"problems": problems, "warnings": warnings}
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    failing = [k for k, v in report.items() if v["problems"] or (args.strict and v["warnings"])]
    if args.json:
        print(json.dumps({"ok": not failing, "servers": report}, indent=2))
    else:
        for name, result in report.items():
            print(f"{name}: {'FAIL' if name in failing else 'ok'}")
            for line in result["problems"]:
                print(f"    problem: {line}")
            for line in result["warnings"]:
                print(f"    warning: {line}")
        print(f"{len(report)} server(s) reviewed, {len(failing)} failing.")
    return 1 if failing else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
