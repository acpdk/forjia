#!/usr/bin/env python3
"""Check a HUD spec: contrast, text size per platform, colour-only signals, safe area.

Reads the CSV written from assets/hud-spec.csv with columns:
element,priority,kind,fg,bg,size_px_1080p,colour_only,safe_area,scales_to_200

- priority: critical, secondary or ambient; kind: text, icon or bar;
- fg and bg: hex colours (#rrggbb); for text on a busy scene use the darkest/brightest
  background the text can sit on, or the colour of its backing plate;
- size_px_1080p: text height at 1920x1080 (scale 4K values by 0.5).

Checks (Xbox Accessibility Guidelines 101 and 102):
- text contrast >= 4.5:1, icons and bars >= 3:1 (WCAG relative-luminance formula);
- text >= 26 px at 1080p on console/TV, >= 18 px on PC;
- text scales to 200 % from indie scope up (--scope); at jam scope a text that does not is a
  warning, because a jam game has no text-size setting yet (SKILL.md, Depth by scope);
- no critical or secondary element relies on colour alone;
- critical elements sit inside the safe area.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REQUIRED = ("element", "priority", "kind", "fg", "bg")
MIN_TEXT_PX = {"console": 26, "pc": 18}
MIN_CONTRAST = {"text": 4.5, "icon": 3.0, "bar": 3.0}
HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")


class InputError(Exception):
    pass


def yes(value: str) -> bool:
    return value.strip().lower() in {"yes", "y", "true", "1"}


def luminance(colour: str) -> float:
    match = HEX_RE.match(colour.strip())
    if not match:
        raise InputError(f"'{colour}' is not a #rrggbb colour")
    channels = [int(match.group(1)[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(fg: str, bg: str) -> float:
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def read(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        rows = [{k.strip(): (v or "").strip() for k, v in row.items() if k}
                for row in csv.DictReader(handle)]
    if not rows:
        raise InputError(f"{path.name} has no rows.")
    if not set(REQUIRED) <= set(rows[0]):
        raise InputError(f"{path.name} needs columns: {', '.join(REQUIRED)}")
    return rows


def check(rows: list[dict], platform: str, scope: str) -> tuple[list[str], list[str], dict]:
    problems, warnings, report = [], [], []
    for row in rows:
        name, kind, priority = row["element"], row["kind"].lower(), row["priority"].lower()
        if kind not in MIN_CONTRAST:
            problems.append(f"{name}: kind '{kind}' is not text, icon or bar")
            continue
        if priority not in {"critical", "secondary", "ambient"}:
            problems.append(f"{name}: priority '{priority}' is not critical, secondary or ambient")
        ratio = contrast(row["fg"], row["bg"])
        if ratio < MIN_CONTRAST[kind]:
            problems.append(f"{name}: contrast {ratio:.2f}:1 is under {MIN_CONTRAST[kind]}:1 for "
                            f"{kind}")
        if kind == "text":
            size = row.get("size_px_1080p", "")
            floor = MIN_TEXT_PX.get(platform)
            if floor is None:
                warnings.append(f"{name}: no published text-size floor for {platform}; check on "
                                "the smallest target device")
            elif not size:
                problems.append(f"{name}: no size_px_1080p")
            elif float(size) < floor:
                problems.append(f"{name}: {size} px at 1080p is under {floor} px for {platform}")
            if not yes(row.get("scales_to_200", "")):
                (warnings if scope == "jam" else problems).append(
                    f"{name}: text does not scale to 200 %")
        if priority in {"critical", "secondary"} and yes(row.get("colour_only", "")):
            problems.append(f"{name}: meaning carried by colour alone; add a shape, icon or label")
        if priority == "critical" and not yes(row.get("safe_area", "yes")):
            problems.append(f"{name}: critical element outside the safe area")
        report.append({"element": name, "contrast": round(ratio, 2)})
    return problems, warnings, {"platform": platform, "elements": report}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="HUD spec CSV")
    parser.add_argument("--platform", choices=("pc", "console", "mobile"), default="pc",
                        help="console also covers TV-distance play such as Steam Deck docked")
    parser.add_argument("--scope", choices=("jam", "indie", "aa", "aaa"), default="indie",
                        help="scope of game.yaml: at jam, text scaling is only a warning")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings, data = check(read(Path(args.path)), args.platform, args.scope)
    except (InputError, ValueError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = (f"HUD passes on {args.platform}: contrast, size, colour and safe area."
               if ok else f"{len(problems)} HUD problem(s) on {args.platform}.")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2))
    else:
        print(summary)
        for line in problems:
            print(f"  problem: {line}")
        for line in warnings:
            print(f"  warning: {line}")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
