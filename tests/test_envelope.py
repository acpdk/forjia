import json

from forjia.envelope import (
    EXIT_BAD_INPUT,
    EXIT_FAILED,
    EXIT_OK,
    EXIT_TOOL_MISSING,
    BadInput,
    ToolMissing,
    checked,
    emit,
    ok,
)

KEYS = {"ok", "summary", "data", "warnings", "next"}


def test_ok_envelope_has_exactly_the_contract_keys():
    envelope = ok("done", {"a": 1}, ["careful"], next="forjia doctor")
    assert set(envelope.to_dict()) == KEYS
    assert envelope.code() == EXIT_OK


def test_checked_fails_with_problems():
    envelope = checked(["bad"], "fine", "broken", {"x": 1})
    assert not envelope.ok
    assert envelope.summary == "broken"
    assert envelope.data == {"x": 1, "problems": ["bad"]}
    assert envelope.code() == EXIT_FAILED


def test_errors_map_to_exit_codes():
    assert BadInput("nope").envelope().code() == EXIT_BAD_INPUT
    missing = ToolMissing("ffmpeg", "install it", "measure loudness").envelope()
    assert missing.code() == EXIT_TOOL_MISSING
    assert missing.data == {"missing_tool": "ffmpeg", "install": "install it"}


def test_emit_prints_json(capsys):
    assert emit(ok("hello")) == EXIT_OK
    assert json.loads(capsys.readouterr().out)["summary"] == "hello"


def test_cli_bad_input_exit_code(forjia):
    code, envelope = forjia("asset", "check", "missing.glb")
    assert code == EXIT_BAD_INPUT
    assert envelope["ok"] is False
    assert set(envelope) == KEYS


def test_blender_run_passes_arguments_after_double_dash():
    from forjia.cli import build_parser

    args = build_parser().parse_args(
        ["blender", "run", "mesh_report", "--blend", "a.blend", "--", "--collection", "Heroes"])
    assert args.blend == "a.blend"
    assert args.script_args == ["--collection", "Heroes"]
