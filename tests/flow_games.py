"""What the tests of the flow share: a game folder, stages that fail and calling a hook."""

import json
import os
from pathlib import Path

from forjia.flow import context, hooks, stages


def fake_stages(monkeypatch, failing: dict[str, list[str]]):
    """Replace each stage's check: a stage fails with the problems given for it."""
    swapped = tuple(stages.Stage(s.id, s.title, s.skill, s.do, s.modes,
                                 (lambda _ctx, sid=s.id: failing.get(sid, [])), s.person,
                                 s.deliverables)
                    for s in stages.STAGES)
    monkeypatch.setattr(stages, "STAGES", swapped)
    monkeypatch.setattr(stages, "phase_stop", lambda ctx: False)


def game(root: Path, mode: str = "oneshot") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "game.yaml").write_text(
        f"game:\n  name: Lantern Keeper\n  scope: jam\ncollaboration:\n  mode: {mode}\n",
        encoding="utf-8")
    return root


def hook(agent: str, event: str, payload: dict) -> dict | None:
    out, code = hooks.run(agent, event, json.dumps(payload))
    assert code == 0
    return json.loads(out) if out.strip() else None


def games_folder(tmp_path, monkeypatch) -> tuple[Path, Path, Path]:
    """A folder where session "maker" asked for a game, with two games made there since."""
    fake_stages(monkeypatch, {"delivery": ["no CREDITS"]})
    parent = tmp_path / "work" / "games"
    parent.mkdir(parents=True)
    hook("claude-code", "UserPromptSubmit", {"cwd": str(parent), "session_id": "maker",
                                             "prompt": "Make me a small game"})
    first, second = game(parent / "first"), game(parent / "second")
    now = (parent / context.MARKER).stat().st_mtime
    os.utime(first / "game.yaml", (now + 10, now + 10))
    os.utime(second / "game.yaml", (now + 20, now + 20))
    return parent, first, second
