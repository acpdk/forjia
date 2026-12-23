#!/usr/bin/env python3
"""Check a UI theme spec (JSON): colours, contrast, component states, fonts, type and motion.

Reads the JSON written from assets/ui-theme.example.json and checks that:
- every colour is a valid hex value (#RGB or #RRGGBB) or names a palette colour;
- each text-on-background pair reaches 4.5:1, or 3:1 for large text and non-text marks
  (focus indicators, icons, borders), with the WCAG 2.2 relative luminance formula;
- every interactive component defines normal, focus, pressed and disabled states, its text
  reaches 4.5:1 on its background in normal, focus and pressed, and focus differs visibly from
  normal: background contrast >= 3:1 between the two states, or an outline at least 2 px wider
  whose colour reaches 3:1 against the normal background;
- at most two font families (fallbacks for other scripts do not count), each font and fallback
  has a licence, and every project language is covered by each font or its fallbacks;
- the smallest type-scale size is >= --min-px (scaled to the spec's reference height);
- motion durations sit within 50-1000 ms and a reduced-motion variant exists for every entry,
  no longer than the normal one and without slide, scale, spin or bounce movement.

Optional: --mockup PATH.svg writes an SVG sheet of every component state for a quick look
(only an .svg path, never the spec itself).
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from html import escape
from pathlib import Path

# Windows consoles default to a legacy code page; the output is UTF-8.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")

HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
INTERACTIVE = ("button", "toggle", "slider", "dropdown", "tab", "list_item")
REQUIRED_STATES = ("normal", "focus", "pressed", "disabled")
TEXT_STATES = ("normal", "focus", "pressed")
PAIR_MINIMUM = {"body": 4.5, "large": 3.0, "non-text": 3.0, "focus": 3.0}
MAX_FAMILIES = 2
DEFAULT_MIN_PX = 18.0  # ui-hud-design: 18 px at 1080p on PC (XAG 101)
REFERENCE_HEIGHT = 1080
DURATION_RANGE = (50, 1000)  # Material 3 duration tokens: Short1 50 ms .. ExtraLong4 1000 ms
SLOW_FEEDBACK_MS = 400  # Material motion: transitions over 400 ms may feel too slow
FOCUS_WIDTH_GAIN = 2  # WCAG 2.2 SC 2.4.13: area of a 2 CSS px perimeter
MOVING_TYPES = ("slide", "scale", "spin", "bounce", "parallax", "zoom")


class InputError(Exception):
    pass


def luminance(hex_colour: str) -> float:
    """WCAG 2.2 relative luminance of an sRGB colour."""
    value = hex_colour.lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    channels = []
    for i in (0, 2, 4):
        c = int(value[i:i + 2], 16) / 255
        channels.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = channels
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


class Theme:
    def __init__(self, spec: dict, problems: list[str]):
        self.spec = spec
        self.problems = problems
        palette = spec.get("colors")
        self.palette: dict[str, str] = {}
        self.bad_names: set[str] = set()  # palette entries already reported as invalid
        if not isinstance(palette, dict) or not palette:
            problems.append("missing 'colors': name each colour (background, surface, text, "
                            "accent, error, focus ...)")
            return
        for name, value in palette.items():
            if isinstance(value, str) and HEX_RE.match(value):
                self.palette[name] = value
            else:
                self.bad_names.add(name)
                problems.append(f"colour '{name}' is not a hex value like #1A2B3C: {value!r}")

    def lookup(self, ref) -> str | None:
        """The hex value of a hex string or palette name, or None. Reports nothing."""
        if not isinstance(ref, str):
            return None
        return ref if HEX_RE.match(ref) else self.palette.get(ref)

    def resolve(self, ref, where: str) -> str | None:
        colour = self.lookup(ref)
        already_reported = isinstance(ref, str) and ref in self.bad_names
        if colour is None and not already_reported:
            self.problems.append(f"{where}: {ref!r} is neither a hex colour nor a palette name")
        return colour


def check_pairs(theme: Theme, data: dict) -> None:
    pairs = theme.spec.get("pairs")
    if not isinstance(pairs, list) or not pairs:
        theme.problems.append("missing 'pairs': list the text-on-background pairs to check")
        return
    results = []
    for i, pair in enumerate(pairs, 1):
        if not isinstance(pair, dict):
            theme.problems.append(f"pair {i} must be an object with fg, bg and use")
            continue
        use = pair.get("use", "body")
        if not isinstance(use, str) or use not in PAIR_MINIMUM:
            theme.problems.append(f"pair {i}: use '{use}' is not one of "
                                  f"{', '.join(PAIR_MINIMUM)}")
            continue
        fg = theme.resolve(pair.get("fg"), f"pair {i} fg")
        bg = theme.resolve(pair.get("bg"), f"pair {i} bg")
        if not fg or not bg:
            continue
        ratio = contrast(fg, bg)
        results.append({"fg": pair.get("fg"), "bg": pair.get("bg"), "use": use,
                        "ratio": round(ratio, 2)})
        if ratio < PAIR_MINIMUM[use]:
            theme.problems.append(f"pair {pair.get('fg')} on {pair.get('bg')} ({use}) is "
                                  f"{ratio:.2f}:1; needs {PAIR_MINIMUM[use]}:1")
    data["pairs"] = results


def _width(state: dict) -> float:
    value = state.get("outline_width", state.get("border_width", 0))
    return float(value) if isinstance(value, (int, float)) else 0.0


def check_components(theme: Theme, data: dict) -> None:
    components = theme.spec.get("components")
    if not isinstance(components, dict) or not components:
        theme.problems.append("missing 'components': define at least a button with its states")
        return
    if "button" not in components:
        theme.problems.append("no 'button' component; every menu needs one")
    summary = {}
    for name, comp in components.items():
        if not isinstance(comp, dict):
            theme.problems.append(f"component '{name}' must be an object")
            continue
        interactive = comp.get("interactive", name in INTERACTIVE)
        states = comp.get("states", {})
        if not isinstance(states, dict):
            theme.problems.append(f"component '{name}': 'states' must be an object")
            continue
        summary[name] = sorted(states)
        if not interactive:
            continue
        missing = [s for s in REQUIRED_STATES if s not in states]
        if missing:
            theme.problems.append(f"component '{name}' is missing state(s): "
                                  f"{', '.join(missing)}")
        for state in TEXT_STATES:
            body = states.get(state)
            if not isinstance(body, dict) or "fg" not in body or "bg" not in body:
                if state in states:
                    theme.problems.append(f"component '{name}' state '{state}' needs fg and bg")
                continue
            fg = theme.resolve(body["fg"], f"{name}.{state}.fg")
            bg = theme.resolve(body["bg"], f"{name}.{state}.bg")
            if fg and bg and contrast(fg, bg) < PAIR_MINIMUM["body"]:
                theme.problems.append(f"component '{name}' state '{state}': text is "
                                      f"{contrast(fg, bg):.2f}:1 on its background; needs 4.5:1")
        normal, focus = states.get("normal"), states.get("focus")
        if isinstance(normal, dict) and isinstance(focus, dict):
            check_focus(theme, name, normal, focus)


def check_focus(theme: Theme, name: str, normal: dict, focus: dict) -> None:
    n_bg = theme.resolve(normal.get("bg"), f"{name}.normal.bg") if "bg" in normal else None
    f_bg = theme.resolve(focus.get("bg"), f"{name}.focus.bg") if "bg" in focus else None
    if n_bg and f_bg and contrast(n_bg, f_bg) >= 3.0:
        return
    outline = focus.get("outline_color", focus.get("border_color"))
    gain = _width(focus) - _width(normal)
    if outline is not None and n_bg:
        colour = theme.resolve(outline, f"{name}.focus.outline_color")
        if colour and gain >= FOCUS_WIDTH_GAIN and contrast(colour, n_bg) >= 3.0:
            return
    theme.problems.append(
        f"component '{name}': focus is not visibly different from normal; use a background "
        f"with 3:1 contrast against normal, or an outline {FOCUS_WIDTH_GAIN} px wider with 3:1 "
        "contrast (gamepad players must see where they are)")


def check_fonts(theme: Theme, languages: list[str], data: dict, warnings: list[str]) -> None:
    fonts = theme.spec.get("fonts")
    if not isinstance(fonts, list) or not fonts:
        theme.problems.append("missing 'fonts': list one text font and at most one display font")
        return
    families = []
    for i, font in enumerate(fonts, 1):
        if not isinstance(font, dict) or not isinstance(font.get("family"), str) \
                or not font["family"].strip():
            theme.problems.append(f"font {i} needs a 'family'")
            continue
        family = font["family"]
        families.append(family)
        covered = set(_font_languages(theme, font, family))
        for fb in font.get("fallbacks", []) or []:
            if not isinstance(fb, dict) or not isinstance(fb.get("family"), str):
                theme.problems.append(f"font '{family}': each fallback needs a 'family'")
                continue
            covered |= set(_font_languages(theme, fb, f"{family} fallback {fb['family']}"))
        missing = [lang for lang in languages if lang not in covered]
        if missing:
            theme.problems.append(f"font '{family}' (with its fallbacks) does not cover: "
                                  f"{', '.join(missing)}; add a fallback font for that script")
    unique = sorted(set(families))
    if len(unique) > MAX_FAMILIES:
        theme.problems.append(f"{len(unique)} font families ({', '.join(unique)}); use one "
                              "text font and at most one display font")
    if not languages:
        warnings.append("no project languages given (--languages or 'languages'); "
                        "glyph coverage not checked")
    data["font_families"] = unique


def _font_languages(theme: Theme, font: dict, label: str) -> list[str]:
    licence = font.get("licence", font.get("license"))
    if not isinstance(licence, str) or not licence.strip():
        theme.problems.append(f"font '{label}' has no licence (e.g. OFL-1.1); record it")
    langs = font.get("languages")
    if not isinstance(langs, list) or not langs:
        theme.problems.append(f"font '{label}' has no 'languages' list")
        return []
    return [str(lang) for lang in langs]


def check_type(theme: Theme, min_px: float, data: dict) -> None:
    scale = theme.spec.get("type_scale")
    if not isinstance(scale, dict) or not scale:
        theme.problems.append("missing 'type_scale': name each text size in px")
        return
    height = theme.spec.get("reference_height", REFERENCE_HEIGHT)
    if not isinstance(height, (int, float)) or height <= 0:
        theme.problems.append("'reference_height' must be a positive number of pixels")
        return
    needed = min_px * height / REFERENCE_HEIGHT
    sizes = {k: v for k, v in scale.items() if isinstance(v, (int, float))}
    for key in set(scale) - set(sizes):
        theme.problems.append(f"type size '{key}' must be a number of px")
    if sizes:
        smallest = min(sizes, key=sizes.get)
        data["smallest_text_px"] = sizes[smallest]
        if sizes[smallest] < needed:
            theme.problems.append(f"type size '{smallest}' is {sizes[smallest]} px; minimum is "
                                  f"{needed:g} px at {height:g}p (ui-hud-design)")


def check_motion(theme: Theme, data: dict, warnings: list[str]) -> None:
    motion = theme.spec.get("motion")
    if not isinstance(motion, dict) or not isinstance(motion.get("normal"), dict):
        theme.problems.append("missing 'motion.normal': give each UI animation ms, easing, type")
        return
    normal = motion["normal"]
    reduced = motion.get("reduced")
    has_reduced = isinstance(reduced, dict)
    if not has_reduced:
        theme.problems.append("missing 'motion.reduced': a reduced-motion variant is required")
        reduced = {}
    low, high = DURATION_RANGE
    for key, entry in normal.items():
        ms = entry.get("ms") if isinstance(entry, dict) else None
        if not isinstance(ms, (int, float)):
            theme.problems.append(f"motion '{key}' needs 'ms' as a number")
            continue
        if not low <= ms <= high:
            theme.problems.append(f"motion '{key}' is {ms} ms; keep UI motion within "
                                  f"{low}-{high} ms")
        elif ms > SLOW_FEEDBACK_MS and "feedback" in key:
            warnings.append(f"motion '{key}' is {ms} ms; feedback over {SLOW_FEEDBACK_MS} ms "
                            "feels slow")
        if not entry.get("easing"):
            theme.problems.append(f"motion '{key}' has no easing")
        if has_reduced and key not in reduced:
            theme.problems.append(f"motion '{key}' has no reduced-motion variant")
            continue
        alt = reduced.get(key)
        if not isinstance(alt, dict):
            continue
        alt_ms = alt.get("ms")
        if not isinstance(alt_ms, (int, float)) or alt_ms < 0 or alt_ms > ms:
            theme.problems.append(f"reduced motion '{key}' must have 'ms' between 0 and {ms}")
        if str(alt.get("type", "")).lower() in MOVING_TYPES:
            theme.problems.append(f"reduced motion '{key}' still uses '{alt['type']}'; use a "
                                  "fade, a colour change or none")
    data["motion"] = sorted(normal)


def check(spec: dict, languages: list[str] | None, min_px: float):
    problems: list[str] = []
    warnings: list[str] = []
    data: dict = {"name": spec.get("name")}
    theme = Theme(spec, problems)
    spec_langs = spec.get("languages", [])
    if languages is None and not isinstance(spec_langs, list):
        problems.append("'languages' must be a list of language codes")
        spec_langs = []
    langs = languages if languages is not None else [str(x) for x in spec_langs]
    data["languages"] = langs
    check_pairs(theme, data)
    check_components(theme, data)
    check_fonts(theme, langs, data, warnings)
    check_type(theme, min_px, data)
    check_motion(theme, data, warnings)
    return problems, warnings, data, theme


def mockup_svg(theme: Theme) -> str:
    """A plain sheet: one row per component, one swatch per state, with its text colour."""
    comps = theme.spec.get("components")
    comps = comps if isinstance(comps, dict) else {}
    fonts = theme.spec.get("fonts")
    last = fonts[-1] if isinstance(fonts, list) and fonts and isinstance(fonts[-1], dict) else {}
    family = escape(str(last.get("family", "sans-serif")))
    bg = theme.palette.get("background", "#000000")
    rows, y = [], 60
    for name, comp in comps.items():
        if not isinstance(comp, dict) or not isinstance(comp.get("states"), dict):
            continue
        rows.append(f'<text x="20" y="{y + 30}" fill="{theme.palette.get("text", "#ffffff")}" '
                    f'font-family="{family}" font-size="18">{escape(name)}</text>')
        x = 160
        for state, body in comp["states"].items():
            if not isinstance(body, dict):
                continue
            fill = theme.lookup(body.get("bg")) or bg
            text = theme.lookup(body.get("fg")) or "#ffffff"
            stroke = theme.lookup(body.get("outline_color", body.get("border_color"))) or fill
            width = _width(body)
            rows.append(f'<rect x="{x}" y="{y}" width="150" height="48" rx="6" fill="{fill}" '
                        f'stroke="{stroke}" stroke-width="{width:g}"/>')
            rows.append(f'<text x="{x + 75}" y="{y + 30}" text-anchor="middle" fill="{text}" '
                        f'font-family="{family}" font-size="18">{escape(state)}</text>')
            x += 170
        y += 72
    title = escape(str(theme.spec.get("name", "UI theme")))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{y + 20}">'
            f'<rect width="100%" height="100%" fill="{bg}"/>'
            f'<text x="20" y="36" fill="{theme.palette.get("text", "#ffffff")}" '
            f'font-family="{family}" font-size="26">{title}</text>' + "".join(rows) + "</svg>\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="UI theme spec (JSON)")
    parser.add_argument("--languages", help="comma-separated project languages, e.g. en,es,ja "
                        "(default: the spec's 'languages')")
    parser.add_argument("--min-px", type=float, default=DEFAULT_MIN_PX,
                        help="smallest text size in px at 1080p (default 18, PC; console 26)")
    parser.add_argument("--mockup", help="also write an SVG sheet of every component state")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        path = Path(args.path)
        if not path.is_file():
            raise InputError(f"File not found: {path}")
        try:
            spec = json.loads(path.read_text(encoding="utf-8-sig"))
        except (ValueError, RecursionError) as exc:  # bad UTF-8, bad JSON, too deep
            raise InputError(f"{path} is not valid UTF-8 JSON: {exc}") from exc
        if not isinstance(spec, dict):
            raise InputError(f"{path} must hold a JSON object")
        if not args.min_px > 0:
            raise InputError("--min-px must be positive")
        mockup = Path(args.mockup) if args.mockup else None
        if mockup and mockup.suffix.lower() != ".svg":
            raise InputError("--mockup must name an .svg file")
        if mockup and mockup.resolve() == path.resolve():
            raise InputError("--mockup must not overwrite the theme spec")
        langs = ([x.strip() for x in args.languages.split(",") if x.strip()]
                 if args.languages is not None else None)
        problems, warnings, data, theme = check(spec, langs, args.min_px)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}) if args.json else f"error: {exc}")
        return 2
    if mockup:
        try:
            mockup.write_text(mockup_svg(theme), encoding="utf-8")
        except OSError as exc:
            message = f"cannot write the mock-up {mockup}: {exc}"
            print(json.dumps({"ok": False, "summary": message, "data": {}, "warnings": [],
                              "next": None}) if args.json else f"error: {message}")
            return 2
        data["mockup"] = str(mockup)
    ok = not problems
    summary = ("UI theme passes: colours, contrast, states, fonts, type and motion."
               if ok else f"{len(problems)} problem(s) in the UI theme.")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2, ensure_ascii=False))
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
