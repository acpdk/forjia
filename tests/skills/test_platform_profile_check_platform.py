"""Tests for skills/platform-profile/scripts/check_platform.py: each device gets its own design."""

import copy
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/platform-profile/scripts/check_platform.py"
EXAMPLE = ROOT / "tests/fixtures/design/platform.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, encoding="utf-8", timeout=60)
    return result.returncode, json.loads(result.stdout)


def write(path: Path, data) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def example() -> dict:
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def brief(profiles=None, targets=None) -> dict:
    plan = example()
    if profiles is None:
        profiles = [{k: p[k] for k in ("device", "orientation", "resolutions")}
                    for p in plan["profiles"]]
    return {"targets": targets or ["windows", "linux", "android", "ios"],
            "platform": {"profiles": profiles}}


def png(path: Path, width: int, height: int) -> None:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    raw = b"".join(b"\x00" + b"\x00" * width * 3 for _ in range(height))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"
                     + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def test_example_plan_passes_for_pc_and_mobile(tmp_path):
    code, out = run("plan", EXAMPLE, "--brief", write(tmp_path / "brief.json", brief()))
    assert code == 0, out
    alone = example()
    del alone["profiles"][1]
    pc_only = write(tmp_path / "pc-only.json", alone)
    pc = brief(profiles=[{"device": "pc", "orientation": "landscape",
                          "resolutions": ["1920x1080"]}], targets=["windows"])
    code, out = run("plan", pc_only, "--brief", write(tmp_path / "pc.json", pc))
    assert code == 0, out
    answers = {"game": {"targets": ["windows"], "platform": pc["platform"]}}
    code, out = run("plan", pc_only, "--brief", write(tmp_path / "answers.json", answers))
    assert code == 0, out  # guided games: the answers game.yaml was written from


def test_brief_needs_profiles_that_match_targets(tmp_path):
    code, out = run("brief", write(tmp_path / "none.json", {"targets": ["windows"]}))
    assert code == 1 and "1920x1080" in out["data"]["problems"][0]
    phone_target = brief(profiles=[{"device": "pc", "resolutions": ["1920x1080"]}],
                         targets=["windows", "android"])
    code, out = run("brief", write(tmp_path / "port.json", phone_target))
    assert code == 1 and any("not ported" in p for p in out["data"]["problems"])
    bad = brief(profiles=[{"device": "mobile", "resolutions": ["2400x1080"]},
                          {"device": "tv", "resolutions": ["big"]}], targets=["windows"])
    problems = run("brief", write(tmp_path / "bad.json", bad))[1]["data"]["problems"]
    text = " ".join(problems)
    for expected in ("landscape or portrait", "pc or mobile", "android, ios or web"):
        assert expected in text, problems
    rotated = brief(profiles=[{"device": "mobile", "orientation": "portrait",
                               "resolutions": ["2400x1080"]}], targets=["ios"])
    problems = run("brief", write(tmp_path / "rot.json", rotated))[1]["data"]["problems"]
    assert any("landscape in a portrait" in p for p in problems)


def test_game_yaml_platform_is_read_under_game(tmp_path):
    doc = {"game": {"targets": ["windows"], "platform": {"profiles": [
        {"device": "pc", "resolutions": ["1920x1080"]}]}}}
    assert run("brief", write(tmp_path / "game.json", doc))[0] == 0


def test_mobile_rules_refuse_a_pc_design(tmp_path):
    plan = example()
    mobile = plan["profiles"][1]
    mobile["input"]["actions"][2]["touches"] = 3
    mobile["input"]["actions"][3]["touch"] = "hover over the item"
    del mobile["input"]["actions"][4]["touch"]
    mobile["ui"].update(min_target_dp=30, min_text_px=20, hover=True)
    mobile["safe_area"] = False
    mobile["session"] = {"minutes": [20, 60], "interruptible": False}
    mobile["performance"] = {"fps": 45}
    mobile["levels"] = {"minutes": [5, 90]}
    mobile["mechanics"] = []
    mobile["resolutions"] = ["1080x2400"]
    code, out = run("plan", write(tmp_path / "plan.json", plan),
                    "--brief", write(tmp_path / "brief.json", brief()))
    text = " ".join(out["data"]["problems"])
    assert code == 1
    for expected in ("3 fingers", "uses hover", "no touch binding", "min_target_dp",
                     "min_text_px must be at least 86.4", "ui.hover", "safe_area",
                     "interruptible", "within 10 min", "30 or 60", "headroom_pct",
                     "soak_minutes", "memory_mb", "mechanics is empty", "15 % apart",
                     "brief resolutions not planned", "longer than"):
        assert expected in text, (expected, out["data"]["problems"])


def test_pc_rules_and_missing_axes(tmp_path):
    plan = {"profiles": [copy.deepcopy(example()["profiles"][0])]}
    pc = plan["profiles"][0]
    pc["input"] = {"schemes": ["touch"], "actions": [{"action": "jump", "touch": "tap"}]}
    pc["ui"]["min_text_px"] = 12
    pc["performance"]["fps"] = 30
    del pc["levels"]
    pc_brief = brief(profiles=[{"device": "pc", "resolutions": ["1920x1080"]}],
                     targets=["windows"])
    code, out = run("plan", write(tmp_path / "plan.json", plan),
                    "--brief", write(tmp_path / "brief.json", pc_brief))
    text = " ".join(out["data"]["problems"])
    assert code == 1
    for expected in ("must include keyboard_mouse", "at least 18", "no 'levels' section"):
        assert expected in text, out["data"]["problems"]
    warnings = " ".join(out["warnings"])
    assert "gamepad" in warnings and "expect 60" in warnings


def test_mobile_copy_of_pc_is_refused(tmp_path):
    plan = example()
    pc, mobile = plan["profiles"]
    for axis in ("session", "levels", "ui", "performance"):
        mobile[axis] = copy.deepcopy(pc[axis])
    code, out = run("plan", write(tmp_path / "plan.json", plan),
                    "--brief", write(tmp_path / "brief.json", brief()))
    same = [p for p in out["data"]["problems"] if "not the PC game" in p]
    assert code == 1 and len(same) == 4, out["data"]["problems"]


def test_plan_and_brief_must_name_the_same_devices(tmp_path):
    pc_brief = brief(profiles=[{"device": "pc", "resolutions": ["1920x1080"]}],
                     targets=["windows"])
    code, out = run("plan", EXAMPLE, "--brief", write(tmp_path / "brief.json", pc_brief))
    assert code == 1 and any("planned but not in the brief" in p for p in out["data"]["problems"])


def dump(device="mobile", resolution="1080x2400", screen="hud", **changes) -> dict:
    data = {"screen": screen, "device": device, "resolution": resolution, "dpi": 480,
            "safe_area": [0, 132, 0, 102],
            "elements": [
                {"id": "first", "kind": "button", "rect": [820, 2050, 180, 180]},
                {"id": "second", "kind": "button", "rect": [600, 2050, 180, 180]},
                {"id": "label", "kind": "text", "rect": [60, 160, 400, 90], "text_px": 88}]}
    if device == "pc":
        data = {"screen": screen, "device": "pc", "resolution": resolution,
                "elements": [{"id": "label", "kind": "text", "rect": [40, 40, 300, 40],
                              "text_px": 20}]}
    data.update(changes)
    return data


def all_dumps(folder: Path, screens=("hud",)) -> None:
    for prof in example()["profiles"]:
        for res in prof["resolutions"]:
            for screen in screens:
                width, height = map(int, res.split("x"))
                data = dump(prof["device"], res, screen)
                if prof["device"] == "mobile":  # keep the controls on the screen
                    data["elements"][0]["rect"] = [width - 260, height - 400, 180, 180]
                    data["elements"][1]["rect"] = [width - 480, height - 400, 180, 180]
                elif height > 1080:
                    data["elements"][0]["text_px"] = 20 * height / 1080
                write(folder / f"{prof['device']}-{res}-{screen}.json", data)


def plan_with_screens(tmp_path, screens) -> Path:
    plan = example()
    plan["screens"] = list(screens)
    return write(tmp_path / "plan-screens.json", plan)


def test_ui_dumps_pass_and_cover_every_planned_screen_and_resolution(tmp_path):
    folder = tmp_path / "ui"
    all_dumps(folder)
    plan = plan_with_screens(tmp_path, ["hud"])
    code, out = run("ui", folder, "--plan", plan)
    assert code == 0, out
    (folder / "mobile-1536x2048-hud.json").unlink()
    code, out = run("ui", folder, "--plan", plan)
    assert code == 1 and any("mobile 1536x2048: no UI dump of hud" in p
                             for p in out["data"]["problems"])
    code, out = run("ui", folder, "--plan", EXAMPLE)  # title, pause... never dumped
    assert code == 1 and any("pc 1920x1080: no UI dump of ending, pause, settings, title"
                             in p for p in out["data"]["problems"]), out


def test_ui_dump_finds_small_close_unsafe_and_unreadable(tmp_path):
    bad = dump(elements=[
        {"id": "tiny", "kind": "button", "rect": [100, 1000, 60, 60]},
        {"id": "a", "kind": "button", "rect": [400, 1000, 150, 150]},
        {"id": "b", "kind": "button", "rect": [560, 1000, 150, 150]},
        {"id": "notch", "kind": "button", "rect": [400, 40, 150, 150]},
        {"id": "small-text", "kind": "text", "rect": [100, 600, 300, 40], "text_px": 30}])
    code, out = run("ui", write(tmp_path / "bad.json", bad), "--plan", EXAMPLE)
    text = " ".join(out["data"]["problems"])
    assert code == 1
    for expected in ("tiny is 60 px", "a and b are closer", "notch lies outside the safe area",
                     "small-text text is 30 px", "pc 1920x1080: no UI dump"):
        assert expected in text, out["data"]["problems"]
    lying = dump(dpi=120)
    code, out = run("ui", write(tmp_path / "lie.json", lying), "--plan", EXAMPLE)
    assert any("reference phone" in p for p in out["data"]["problems"])
    tablet = dump(resolution="1536x2048", dpi=100)
    code, out = run("ui", write(tmp_path / "tab.json", tablet), "--plan", EXAMPLE)
    assert any("below 160" in p for p in out["data"]["problems"])
    wrong = dump(resolution="720x1280")
    code, out = run("ui", write(tmp_path / "wrong.json", wrong), "--plan", EXAMPLE)
    assert any("planned resolutions" in p for p in out["data"]["problems"])


def test_captures_need_every_screen_at_every_resolution_and_true_size(tmp_path):
    folder = tmp_path / "captures"
    for prof in example()["profiles"]:
        for res in prof["resolutions"]:
            width, height = map(int, res.split("x"))
            for screen in ("title", "hud"):
                png(folder / f"{prof['device']}-{res}-{screen}.png", width // 8, height // 8)
    plan = plan_with_screens(tmp_path, ["title", "hud"])
    code, out = run("captures", folder, "--plan", plan)
    assert code == 1 and all("image is" in p for p in out["data"]["problems"])
    for file in folder.glob("*.png"):
        width, height = map(int, file.name.split("-")[1].split("x"))
        png(file, width, height)
    code, out = run("captures", folder, "--plan", plan)
    assert code == 0, out
    (folder / "pc-3840x2160-title.png").unlink()
    (folder / "shot.png").write_bytes(b"")
    (folder / "folder.png").mkdir()
    code, out = run("captures", folder, "--plan", plan)
    text = " ".join(out["data"]["problems"])
    assert "pc 3840x2160: no capture of title" in text and "shot.png: name it" in text


def test_bad_input_exits_2_or_reports_never_crashes(tmp_path):
    good = write(tmp_path / "brief.json", brief())
    assert run("plan", tmp_path / "missing.json", "--brief", good)[0] == 2
    (tmp_path / "empty").mkdir()
    assert run("ui", tmp_path / "empty", "--plan", EXAMPLE)[0] == 2
    assert run("plan", write(tmp_path / "list.json", [1]), "--brief", good)[0] == 2
    no_screens = example()
    del no_screens["screens"]
    assert run("ui", good, "--plan", write(tmp_path / "ns.json", no_screens))[0] == 2
    odd_briefs = [{"platform": "pc"}, {"platform": {"profiles": "pc"}},
                  {"platform": {"profiles": [{"device": [], "resolutions": None}]}},
                  {"platform": {"profiles": [{"device": "pc", "resolutions": [1920]}]}}]
    for index, odd in enumerate(odd_briefs):
        code, out = run("plan", EXAMPLE, "--brief", write(tmp_path / f"o{index}.json", odd))
        assert code == 1 and out["data"]["problems"], odd
    odd_plan = example()
    odd_plan["profiles"][0]["device"] = []
    odd_plan["profiles"][1]["resolutions"] = None
    odd_plan["profiles"][1]["performance"] = {"fps": float("nan")}
    code, out = run("plan", write(tmp_path / "odd.json", odd_plan), "--brief", good)
    assert code == 1 and out["data"]["problems"]
    odd_dump = {"device": ["mobile"], "resolution": ["x"], "screen": "hud", "elements": []}
    code, out = run("ui", write(tmp_path / "d.json", odd_dump), "--plan", EXAMPLE)
    assert code == 1 and out["data"]["problems"]


def test_touch_bindings_and_mechanics_must_be_designed_for_touch(tmp_path):
    plan = example()
    mobile = plan["profiles"][1]
    mobile["input"]["actions"][2]["touch"] = "click the item"
    mobile["mechanics"] = ["x"]
    mobile["resolutions"] = ["1080x2400", "1080x2340", "1170x2532"]
    small = brief(profiles=[{"device": "mobile", "orientation": "portrait",
                             "resolutions": ["1080x2400"]}], targets=["web"])
    code, out = run("plan", write(tmp_path / "plan.json", {"screens": ["hud"],
                                                           "profiles": [mobile]}),
                    "--brief", write(tmp_path / "brief.json", small))
    text = " ".join(out["data"]["problems"])
    assert code == 1
    for expected in ("names click", "names no action and no rule", "15 % apart"):
        assert expected in text, out["data"]["problems"]
    assert "android, ios or web" not in text  # a phone browser game is a mobile profile


def phone_plan(**changes) -> dict:
    mobile = {**example()["profiles"][1], **changes}
    return {"screens": ["hud"], "profiles": [mobile]}


def check_phone(tmp_path, plan, targets):
    asked = brief(profiles=[{"device": "mobile", "orientation": "portrait",
                             "resolutions": ["1080x2400"]}], targets=targets)
    code, out = run("plan", write(tmp_path / "plan.json", plan),
                    "--brief", write(tmp_path / "brief.json", asked))
    return code, " ".join(out["data"]["problems"]), " ".join(out["warnings"])


def test_a_phone_browser_game_plans_the_page_between_the_bars(tmp_path):
    assert check_phone(tmp_path, phone_plan(), ["web"])[0] == 0
    full = phone_plan(resolutions=["1080x2400", "1536x2048"], browser_page=None)
    code, problems, _ = check_phone(tmp_path, full, ["web"])
    assert code == 1 and "browser_page must name" in problems
    assert check_phone(tmp_path, full, ["android"])[0] == 0
    code, _, warnings = check_phone(tmp_path, full, ["android", "web"])
    assert code == 0 and "browser_page" in warnings
    # The page of the squarest phone, and never a second screen shape by itself.
    short = ["1080x2400", "1080x1920", "1080x1880"]
    assert check_phone(tmp_path, phone_plan(resolutions=short), ["web"])[0] == 1
    fits = phone_plan(resolutions=[*short[:2], "1080x1580"], browser_page="1080x1580")
    assert check_phone(tmp_path, fits, ["web"])[0] == 0
    alone = phone_plan(resolutions=["1080x2400", "1080x1880"])
    assert "15 % apart" in check_phone(tmp_path, alone, ["web"])[1]


def test_the_blank_plan_never_passes(tmp_path):
    blank = ROOT / "skills/platform-profile/assets/platform.json"
    code, out = run("plan", blank, "--brief", write(tmp_path / "brief.json", brief()))
    assert code == 1 and any("placeholder left" in p for p in out["data"]["problems"])


def test_sizes_are_judged_on_a_narrow_phone(tmp_path):
    wide = phone_plan(reference_screen={"resolution": "1080x2400", "dpi": 400})
    code, problems, _ = check_phone(tmp_path, wide, ["web"])
    assert code == 1 and "432 dp wide" in problems and "at least 480 dpi" in problems
    page = dump(resolution="1080x1880", dpi=400)
    out = run("ui", write(tmp_path / "page.json", page), "--plan", EXAMPLE)[1]
    assert any("dpi 400 differs" in p for p in out["data"]["problems"])


def test_text_is_judged_on_the_real_pixels_per_inch(tmp_path):
    def plan(**screen):
        found = phone_plan(reference_screen={"resolution": "1080x2400", "dpi": 480, **screen})
        found["profiles"][0]["ui"]["min_text_px"] = 72
        return check_phone(tmp_path, found, ["web", "android"])

    code, problems, _ = plan(ppi=400)
    assert "min_text_px" not in problems
    code, problems, _ = plan()
    assert code == 1 and "at least 86.4" in problems
    code, problems, _ = plan(ppi=160)
    assert code == 1 and "real pixels per inch" in problems


def test_a_grid_of_adjacent_cells_is_one_control(tmp_path):
    grid = {"id": "cells", "kind": "grid", "rect": [0, 600, 1080, 1080], "columns": 8, "rows": 8}
    below = {"id": "below", "kind": "button", "rect": [400, 1700, 180, 180]}
    plan = plan_with_screens(tmp_path, ["hud"])

    def said(*elements):
        out = run("ui", write(tmp_path / "grid.json", dump(elements=list(elements))),
                  "--plan", plan)[1]
        return " ".join(p for p in out["data"]["problems"] if "no UI dump" not in p)
    assert said(grid) == ""
    assert "cells and below are closer" in said(grid, below)
    assert "has cells of 54 px; a cell needs 84 px" in said({**grid, "columns": 20})
    assert "needs 'columns' and 'rows'" in said({**grid, "columns": None})


def test_a_task_proves_the_screens_it_owns_while_others_are_not_built(tmp_path):
    folder, shots = tmp_path / "ui", tmp_path / "captures"
    all_dumps(folder)
    write(folder / "pc-1920x1080-title.json", dump("pc", "1920x1080", "title", elements=[
        {"id": "another task's", "kind": "text", "rect": [40, 40, 300, 40], "text_px": 5}]))
    for prof in example()["profiles"]:
        for res in prof["resolutions"]:
            png(shots / f"{prof['device']}-{res}-hud.png", *map(int, res.split("x")))
    for mode, given in (("ui", folder), ("captures", shots)):
        assert run(mode, given, "--plan", EXAMPLE)[0] == 1
        code, out = run(mode, given, "--plan", EXAMPLE, "--screens", "hud")
        assert code == 0, out
        assert "1 of 5 screens" in out["summary"]
        code, out = run(mode, given, "--plan", EXAMPLE, "--screens", "hud,title")
        assert code == 1 and any("title" in p for p in out["data"]["problems"])
        code, out = run(mode, given, "--plan", EXAMPLE, "--screens", "hudd")
        assert code == 2 and "must name screens of the plan" in json.dumps(out)
