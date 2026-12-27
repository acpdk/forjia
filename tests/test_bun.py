"""Finding Bun: on PATH or unpacked by `forjia setup apply`, new enough, for this processor."""

import os
import sys

import pytest

from forjia.blender.export import gltf_transform
from forjia.env.tools import locate, require_bun
from forjia.envelope import ToolMissing
from forjia.setup import apply as apply_module
from forjia.setup import plan as plan_module

posix_only = pytest.mark.skipif(os.name == "nt", reason="the stand-in has a shebang line")


def fake_bun(path, version="1.5.0"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\nprint({version!r})\n", encoding="utf-8")
    path.chmod(0o755)
    locate.cache_clear()
    return path


@pytest.fixture
def no_bun_on_path(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    monkeypatch.delenv("FORJIA_BUN", raising=False)
    locate.cache_clear()


@posix_only
def test_a_bun_that_setup_unpacked_is_found(no_bun_on_path, isolated_home):
    with pytest.raises(ToolMissing):
        require_bun("play")
    bun = fake_bun(isolated_home / ".forjia" / "tools" / "bun" / "bun-linux-x64" / "bun")
    assert require_bun("play") == str(bun)


@posix_only
def test_an_old_bun_is_refused_with_its_version(tmp_path, monkeypatch):
    monkeypatch.setenv("FORJIA_BUN", str(fake_bun(tmp_path / "bun", "1.3.14")))
    with pytest.raises(ToolMissing, match=r"1\.4 or newer.*1\.3\.14"):
        require_bun("play")
    monkeypatch.setenv("FORJIA_BUN", str(fake_bun(tmp_path / "new" / "bun", "1.10.0")))
    assert require_bun("play")


@pytest.mark.parametrize("processor, wanted", [("x64", "x64"), ("arm64", "aarch64")])
def test_linux_gets_the_archive_of_its_processor(monkeypatch, processor, wanted):
    monkeypatch.setattr(plan_module, "os_name", lambda: "linux")
    monkeypatch.setattr(plan_module, "arch", lambda: processor)
    entry = plan_module.tools_data()["tools"]["bun"]
    action = plan_module._install_action("bun", entry, [], set())
    assert wanted in action["source"]["asset"] and action["safe"]


def test_a_processor_without_an_archive_installs_by_hand(monkeypatch):
    monkeypatch.setattr(plan_module, "os_name", lambda: "linux")
    monkeypatch.setattr(plan_module, "arch", lambda: "riscv64")
    entry = plan_module.tools_data()["tools"]["bun"]
    assert not plan_module._install_action("bun", entry, [], set())["safe"]


@posix_only
def test_setup_runs_bun_commands_with_the_bun_it_unpacked(no_bun_on_path, isolated_home,
                                                          monkeypatch):
    bun = fake_bun(isolated_home / ".forjia" / "tools" / "bun" / "bun")
    called = []

    class Done:
        ok = True

    monkeypatch.setattr(apply_module, "run", lambda argv, **_: called.append(argv) or Done())
    action = {"kind": "plugin", "tool": "bun", "commands": ["bun x playwright install chromium"]}
    assert apply_module._perform(action) is None
    assert called == [[str(bun), "x", "playwright", "install", "chromium"]]


@posix_only
def test_gltf_transform_runs_on_node_where_there_is_no_bun(no_bun_on_path, tmp_path, monkeypatch):
    cli = tmp_path / "node_modules" / "@gltf-transform" / "cli" / "bin" / "cli.js"
    cli.parent.mkdir(parents=True)
    cli.write_text("", encoding="utf-8")
    assert gltf_transform(tmp_path) is None
    node = fake_bun(tmp_path / "nodebin" / "node")
    monkeypatch.setenv("PATH", str(node.parent))
    assert gltf_transform(tmp_path) == [str(node), str(cli)]
    monkeypatch.setenv("FORJIA_BUN", str(fake_bun(tmp_path / "bun")))
    assert gltf_transform(tmp_path) == [str(tmp_path / "bun"), str(cli)]
