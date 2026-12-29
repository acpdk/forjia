"""Is a real card drawing, or software? The browser and the drivers are replaced here, except in the
last test."""

import sys

import pytest

from forjia.envelope import EXIT_FAILED, EXIT_OK
from forjia.graphics import browser_test, card_test


def drawn(name, **more):
    return {"name": name, "right": True, "ms": 12.0, "max_texture": 8192, **more}


@pytest.fixture
def computer(monkeypatch):
    def make(system="linux", listed=(), web=None, cards=()):
        monkeypatch.setattr(card_test, "os_name", lambda: system)
        monkeypatch.setattr(card_test, "_native", lambda _: {"devices": list(listed),
                                                             "problem": "no driver"})
        monkeypatch.setattr(browser_test, "draw", lambda **_: web or {"problem": "no browser"})
        monkeypatch.setattr(card_test.gpu, "detect", lambda: list(cards))
    return make


def test_a_card_counts_only_when_it_is_real(forjia, computer):
    computer(listed=[{"name": "llvmpipe (LLVM 20)", "kind": "software"}],
             web={"webgpu": drawn("google swiftshader", fallback=True),
                  "webgl": drawn("ANGLE (Google, SwiftShader driver)")})
    code, envelope = forjia("graphics", "test")
    assert code == EXIT_FAILED and envelope["data"]["hardware"] is False
    assert {it["runs_on"] for it in envelope["data"]["apis"].values()} == {"software"}
    assert envelope["data"]["diagnosis"]


def test_a_card_that_drew_is_told_from_one_that_is_only_listed(forjia, computer):
    card = {"name": "a card", "kind": "discrete"}
    computer(listed=[card], web={"webgpu": drawn("a card"), "webgl": drawn("SwiftShader")})
    code, envelope = forjia("graphics", "test")
    data = envelope["data"]
    assert code == EXIT_OK and data["drawn_on_hardware"] == ["webgpu"]
    assert data["apis"]["vulkan"]["proof"] == "listed" and data["diagnosis"] == []
    assert any("webgl2 draws in software" in line for line in envelope["warnings"])
    code, envelope = forjia("graphics", "test", "--no-browser")
    assert code == EXIT_OK and envelope["data"]["drawn_on_hardware"] == []


def test_software_without_a_window_is_not_told_as_a_slow_game(forjia, computer):
    computer(listed=[{"name": "a card", "kind": "discrete"}],
             web={"webgpu": drawn("google swiftshader"), "webgl": drawn("a card")})
    assert "--window" in forjia("graphics", "test")[1]["warnings"][0]
    assert "is slow in this browser" in forjia("graphics", "test", "--window")[1]["warnings"][0]
    assert "--headless=new" in browser_test.command("chrome", "p", "a")
    assert "--headless=new" not in browser_test.command("chrome", "p", "a", window=True)


def test_a_wrong_picture_is_never_a_proof(forjia, computer):
    computer(web={"webgpu": {**drawn("a card"), "right": False}, "webgl": None})
    apis = forjia("graphics", "test")[1]["data"]["apis"]
    assert apis["webgpu"]["proof"] == "wrong" and "wrong" in apis["webgpu"]["problem"]


def test_a_card_without_a_driver_says_what_to_install(forjia, computer):
    computer(system="windows", cards=[{"name": "a card"}])
    envelope = forjia("graphics", "test")[1]
    assert "driver" in envelope["data"]["diagnosis"][0]["fix"]
    assert set(envelope["data"]["apis"]) == {"vulkan", "direct3d12", "webgpu", "webgl2"}


@pytest.mark.parametrize("module", ["vulkan", *(["direct3d"] if sys.platform == "win32" else [])])
def test_the_real_driver_of_this_computer_is_asked(module):
    said = card_test._native(module)
    assert said["devices"] or said["problem"]
    for device in said["devices"]:
        assert device["name"] and device["kind"]
