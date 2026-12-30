import asyncio
import importlib.util
import json

import pytest

from conftest import write_skill

pytestmark = pytest.mark.skipif(importlib.util.find_spec("mcp") is None,
                                reason="mcp SDK not installed")
EXPECTED_TOOLS = {"env_detect", "forjia_doctor", "skills_list", "skill_read", "project_init",
                  "project_validate", "setup_plan", "asset_check", "audio_report", "texture_pack",
                  "blender_run", "export_asset", "engine_op", "budget", "review",
                  "log_digest", "test_digest", "shot_reduce", "project_map", "tokens_report",
                  "play_run", "play_check", "flow_next", "flow_status", "graphics_test",
                  "system_monitor", "network_test", "asset_search", "asset_download",
                  "asset_licences"}


def _text(result) -> dict:
    content = result.content if hasattr(result, "content") else result[0]
    return json.loads(content[0].text)


def test_server_exposes_the_small_tool_set(tmp_path, monkeypatch):
    from forjia.mcp.server import build_server

    write_skill(tmp_path / "skills", "alpha")
    monkeypatch.setenv("FORJIA_SKILLS_DIR", str(tmp_path / "skills"))
    server = build_server()
    tools = asyncio.run(server.list_tools())
    assert {t.name for t in tools} == EXPECTED_TOOLS
    listed = _text(asyncio.run(server.call_tool("skills_list", {})))
    assert listed["ok"] and listed["data"]["skills"][0]["name"] == "alpha"
    escaped = _text(asyncio.run(server.call_tool("skill_read",
                                                 {"name": "alpha", "file": "../../x"})))
    assert escaped["ok"] is False
