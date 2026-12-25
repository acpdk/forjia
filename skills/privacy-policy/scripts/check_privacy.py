#!/usr/bin/env python3
"""Check that a game's privacy policy, its facts file and the project say the same.

scan   list the signals of player data in a project: network, ads, analytics, crash reports,
       accounts, purchases, device permissions and identifiers
check  privacy.json is complete, explains every signal of --project, and --policy tells it all

The scan reads names in text files. It does not see compiled plugins or an engine's own modules:
list those by hand. Not legal advice.

Exit codes: 0 fine (scan: also when it finds signals), 1 problems, 2 bad input.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SIGNALS = {name: re.compile(pattern, re.IGNORECASE) for name, pattern in {
    "network": r"\bHTTPRequest\b|\bHTTPClient\b|UnityWebRequest|System\.Net\b|FHttpModule|\bfetch\("
               r"|StreamPeerTCP|PacketPeerUDP|MultiplayerPeer|netcode\.gameobjects|\bphoton|\bmirror\.asmdef"
               r"|using Mirror\b|cloud-?save"
               r"|XMLHttpRequest|\bWebSocket|sendBeacon|WebRTCPeer|\baxios\b",
    "ads": r"admob|GoogleMobileAds|com\.unity\.ads|com\.unity\.services\.levelplay|applovin"
           r"|ironsource|adsbygoogle",
    "analytics": r"services\.analytics|gameanalytics|firebase|google-analytics|googletagmanager"
                 r"|\bgtag\("
                 r"|posthog|mixpanel|amplitude-|@amplitude|appsflyer|FAnalytics",
    "crash-reports": r"\bsentry|crashlytics|bugsnag|cloud.?diagnostics|backtrace-(unity|io)",
    "accounts": r"firebase.?auth|services\.authentication|playfab|play.?games.?services"
                r"|GooglePlayGames|\bGameKit\b|EOSSDK|OnlineSubsystem|\bnakama\b|\bsupabase\b",
    "purchases": r"com\.unity\.purchasing|\bStoreKit\b|BillingClient|revenuecat",
    "permissions": r"permission\.(ACCESS_(FINE|COARSE)_LOCATION|RECORD_AUDIO|CAMERA|READ_CONTACTS)"
                   r"|permissions/(access_(fine|coarse)_location|record_audio|camera"
                   r"|read_contacts)=true|getUserMedia|navigator\.geolocation",
    "identifiers": r"deviceUniqueIdentifier|get_unique_id\(|advertisingIdentifier"
                   r"|permission\.AD_ID|GetDeviceId",
}.items()}
TEXT = {".gd", ".cs", ".cpp", ".h", ".hpp", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".html", ".lua",
        ".json", ".cfg", ".godot", ".uproject", ".uplugin", ".ini", ".xml", ".plist", ".gradle",
        ".kts", ".cjs", ".vue", ".svelte", ".gdextension", ".asmdef", ".tscn"}
SKIP = {"node_modules", ".git", "Library", "Intermediate", "DerivedDataCache", ".godot", ".forjia",
        ".venv", "package-lock.json"}
# Skipped only at the top of the project: deeper, these names may hold the game's own code.
SKIP_AT_ROOT = {"Temp", "Logs", "Saved", "Binaries", "dist", "build", "builds", "release", "docs",
                "store", "tests", "obj"}
MAX_BYTES = 2_000_000
FIELDS = ("game", "developer", "contact", "policy_date")
PERSONAL = ("developer", "contact", "policy_date")  # only the person can fill these
ROW = ("data", "source", "purpose", "shared_with", "kept", "deletion")
BLANK = re.compile(r"<[^<>\n]*[^\W\d_][^<>\n]*>")
NOBODY = {"nobody", "no one", "none"}


def skipped(project: Path) -> list[str]:
    return sorted(name for name in SKIP_AT_ROOT if (project / name).is_dir())


def scan(project: Path) -> dict[str, list[str]]:
    if not project.is_dir():
        raise ValueError(f"no such folder: {project}")
    found: dict[str, list[str]] = {}
    for folder, folders, files in os.walk(project):
        skip = SKIP | SKIP_AT_ROOT if Path(folder) == project else SKIP
        folders[:] = sorted(name for name in folders if name not in skip)
        for name in sorted(files):
            path = Path(folder) / name
            if (name in SKIP or path.suffix.lower() not in TEXT or not path.is_file()
                    or path.stat().st_size > MAX_BYTES):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for signal, pattern in SIGNALS.items():
                if pattern.search(text):
                    found.setdefault(signal, []).append(path.relative_to(project).as_posix())
    return found


def filled(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not BLANK.search(value)


def fact_problems(facts: dict, published: bool, draft: bool) -> list[str]:
    found = [f"{key}: missing or still blank" for key in FIELDS
             if not filled(facts.get(key)) and not (draft and key in PERSONAL)]
    if filled(facts.get("policy_date")):
        try:
            datetime.date.fromisoformat(facts["policy_date"])
        except ValueError:
            found.append("policy_date: not a date (YYYY-MM-DD)")
    if not isinstance(facts.get("for_children"), bool):
        found.append("for_children: must be true or false")
    if not isinstance(facts.get("collects"), list):
        found.append("collects: must be a list; an empty one means the game collects nothing")
    for number, row in enumerate(rows(facts), 1):
        found += [f"collects {number}.{key}: missing or still blank" for key in ROW
                  if not filled(row.get(key))]
    url = facts.get("policy_url")
    if published and not (isinstance(url, str) and re.match(r"https://[^\s/]+\.[^\s/]+", url)
                          and "example.com" not in url and not BLANK.search(url)):
        found.append("policy_url: must be the public https address of the page")
    if published and isinstance(url, str) and url.lower().split("?")[0].endswith(".pdf"):
        found.append("policy_url: Google Play does not take a PDF")
    return found


def rows(facts: dict) -> list[dict]:
    listed = facts.get("collects")
    if not isinstance(listed, list):
        return []
    if not all(isinstance(row, dict) for row in listed):
        raise ValueError("collects: each entry must be an object")
    return listed


def signal_problems(facts: dict, found: dict[str, list[str]]) -> list[str]:
    explained = facts.get("signals") or {}
    if not isinstance(explained, dict):
        raise ValueError("signals: must be an object of signal and sentence")
    return [f"signals.{name}: found in {', '.join(files[:3])}; say in one sentence what it does "
            "with player data (and add it to collects if it collects)"
            for name, files in found.items() if not filled(explained.get(name))]


def holds(text: str, value: str) -> bool:
    return " ".join(value.split()).casefold() in " ".join(text.split()).casefold()


def headings(text: str) -> int:
    return len(re.findall(r"^#{1,6}\s+\S", text, re.MULTILINE))


def policy_problems(facts: dict, name: str, text: str, original: str | None,
                    draft: bool) -> list[str]:
    found = []
    theirs = [facts.get(key) for key in PERSONAL] if draft else []
    if not re.search(r"^#\s+\S", text, re.MULTILINE):
        found.append(f"{name}: no title (`# ...`)")
    blanks = [blank for blank in BLANK.findall(text)
              if blank not in theirs
              and not re.match(r"<(https?://|mailto:|[^<>@\s]+@)", blank)]
    if blanks:
        found.append(f"{name}: still blank: {', '.join(blanks[:3])}")
    wanted = {key: facts.get(key) for key in ("game", "developer", "contact")}
    if original is None:
        wanted["policy_date"] = facts.get("policy_date")
        for number, row in enumerate(rows(facts), 1):
            wanted[f"collects {number}.data"] = row.get("data")
            if str(row.get("shared_with")).strip().casefold() not in NOBODY:
                wanted[f"collects {number}.shared_with"] = row.get("shared_with")
    elif headings(text) != headings(original):
        found.append(f"{name}: {headings(text)} sections, the policy has {headings(original)}")
    found += [f"{name}: does not say {key} ({value})" for key, value in wanted.items()
              if filled(value) and not holds(text, value)]
    return found


def read(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    look = commands.add_parser("scan", help="signals of player data in a project")
    look.add_argument("project", help="folder of the game project")
    check = commands.add_parser("check", help="facts, project and policy agree")
    check.add_argument("facts", help="docs/privacy/privacy.json")
    check.add_argument("--project", help="folder of the game project, to compare its signals")
    check.add_argument("--policy", help="the policy in its first language (Markdown)")
    check.add_argument("--translation", action="append", default=[],
                       help="the policy in another language; repeatable, needs --policy")
    check.add_argument("--published", action="store_true", help="policy_url must be filled")
    check.add_argument("--draft", action="store_true",
                       help="accept the blanks only the person can fill: name, contact, date")
    for command in (look, check):
        command.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    if args.command == "scan":
        found = scan(Path(args.project))
        left_out = skipped(Path(args.project))
        report = {"ok": True, "signals": found, "skipped": left_out}
        said = "\n".join(f"{name}: {', '.join(files)}" for name, files in found.items()) or (
            "No signal in the text files. List the plugins by hand too before you trust it.")
        if left_out:
            said += f"\nNot read, at the top of the project: {', '.join(left_out)}"
    else:
        if args.draft and args.published:
            raise ValueError("--draft and --published exclude each other")
        if args.translation and not args.policy:
            raise ValueError("--translation needs --policy")
        facts = json.loads(read(args.facts))
        if not isinstance(facts, dict):
            raise ValueError("the facts file must be an object")
        problems = fact_problems(facts, args.published, args.draft)
        if args.project:
            problems += signal_problems(facts, scan(Path(args.project)))
        if args.policy:
            policy = read(args.policy)
            problems += policy_problems(facts, args.policy, policy, None, args.draft)
            for name in args.translation:
                problems += policy_problems(facts, name, read(name), policy, args.draft)
        report = {"ok": not problems, "problems": problems,
                  "needs_advice": facts.get("for_children") is True}
        said = "\n".join(problems) or "The facts and the policy agree."
        if report["needs_advice"]:
            said += "\nThe game is for children: get legal advice before release."
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else said)
    return 0 if report["ok"] else 1



if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
