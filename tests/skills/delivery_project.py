"""A small finished game project that passes the delivery gate, for tests to break one piece at a
time: a mechanics sheet and a menu flow, the feature-qa plan built from them, one route and one
winning bot run per case, the coverage report, an audio map with its cues in the bot log, the
bridge's measure of the sound output, and CREDITS.md."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QA = ROOT / "skills/feature-qa/scripts/qa_cases.py"
GATE = ROOT / "skills/release-checklist/scripts/delivery_gate.py"

MECHANICS = {"mechanics": [{"id": "drop", "verb": "drop", "rule": "Accept drops the block; "
                            "the stack grows by one.", "feedback": "thud", "core": False}],
             "interactions": []}
MENUS = {"screens": [
    {"id": "title", "kind": "title", "default_focus": "play",
     "items": [{"id": "play", "label": "Play", "to": "gameplay"}]},
    {"id": "gameplay", "kind": "gameplay"}]}
AUDIO_MAP = {"states": [{"state": "title", "kind": "title", "music": "audio/mus_title.ogg"},
                        {"state": "play", "kind": "play", "music": "audio/mus_play.ogg"},
                        {"state": "ending", "kind": "ending", "silence": "the tower stands"}],
             "events": [{"event": "drop", "sound": "audio/sfx_drop.wav"}]}


def write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else json.dumps(data, indent=1)
    path.write_text(text, encoding="utf-8")


def qa(root: Path, *args) -> tuple[int, dict]:
    result = subprocess.run([sys.executable, str(QA), *map(str, args), "--json"], cwd=root,
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, json.loads(result.stdout)


def gate(root: Path, *args) -> tuple[int, dict]:
    result = subprocess.run([sys.executable, str(GATE), "--root", str(root), *map(str, args),
                             "--json"], capture_output=True, text=True, encoding="utf-8")
    return result.returncode, json.loads(result.stdout)


def case_route(case: dict) -> dict:
    """A route that checks a state before and after one press, as feature-qa asks."""
    before = {"probe": 0}
    after = {"probe": 0 if case.get("steady") else 1}
    if case["kind"] == "screen":
        before.update({"ui.screen": case["screen"], "ui.focus": case.get("focus") or ""})
    if case.get("opens"):
        after["ui.screen"] = case["opens"][0]
    return {"level": f"qa.{case['id']}", "start": "index.html", "goal_at": "end",
            "controls": {"accept": "Enter"}, "goal": after, "timeout_s": 30,
            "steps": [{"expect": before}, {"press": "Enter"}, {"expect": after}]}


def bot_run(folder: Path, route: dict, events: list[dict], engine: str = "web",
            audio: dict | None = None) -> None:
    write(folder / "route.json", route)
    write(folder / "events.jsonl", "".join(json.dumps(e) + "\n" for e in events))
    write(folder / "result.json", {"level": route["level"], "outcome": "win", "passed": True,
                                   "cheats": False, "log_errors": [], "policy": "scripted",
                                   "engine": engine,
                                   "audio_out": audio or {"measured": False}})


def music_events(run: str = "game") -> list[dict]:
    """The game's own audio events for a whole game: every state with its cue."""
    return [{"run": run, "t": 0.0, "event": "state", "state": "title"},
            {"run": run, "t": 0.2, "event": "audio", "kind": "music", "file": "mus_title.ogg"},
            {"run": run, "t": 5.0, "event": "state", "state": "play"},
            {"run": run, "t": 5.3, "event": "audio", "kind": "music", "file": "mus_play.ogg"},
            {"run": run, "t": 6.0, "event": "audio", "kind": "sfx", "file": "sfx_drop.wav"},
            {"run": run, "t": 20.0, "event": "state", "state": "ending"},
            {"run": run, "t": 21.0, "event": "run_end", "result": "win"}]


def make_project(root: Path, longest_s: float = 14.0, engine: str = "web",
                 credits: str | None = "# Credits\n\nMusic: Lantern Keeper OST, CC0.\n",
                 audio_measured: bool = True) -> Path:
    write(root / "docs/mechanics.json", MECHANICS)
    write(root / "docs/menu-flow.json", MENUS)
    write(root / "docs/audio-map.json", AUDIO_MAP)
    code, out = qa(root, "plan", "--mechanics", "docs/mechanics.json",
                   "--menus", "docs/menu-flow.json")
    assert code == 0, out
    plan = json.loads((root / "docs/qa/test-plan.json").read_text(encoding="utf-8"))
    for case in plan["cases"]:
        route = case_route(case)
        write(root / case["route"], route)
        bot_run(root / ".forjia/bot-runs/feature-qa" / case["id"], route, [])
    code, out = qa(root, "check", "docs/qa/test-plan.json", "--runs", ".forjia/bot-runs",
                   "--report", "docs/qa/coverage.md")
    assert code == 0, out
    game = {"level": "game", "start": "index.html", "goal": {"level.complete": True},
            "steps": [{"go": "exit:door"}]}
    audio = {"measured": True, "peak": 0.3, "max_peak": 0.4, "audible_s": longest_s,
             "longest_s": longest_s, "sources": 1} if audio_measured else None
    bot_run(root / ".forjia/bot-runs/final-review/game", game, music_events(), engine, audio)
    if credits is not None:
        write(root / "CREDITS.md", credits)
    return root
