"""Tests for skills/tool-setup/scripts/check_mcp_config.py."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/tool-setup/scripts/check_mcp_config.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def write(tmp_path, data, name="mcp.json"):
    path = tmp_path / name
    path.write_text(json.dumps(data))
    return path


def test_clean_config_passes(tmp_path):
    path = write(tmp_path, {"mcpServers": {
        "forjia": {"command": "/usr/bin/forjia", "args": ["mcp"]},
        "blender": {"command": "uvx", "args": ["blender-mcp==1.2.0"],
                    "env": {"API_KEY": "${BLENDER_KEY}"}},
        "local": {"url": "http://127.0.0.1:8080/mcp"}}})
    code, report = run(path)
    assert code == 0, report


def test_unpinned_is_warning_and_strict_fails(tmp_path):
    path = write(tmp_path, {"mcpServers": {"blender": {"command": "uvx", "args": ["blender-mcp"]}}})
    code, report = run(path)
    assert code == 0
    assert report["servers"][f"{path}:blender"]["warnings"]
    assert run(path, "--strict")[0] == 1


def test_problems(tmp_path):
    path = write(tmp_path, {"mcp": {
        "a": {"type": "local", "command": ["npx", "some-server@latest", "--host", "0.0.0.0"]},
        "b": {"type": "remote", "url": "http://example.com/mcp"},
        "c": {"command": "x", "env": {"GITHUB_TOKEN": "ghp_abcdefghijklmnop"}}}})
    code, report = run(path)
    assert code == 1
    servers = report["servers"]
    assert len(servers[f"{path}:a"]["problems"]) == 2
    assert servers[f"{path}:b"]["problems"]
    assert servers[f"{path}:c"]["problems"]


def test_bad_input(tmp_path):
    path = write(tmp_path, {"other": {}})
    assert run(path)[0] == 2
    assert run(tmp_path / "missing.json")[0] == 2
