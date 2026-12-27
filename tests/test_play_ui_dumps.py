"""The UI dumps of forjia play screens: only what the player sees and can press, in the pixels of
the capture, so check_platform.py ui judges the real screen."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

import test_play_menus as menus_test
from forjia.engines.godot.runtime import GD_DIR
from forjia.env.tools import locate
from forjia.play import ui_dumps
from test_play import _global_playwright

BRIDGES = Path(ui_dumps.__file__).parent / "bridges"
web = menus_test.web
needs_browser, needs_godot = menus_test.needs_browser, menus_test.needs_godot

PAGE = """<!doctype html><meta name="viewport" content="width=device-width">
<style>body{margin:0}body>*{position:absolute}button{padding:0;border:0}</style>
<canvas style="inset:0" width="360" height="800"></canvas>
<button id="hud" style="left:10px;top:10px;width:50px;height:50px">x</button>
<div id="score" style="left:200px;top:10px;pointer-events:none;font-size:20px">1200</div>
<div style="left:0;top:400px;transform:scale(2);transform-origin:0 0">
  <button id="grown" style="width:40px;height:20px;font-size:10px">big</button></div>
<div style="left:0;top:500px;width:200px;height:100px;overflow-y:auto">
  <button id="row" style="display:block;width:100px;height:60px">1</button>
  <button id="below" style="display:block;width:100px;height:60px">2</button></div>
<div id="board" role="grid" style="left:0;top:650px;display:grid;
  grid-template-columns:repeat(3,30px);grid-template-rows:30px 30px">
  <button>a</button><button>b</button><button>c</button><button>d</button></div>
<button style="left:0;top:750px;width:50px;height:40px;visibility:hidden" id="hidden">no</button>
<div style="left:0;top:0;width:100px;height:100px;background:LAYER" id="over"></div>
<dialog id="ask"><button id="yes">yes</button></dialog>
<script>if (MODAL) document.getElementById('ask').showModal();</script>"""
MEASURE = """import { createRequire } from 'node:module';
import { measureUi } from 'BRIDGE';
const { chromium } = createRequire('ROOT/')('playwright');
const browser = await chromium.launch(process.env.FORJIA_CHROMIUM
  ? { executablePath: process.env.FORJIA_CHROMIUM } : {});
const page = await browser.newPage({ viewport: { width: 360, height: 800 }, deviceScaleFactor: 3 });
const all = [];
for (const html of PAGES) { await page.setContent(html); all.push(await measureUi(page)); }
console.log(JSON.stringify(all));
await browser.close();"""


@pytest.fixture(scope="module")
def measured(tmp_path_factory) -> list[dict]:
    pages = [PAGE.replace("LAYER", layer).replace("MODAL", modal) for layer, modal in
             (("transparent", "false"), ("#000", "false"), ("transparent", "true"))]
    script = tmp_path_factory.mktemp("ui") / "measure.mjs"
    script.write_text(MEASURE.replace("BRIDGE", (BRIDGES / "web_ui.mjs").as_uri())
                      .replace("ROOT", _global_playwright().as_posix())
                      .replace("PAGES", json.dumps(pages).replace("</", "<\\/")),
                      encoding="utf-8")
    done = subprocess.run(["node", str(script)], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    return [{row["id"]: row for row in rows} for rows in json.loads(done.stdout)]


@needs_browser
def test_a_page_is_measured_in_the_pixels_of_the_capture(measured):
    seen = measured[0]
    assert seen["hud"]["rect"] == [30, 30, 150, 150] and seen["hud"]["kind"] == "button"
    assert seen["score"]["kind"] == "text" and seen["score"]["text_px"] == 60
    assert seen["grown"]["rect"][2:] == [240, 120] and seen["grown"]["text_px"] == 60


@needs_browser
def test_cells_that_touch_are_one_control(measured):
    board = measured[0]["board"]
    assert (board["kind"], board["columns"], board["rows"]) == ("grid", 3, 2)
    assert "a" not in measured[0]


@needs_browser
def test_what_the_player_cannot_see_or_press_is_left_out(measured):
    plain, covered, modal = measured
    assert "row" in plain and "below" not in plain and "hidden" not in plain
    assert "hud" in plain and "hud" not in covered and "score" in covered
    assert set(modal) == {"yes"}


SCENE = """extends SceneTree
func box(kind, id, at, size, parent = null):
	var node = kind.new()
	node.name = id
	(parent if parent else root).add_child(node)
	node.position = at
	node.size = size
	return node
func _initialize():
	root.size = Vector2i(400, 400)
	box(Button, "hud", Vector2(10, 10), Vector2(50, 50))
	box(Label, "score", Vector2(200, 10), Vector2(80, 30)).text = "1200"
	box(Label, "empty", Vector2(300, 10), Vector2(80, 30))
	box(Button, "gone", Vector2(0, 200), Vector2(50, 50)).visible = false
	var grown = box(Control, "grown", Vector2(0, 100), Vector2(10, 10))
	grown.scale = Vector2(2, 2)
	box(Button, "big", Vector2.ZERO, Vector2(40, 20), grown).text = "big"
	var grid = box(GridContainer, "board", Vector2(0, 300), Vector2(90, 60))
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 0)
	grid.add_theme_constant_override("v_separation", 0)
	for i in 4:
		grid.add_child(Button.new())
	var top = CanvasLayer.new()
	top.layer = -1 if OS.get_cmdline_user_args()[1] == "under" else 5
	root.add_child(top)
	box(ColorRect, "over", Vector2.ZERO, Vector2(100, 100), top)
	await process_frame
	print("UI " + JSON.stringify(load(OS.get_cmdline_user_args()[0]).measure(root)))
	quit()
"""


@needs_godot
def test_a_godot_screen_is_measured_the_same_way(tmp_path):
    (tmp_path / "project.godot").write_text("config_version=5\n", encoding="utf-8")
    (tmp_path / "scene.gd").write_text(SCENE, encoding="utf-8")

    def seen(layer: str) -> dict:
        done = subprocess.run([locate("godot"), "--headless", "--path", str(tmp_path), "-s",
                               str(tmp_path / "scene.gd"), "--", str(GD_DIR / "ui_dump.gd"), layer],
                              capture_output=True, text=True, check=False, timeout=60)
        line = next((x for x in done.stdout.splitlines() if x.startswith("UI ")), None)
        assert line, done.stdout + done.stderr
        return {row["id"]: row for row in json.loads(line[3:])}

    rows = seen("under")
    assert set(rows) == {"hud", "score", "big", "board"}
    assert rows["hud"]["rect"] == [10, 10, 50, 50] and "text_px" not in rows["hud"]
    assert rows["score"]["kind"] == "text" and rows["score"]["text_px"] == 16
    assert rows["big"]["rect"][2] >= 80 and rows["big"]["text_px"] == 32
    assert (rows["board"]["columns"], rows["board"]["rows"]) == (3, 2)
    assert set(seen("over")) == {"score", "big", "board"}


@needs_browser
def test_the_captures_bring_the_dumps_the_platform_check_reads(web, forjia):
    ask = ("play", "screens", "--engine", "web", "--project", web, "--profile", "mobile")
    menus_test._edit("docs/platform.json", lambda p: p.update(profiles=[p["profiles"][1]]))
    code, envelope = forjia(*ask, "--screens", "title,settings,hud")
    assert code == 0, envelope
    folder = Path(".forjia/platform/ui")
    title = json.loads((folder / "mobile-1080x2400-title.json").read_text(encoding="utf-8"))
    assert title["dpi"] == 480 and [e["kind"] for e in title["elements"]].count("button") == 3
    out = menus_test._script(menus_test.PLATFORM_CHECK, "ui", folder, "--plan",
                             "docs/platform.json", "--screens", "title,settings").stdout
    assert "play is 129 px; touch targets need 144 px" in out and "no UI dump" not in out


def _measure(tmp_path: Path, rows: list | None) -> Path:
    path = tmp_path / "title.ui.json"
    if rows is not None:
        path.write_text(json.dumps(rows), encoding="utf-8")
    return path


PHONE = {"device": "mobile", "resolutions": ["1080x2400", "1536x2048"],
         "reference_screen": {"resolution": "1080x2400", "dpi": 420}}


@pytest.mark.parametrize(("size", "dpi"), [("1080x2400", 420), ("1536x2048", 320)])
def test_the_density_is_the_plans_phone_or_the_one_a_browser_gives(tmp_path, size, dpi):
    target = tmp_path / "ui" / "x.json"
    assert ui_dumps.save(_measure(tmp_path, [{"id": "a"}]), target, "title", PHONE, size)
    assert json.loads(target.read_text(encoding="utf-8"))["dpi"] == dpi


def test_a_screen_painted_by_the_game_keeps_the_dump_the_game_wrote(tmp_path):
    target = tmp_path / "x.json"
    save = (target, "title", PHONE, "1080x2400")
    assert not ui_dumps.save(_measure(tmp_path, None), *save) and not target.exists()
    target.write_text('{"screen": "title"}', encoding="utf-8")
    assert ui_dumps.save(_measure(tmp_path, [{"id": "a"}]), *save)
    assert json.loads(target.read_text(encoding="utf-8")) == {"screen": "title"}
