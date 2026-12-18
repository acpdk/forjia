"""forjia.setup.fetch: the setup actions that replace editor menus, run against fake downloads."""

import io
import json
import tarfile
import zipfile

import pytest

from forjia.setup import fetch


def zip_bytes(files: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue()


def tar_bytes(files: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, text in files.items():
            data = text.encode()
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def opener_of(responses: dict[str, bytes]):
    def opener(url: str) -> bytes:
        return responses[url]
    return opener


def release(assets=(), zipball="https://example.test/zipball"):
    return json.dumps({"tag_name": "v1.0", "zipball_url": zipball,
                       "assets": [{"name": n, "browser_download_url": f"https://example.test/{n}"}
                                  for n in assets]}).encode()


def test_archive_and_release_assets_unpack_into_the_tools_folder(tmp_path):
    opener = opener_of({
        "https://broth.test/butler": zip_bytes({"butler": "#!/bin/sh\n"}),
        "https://api.github.com/repos/acme/enc/releases/latest":
            release(["enc-1.0-windows-x64.zip", "enc-1.0-linux-x64.zip"]),
        "https://example.test/enc-1.0-linux-x64.zip": tar_bytes({"bin/enc": "x"}),
    })
    target = fetch.install_tool("butler", "https://broth.test/butler", opener, tmp_path)
    assert (target / "butler").is_file()
    target = fetch.install_tool("enc", {"repo": "acme/enc", "asset": r"linux-x64\.zip$"},
                                opener, tmp_path)
    assert (target / "bin" / "enc").is_file()
    with pytest.raises(ValueError, match="no asset"):
        fetch.install_tool("enc", {"repo": "acme/enc", "asset": "macos"}, opener, tmp_path)


def test_archive_entries_cannot_leave_their_folder(tmp_path):
    with pytest.raises(ValueError, match="escapes"):
        fetch.unpack(zip_bytes({"../evil.txt": "x"}), tmp_path / "out")
    assert not (tmp_path / "evil.txt").exists()


def test_godot_addon_is_copied_and_enabled(tmp_path):
    project = tmp_path / "game"
    project.mkdir()
    (project / "project.godot").write_text('config_version=5\n\n[application]\n\n'
                                           'config/name="Lantern Keeper"\n', encoding="utf-8")
    opener = opener_of({
        "https://api.github.com/repos/bitwes/Gut/releases/latest": release(),
        "https://example.test/zipball": zip_bytes({
            "bitwes-Gut-abc/addons/gut/plugin.cfg": "[plugin]\n",
            "bitwes-Gut-abc/addons/gut/gut_cmdln.gd": "extends SceneTree\n",
            "bitwes-Gut-abc/README.md": "x"}),
    })
    target = fetch.godot_addon(project, "bitwes/Gut", "gut", opener)
    assert (target / "gut_cmdln.gd").is_file()
    text = (project / "project.godot").read_text(encoding="utf-8")
    assert 'enabled=PackedStringArray("res://addons/gut/plugin.cfg")' in text
    fetch.enable_godot_plugin(project / "project.godot", "other")
    text = (project / "project.godot").read_text(encoding="utf-8")
    assert text.count("[editor_plugins]") == 1
    assert '"res://addons/gut/plugin.cfg", "res://addons/other/plugin.cfg"' in text
    fetch.enable_godot_plugin(project / "project.godot", "gut")
    assert (project / "project.godot").read_text(encoding="utf-8") == text


def test_export_templates_match_the_installed_godot(tmp_path):
    assert fetch.godot_version("4.3.stable.official.77dcf97d8") == ("4.3.stable", "4.3-stable")
    assert fetch.godot_version("4.4.1.stable.mono.official.49a5bc7b6") == \
        ("4.4.1.stable.mono", "4.4.1-stable")
    url = ("https://github.com/godotengine/godot/releases/download/4.3-stable/"
           "Godot_v4.3-stable_export_templates.tpz")
    opener = opener_of({url: zip_bytes({"templates/linux_release.x86_64": "x",
                                        "templates/version.txt": "4.3.stable"})})
    target = fetch.godot_export_templates("4.3.stable.official.77dcf97d8", opener,
                                          tmp_path / "4.3.stable")
    assert (target / "version.txt").read_text() == "4.3.stable"
    with pytest.raises(ValueError):
        fetch.godot_version("not godot")


def test_unreal_plugin_is_enabled_in_the_descriptor(tmp_path):
    uproject = tmp_path / "LanternKeeper.uproject"
    uproject.write_text(json.dumps({"FileVersion": 3, "Plugins": [
        {"Name": "PythonScriptPlugin", "Enabled": False}]}), encoding="utf-8")
    fetch.unreal_plugin(tmp_path, "PythonScriptPlugin")
    fetch.unreal_plugin(tmp_path, "EditorScriptingUtilities")
    plugins = json.loads(uproject.read_text(encoding="utf-8"))["Plugins"]
    assert plugins == [{"Name": "PythonScriptPlugin", "Enabled": True},
                       {"Name": "EditorScriptingUtilities", "Enabled": True}]
    with pytest.raises(ValueError):
        fetch.unreal_plugin(tmp_path / "empty", "PythonScriptPlugin")
