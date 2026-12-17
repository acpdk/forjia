"""Read and edit Godot's ConfigFile text format (project.godot, export_presets.cfg).

Values are kept as raw Godot variant text; multi-line values (input maps) stay intact.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

SECTION_RE = re.compile(r"^\[([^\]]+)\]\s*$")
KEY_RE = re.compile(r"^([A-Za-z0-9_/.\-\"]+)\s*=\s*(.*)$")
OPENERS, CLOSERS = "{[(", "}])"


def _balance(text: str) -> int:
    depth, quoted, escaped = 0, False, False
    for ch in text:
        if escaped:
            escaped = False
        elif ch == "\\":
            escaped = True
        elif ch == '"':
            quoted = not quoted
        elif not quoted and ch in OPENERS:
            depth += 1
        elif not quoted and ch in CLOSERS:
            depth -= 1
    return depth


@dataclass
class ConfigText:
    preamble: list[str] = field(default_factory=list)
    sections: list[tuple[str, list[tuple[str, str]]]] = field(default_factory=list)

    @classmethod
    def parse(cls, text: str) -> ConfigText:
        config = cls()
        current: list[tuple[str, str]] | None = None
        lines = text.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            header = SECTION_RE.match(line)
            match = KEY_RE.match(line)
            if header:
                current = []
                config.sections.append((header.group(1), current))
            elif match and current is not None:
                value = match.group(2)
                while _balance(value) > 0 and i + 1 < len(lines):
                    i += 1
                    value += "\n" + lines[i]
                current.append((match.group(1), value))
            elif current is None and line.strip():
                config.preamble.append(line)
            i += 1
        return config

    def section(self, name: str, create: bool = False) -> list[tuple[str, str]] | None:
        for section_name, entries in self.sections:
            if section_name == name:
                return entries
        if not create:
            return None
        entries = []
        self.sections.append((name, entries))
        return entries

    def get(self, section: str, key: str) -> str | None:
        return next((v for k, v in self.section(section) or [] if k == key), None)

    def set(self, section: str, key: str, raw: str) -> None:
        entries = self.section(section, create=True)
        for index, (existing, _) in enumerate(entries):
            if existing == key:
                entries[index] = (key, raw)
                return
        entries.append((key, raw))

    def render(self) -> str:
        parts = ["\n".join(self.preamble)] if self.preamble else []
        for name, entries in self.sections:
            body = "\n".join(f"{k}={v}" for k, v in entries)
            parts.append(f"[{name}]\n\n{body}" if body else f"[{name}]")
        return "\n\n".join(parts) + "\n"


def unquote(raw: str | None) -> str | None:
    if raw is None:
        return None
    raw = raw.strip()
    return raw[1:-1].replace('\\"', '"') if raw.startswith('"') and raw.endswith('"') else raw


def quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def load(path: Path) -> ConfigText:
    return ConfigText.parse(path.read_text(encoding="utf-8"))


def save(path: Path, config: ConfigText) -> None:
    path.write_text(config.render(), encoding="utf-8")
