"""The music the audio map promises is heard in the bot runs."""

from __future__ import annotations

import json
from pathlib import Path

from delivery_files import MENUS, results, sibling

AUDIO_MAP = "docs/audio-map.json"

# Engines whose bot bridge does not measure the audio output yet (docs/debt.md D40): their
# music is proved by the game's own audio events only, with a warning.
UNMEASURED_ENGINES = {"unreal"}

# Menu screens that need music: a map state must cover each one (by its id, its `screens`
# list, or kind title for the title screen). True: a reasoned silence is allowed instead.
SCREEN_MUSIC = {"title": False, "main_menu": False, "game_over": False, "results": False,
                "pause": True}
MIN_HEARD_SHARE = 0.5  # music must sound for half of a state's time on screen; common practice
LEVELS = "docs/levels/progression.json"


def covers(state: dict, screen: str, kind: str) -> bool:
    shown = state.get("screens") if isinstance(state.get("screens"), list) else []
    return state["state"] == screen or screen in shown or \
        (kind == "title" and state.get("kind") == "title")


def screen_problems(data: dict, root: Path) -> list[str]:
    """Every menu screen that needs music has a map state with music."""
    path = root / MENUS
    if not path.is_file():
        return []
    try:
        flow = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return [f"{MENUS}: cannot read: {exc}"]
    screens = flow.get("screens") if isinstance(flow, dict) else None
    problems = []
    for screen in screens if isinstance(screens, list) else []:
        if not isinstance(screen, dict) or screen.get("kind") not in SCREEN_MUSIC:
            continue
        sid, kind = str(screen.get("id")), screen["kind"]
        found = [s for s in data["states"] if covers(s, sid, kind)]
        if not found:
            problems.append(f"the {kind} screen {sid} has no state in {AUDIO_MAP}: give it its "
                            "music (or name it in a state's 'screens' list)")
        elif not any(s.get("music") for s in found) and \
                not (SCREEN_MUSIC[kind] and any(s.get("silence") for s in found)):
            problems.append(f"the {kind} screen {sid} has no music in {AUDIO_MAP}")
    return problems


def heard_problems(data: dict, measured: list[dict], start_within_s: float) -> list[str]:
    """Each music state sounded for at least half of the time the bot spent on it."""
    problems = []
    for state in data["states"]:
        if not state.get("music"):
            continue
        names = {state["state"], *(state.get("screens") or [])}
        seen = heard = 0.0
        for run in measured:
            for name, row in (run["audio_out"].get("states") or {}).items():
                if name in names or (state.get("kind") == "title" and name == "title"):
                    seen += float(row.get("seen_s") or 0)
                    heard += float(row.get("audible_s") or 0)
        if seen < start_within_s:
            problems.append(f"state {state['state']} was on screen for {seen:.1f} s in the "
                            f"measured bot runs: hold the bot on it for at least "
                            f"{start_within_s:.0f} s (a hold or wait step, in a route with "
                            '"sound": true) so its music is heard')
        elif heard < MIN_HEARD_SHARE * seen:
            problems.append(f"state {state['state']}: the bridge heard sound for {heard:.1f} of "
                            f"{seen:.1f} s on screen: its music {state['music']} does not play")
    return problems


def music_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    audio = sibling("audio-to-engine", "check_audio_map")
    problems, warnings = [], []
    path = root / AUDIO_MAP
    if not path.is_file():
        return [f"{AUDIO_MAP} is missing: the audio direction names the music of every game "
                "state (audio-to-engine)"], warnings, {}
    try:
        data = audio.load_map(path)
    except audio.InputError as exc:
        return [str(exc)], warnings, {}
    without = audio.left_out(root)
    if "music" not in without and not any(s.get("music") for s in data["states"]):
        problems.append(f"{AUDIO_MAP} gives no state a music track: the game has no music")
    try:
        levels = audio.level_ids(root / LEVELS) if (root / LEVELS).is_file() else []
        problems += [f"{AUDIO_MAP}: {p}" for p in audio.later_problems(data, root)]
    except audio.InputError as exc:
        levels, problems = [], [*problems, str(exc)]
    problems += [f"{AUDIO_MAP}: {p}" for p in audio.plan_problems(data, None, levels, without)]
    if "music" in without:
        return problems, ["the game has no music because the person asked for none"], \
            {"left_out": sorted(without)}
    problems += screen_problems(data, root)
    existing = [r for r in runs if r.exists()]
    try:
        logs, fast = audio.read_logs(existing) if existing else ({}, set())
    except audio.InputError as exc:
        logs, problems = {}, [*problems, f"bot logs: {exc}"]
    if not logs:
        problems.append("no bot logs (.jsonl) in the runs: play the whole game with the bot")
    else:
        problems += [f"music cues: {p}" for p in audio.play_problems(data, logs, "music", fast)]
    played = results(existing)
    measured = [r for r in played if isinstance(r.get("audio_out"), dict)
                and r["audio_out"].get("measured") is True]
    longest = max((float(r["audio_out"].get("longest_s") or 0) for r in measured), default=0.0)
    need = sibling("audio-to-engine", "sound_files").MIN_MUSIC_S
    engines = {str(r.get("engine")) for r in played if r.get("engine")}
    if measured and longest < need:
        problems.append(f"the bridge heard sound for at most {longest:.1f} s in a row in any "
                        f"bot run (music needs {need:.0f} s): short effects or a silent "
                        "AudioContext are not a music track")
    elif not measured and engines and engines <= UNMEASURED_ENGINES:
        warnings.append(f"the {', '.join(sorted(engines))} bridge does not measure the sound "
                        "output yet: music is proved by the game's own audio events only")
    elif not measured:
        problems.append("no bot run measured the sound the game really plays: replay the full "
                        "game with `forjia play run` (its bridge measures the audio output of the "
                        'route whose level is "game" and of any route with "sound": true)')
    if measured:
        problems += heard_problems(
            data, measured, sibling("audio-to-engine", "sound_runs").START_WITHIN_S)
    return problems, warnings, {"measured_runs": len(measured), "longest_audible_s": longest}
