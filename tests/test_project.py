import json
from pathlib import Path

from forjia import yamlio
from forjia.project.game_file import schema
from forjia.project.schema_check import validate

ROOT = Path(__file__).resolve().parents[1]
GAME = {
    "game": {"name": "lantern-keeper", "pitch": "A keeper defends the coast from storms.",
             "dims": "3d", "genre": "action-adventure", "scope": "indie",
             "targets": ["windows", "linux"], "multiplayer": "none"},
    "host": {"os": "linux", "arch": "x64", "gpu": {"vendor": "nvidia", "vram_gb": 8},
             "ram_gb": 32},
    "engine": {"name": "godot", "version": "4.8", "language": "gdscript",
               "access": ["cli", "mcp"]},
    "tools": {"modeling": {"name": "blender", "version": "5.0", "access": ["cli", "mcp"]}},
    "conventions": {"units": "meters", "up_axis": "y", "exchange_3d": "gltf",
                    "exchange_audio": "ogg"},
    "budgets": {"triangles_hero_character": 30000, "texture_memory_mb": 1024},
    "milestone": "prototype",
}


def test_architecture_example_is_valid():
    assert validate(GAME, schema()) == []


def test_enums_required_and_types_are_enforced():
    broken = json.loads(json.dumps(GAME))
    broken["game"]["scope"] = "huge"
    broken["engine"]["access"] = ["cli", "telepathy"]
    broken["budgets"]["texture_memory_mb"] = "lots"
    del broken["milestone"]
    errors = "\n".join(validate(broken, schema()))
    assert "$.game.scope" in errors
    assert "$.engine.access[1]" in errors
    assert "$.budgets.texture_memory_mb" in errors
    assert "missing required 'milestone'" in errors


def test_collaboration_questions_level_is_checked():
    chosen = json.loads(json.dumps(GAME))
    chosen["collaboration"] = {"questions": "many"}
    assert validate(chosen, schema()) == []
    chosen["collaboration"]["questions"] = "lots"
    assert "$.collaboration.questions" in "\n".join(validate(chosen, schema()))


def test_device_profiles_are_checked():
    chosen = json.loads(json.dumps(GAME))
    chosen["game"]["platform"] = {"profiles": [
        {"device": "pc", "orientation": "landscape", "resolutions": ["1920x1080", "3840x2160"]},
        {"device": "mobile", "orientation": "portrait", "resolutions": ["1080x2400"]}]}
    assert validate(chosen, schema()) == []
    chosen["game"]["platform"]["profiles"][1] = {"device": "tv", "resolutions": ["4k"],
                                                 "dpi": 400}
    errors = "\n".join(validate(chosen, schema()))
    assert "profiles[1].device" in errors
    assert "profiles[1].resolutions[0]" in errors
    assert "dpi" in errors


def test_init_then_validate(tmp_path, forjia):
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps(GAME), encoding="utf-8")
    code, envelope = forjia("project", "init", "--answers", answers, "--dir", tmp_path / "game")
    assert code == 0, envelope
    written = yamlio.load(tmp_path / "game" / "game.yaml")
    assert written == GAME
    code, envelope = forjia("project", "validate", tmp_path / "game")
    assert code == 0
    code, _ = forjia("project", "init", "--answers", answers, "--dir", tmp_path / "game")
    assert code == 2  # refuses to overwrite without --force


def test_init_dry_run_writes_nothing(tmp_path, forjia):
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps(GAME), encoding="utf-8")
    code, _ = forjia("project", "init", "--answers", answers, "--dir", tmp_path, "--dry-run")
    assert code == 0
    assert not (tmp_path / "game.yaml").exists()


def test_the_style_families_are_the_ones_with_a_profile():
    # nine families had a profile that game.yaml refused
    profiles = json.loads((ROOT / "skills/art-style-profiles/assets/profiles.json").read_text(
        encoding="utf-8"))["families"]
    allowed = schema()["properties"]["game"]["properties"]["style_family"]["enum"]
    assert sorted(allowed) == sorted(profiles)
