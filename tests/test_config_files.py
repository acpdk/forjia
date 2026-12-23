import json

import pytest

from forjia.envelope import BadInput
from forjia.install import config_files as cf


def test_json_set_and_delete_keep_other_keys(tmp_path):
    data = {"theme": "dark", "mcpServers": {"other": {"command": "x"}}}
    created = cf.json_set(data, ["mcpServers", "forjia"], {"command": "forjia"})
    assert created == []
    assert data["mcpServers"]["other"] == {"command": "x"}
    cf.json_delete(data, ["mcpServers", "forjia"], created)
    assert data == {"theme": "dark", "mcpServers": {"other": {"command": "x"}}}


def test_json_delete_removes_only_parents_it_created():
    data = {"theme": "dark"}
    created = cf.json_set(data, ["mcp", "forjia"], {"type": "local"})
    assert created == ["mcp"]
    cf.json_delete(data, ["mcp", "forjia"], created)
    assert data == {"theme": "dark"}


def test_backup_never_overwrites_a_different_backup(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"v": 1}))
    first = cf.backup(path)
    path.write_text(json.dumps({"v": 2}))
    second = cf.backup(path)
    assert first.name == "settings.json.bak"
    assert second.name == "settings.json.1.bak"
    assert json.loads(first.read_text()) == {"v": 1}


def test_toml_upsert_and_remove_round_trip():
    original = 'model = "o3"\n\n[mcp_servers.other]\ncommand = "foo"\n\n[profiles.x]\na = 1\n'
    added = cf.toml_upsert(original, "mcp_servers.forjia", {"command": "forjia", "args": ["mcp"]})
    assert '[mcp_servers.forjia]\ncommand = "forjia"\nargs = ["mcp"]' in added
    assert cf.toml_table_names(added, "mcp_servers") == ["other", "forjia"]
    replaced = cf.toml_upsert(added, "mcp_servers.forjia", {"command": "/bin/forjia"})
    assert replaced.count("[mcp_servers.forjia]") == 1
    assert cf.toml_remove(replaced, "mcp_servers.forjia") == original


def test_toml_remove_includes_subtables():
    text = (
        '[mcp_servers.forjia]\ncommand = "forjia"\n'
        '[mcp_servers.forjia.env]\nA = "1"\n[other]\nb = 2\n'
    )
    assert cf.toml_remove(text, "mcp_servers.forjia") == "[other]\nb = 2\n"


@pytest.mark.parametrize("value", [None, [], "x"])
def test_json_set_says_when_the_file_holds_something_else(value):
    with pytest.raises(BadInput, match="mcpServers"):
        cf.json_set({"mcpServers": value}, ["mcpServers", "forjia"], {})
