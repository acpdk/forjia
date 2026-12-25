"""A small finished game project that passes the delivery gate, for tests to break one piece at a
time: a mechanics sheet and a menu flow, the feature-qa plan built from them, one route and one
winning bot run per case, the coverage report, an audio map with its cues in the bot log, the
bridge's measure of the sound output, the core-loop card with its progression proven in the bot
log, the completion contract with its ending and genre pieces reached in play, and CREDITS.md."""

import json
import subprocess
import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[1] / "fixtures/design"
ROOT = Path(__file__).resolve().parents[2]
QA = ROOT / "skills/feature-qa/scripts/qa_cases.py"
CONTRACT = json.loads((DESIGN / "completion.json")
                      .read_text(encoding="utf-8"))
GATE = ROOT / "skills/release-checklist/scripts/delivery_gate.py"
CARD = json.loads((DESIGN / "core-loop.json").read_text(encoding="utf-8"))

LESSONS = ROOT / "skills/design-lessons/scripts/lessons.py"
MECHANICS = {"mechanics": [{"id": "drop", "verb": "drop", "rule": "Accept drops the block; "
                            "the stack grows by one.", "feedback": "thud", "core": False}],
             "interactions": []}
MENUS = {"screens": [
    {"id": "title", "kind": "title", "default_focus": "play",
     "items": [{"id": "play", "label": "Play", "to": "gameplay"}]},
    {"id": "gameplay", "kind": "gameplay"},
    {"id": "game_over", "kind": "game_over", "default_focus": "retry",
     "items": [{"id": "retry", "label": "Retry", "to": "gameplay"}]}]}
AUDIO_MAP = {"states": [{"state": "title", "kind": "title", "music": "audio/mus_title.ogg"},
                        {"state": "play", "kind": "play", "music": "audio/mus_play.ogg"},
                        {"state": "game_over", "kind": "menu", "music": "audio/mus_lost.ogg"},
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


def design_review(root: Path) -> None:
    """Every known error of the game answered, each in its own words."""
    path = root / "docs/design-review.json"
    design = {"genres": ["roguelike"], "not_in_game": {"monetisation": "sold once"}}
    write(path, design)
    result = subprocess.run([sys.executable, str(LESSONS), "review", str(path), "--json"],
                            capture_output=True, text=True, encoding="utf-8")
    card = CARD["anti_patterns"]
    owed = [i for i in json.loads(result.stdout)["data"]["owed"] if i not in card]
    write(path, {**design, "answers": {lid: f"rule {n} of the tower keeps this error out"
                                       for n, lid in enumerate(owed)}})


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
    return [{"run": run, "t": 0.0, "event": "run_start"},
            {"run": run, "t": 0.0, "event": "state", "state": "title"},
            {"run": run, "t": 0.2, "event": "audio", "kind": "music", "file": "mus_title.ogg"},
            {"run": run, "t": 5.0, "event": "state", "state": "play"},
            {"run": run, "t": 5.3, "event": "audio", "kind": "music", "file": "mus_play.ogg"},
            {"run": run, "t": 5.5, "event": "action", "what": "drop"},
            {"run": run, "t": 6.0, "event": "audio", "kind": "sfx", "file": "sfx_drop.wav"},
            {"run": run, "t": 12.0, "event": "state", "state": "game_over"},
            {"run": run, "t": 12.2, "event": "audio", "kind": "music", "file": "mus_lost.ogg"},
            {"run": run, "t": 16.0, "event": "state", "state": "play"},
            {"run": run, "t": 16.1, "event": "audio", "kind": "music", "file": "mus_play.ogg"},
            *depth_events(run),
            {"run": run, "t": 20.0, "event": "state", "state": "ending"},
            {"run": run, "t": 20.0, "event": "ending", "id": "lamp-lit"},
            {"run": run, "t": 28.0, "event": "state", "state": "title"},
            {"run": run, "t": 28.1, "event": "audio", "kind": "music", "file": "mus_title.ogg"},
            {"run": run, "t": 32.0, "event": "run_end", "result": "win"}]


def depth_events(run: str = "game") -> list[dict]:
    """The card's progression, variations, choices (two ways) and a repeated loop, in play."""
    events = [{"run": run, "t": 6.1 + i / 10, "event": "progress", "id": step["id"]}
              for i, step in enumerate(CARD["progression"])]
    events += [{"run": run, "t": 7.1 + i / 10, "event": "context", "id": change["id"]}
               for i, change in enumerate(CARD["variation"])]
    events += [{"run": run, "t": 8.0 + i / 10, "event": "choice", "group": choice["id"],
                "option": option} for i, choice in enumerate(CARD["choices"])
               for option in ("a", "b")]
    events += [{"run": run, "t": 9.0 + i / 10, "event": "success", "what": f"secret-{i % 2}"}
               for i in range(4)]
    events += [{"run": run, "t": 10.0 + i / 10, "event": "piece", "id": piece["id"]}
               for i, piece in enumerate(CONTRACT["pieces"]) if "how" in piece]
    return events


HEARD = {"title": {"seen_s": 5.0, "audible_s": 4.9}, "play": {"seen_s": 11.0, "audible_s": 10.8},
         "game_over": {"seen_s": 4.0, "audible_s": 3.9}, "ending": {"seen_s": 1.0,
                                                                  "audible_s": 0.0}}


def make_project(root: Path, longest_s: float = 14.0, engine: str = "web",
                 credits: str | None = "# Credits\n\nMusic: Lantern Keeper OST, CC0.\n",
                 audio_measured: bool = True, heard: dict | None = None) -> Path:
    write(root / "docs/mechanics.json", MECHANICS)
    write(root / "docs/menu-flow.json", MENUS)
    write(root / "docs/audio-map.json", AUDIO_MAP)
    write(root / "docs/core-loop.json", CARD)
    write(root / "docs/completion.json", CONTRACT)
    write(root / "game.yaml", "game:\n  name: Lantern Keeper\n  scope: indie\n"
          "  genre: roguelike\n")
    write(root / ".forjia/fun-gate.json",
          (DESIGN / "fun-gate-bot.json").read_text(encoding="utf-8"))
    design_review(root)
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
             "longest_s": longest_s, "sources": 1, "wall": 21.0,
             "states": HEARD if heard is None else heard} if audio_measured else None
    bot_run(root / ".forjia/bot-runs/final-review/game", game, music_events(), engine, audio)
    if credits is not None:
        write(root / "CREDITS.md", credits)
    return root
