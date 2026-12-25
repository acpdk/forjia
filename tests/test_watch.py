"""`forjia watch`: what the page is told, and what the server refuses."""

from __future__ import annotations

import http.client
import json
import os
import threading
from pathlib import Path

import pytest

from forjia.watch import server as watch_server
from forjia.watch.state import COVERAGE, MAX_PICTURES, Watcher


def write(root: Path, relative: str, content, at: float | None = None) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    text = content if isinstance(content, str) else json.dumps(content)
    path.write_text(text, encoding="utf-8")
    if at is not None:
        os.utime(path, (at, at))
    return path


def link(path: Path, target: Path) -> None:
    try:
        path.symlink_to(target, target_is_directory=target.is_dir())
    except OSError:
        pytest.skip("this system does not allow links")


def task(tid: str, phase: str, status: str, **extra) -> dict:
    return {"id": tid, "title": f"Title of {tid}", "phase": phase, "role": "programmer",
            "status": status, "attempts": 0, "notes": [], **extra}


def read(root: Path) -> dict:
    return Watcher(root).state()


@pytest.fixture
def game(tmp_path: Path) -> Path:
    root = tmp_path / "game"
    write(root, "game.yaml", "game:\n  name: <game name>\n  pitch: A pitch.\n"
                             "engine:\n  name: godot\n")
    return root


@pytest.fixture
def serve():
    running = []

    def start(root: Path) -> watch_server.WatchServer:
        server = watch_server.open_server(root, 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        running.append(server)
        return server

    yield start
    for server in running:
        server.shutdown()
        server.server_close()


def get(server, path: str, host: str | None = None, method: str = "GET"):
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
    connection.request(method, path, headers={"Host": host} if host else {})
    answer = connection.getresponse()
    body = answer.read()
    connection.close()
    return answer, body


def files_of(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): (p.stat().st_mtime_ns, p.stat().st_size)
            for p in root.rglob("*")}


# ------------------------------------------------------------------ state


def test_the_state_follows_the_plan(game):
    write(game, ".forjia/plan.json", {
        "phases": ["setup", "design", "release"],
        "tasks": [task("a", "setup", "done"), task("b", "design", "doing")],
        "log": [{"at": "2026-01-01T00:00:00Z", "task": "b", "from": "todo", "to": "doing"}]})
    state = read(game)
    assert state["game"] == {"name": "<game name>", "pitch": "A pitch.", "engine": "godot"}
    assert state["phases"] == ["setup", "design"]
    assert [(t["id"], t["status"], t["since"]) for t in state["tasks"]] == [
        ("a", "done", None), ("b", "doing", 1767225600.0)]
    assert state["steps"] == [{"at": 1767225600.0, "task": "b", "to": "doing"}]


def test_a_half_written_plan_keeps_the_last_good_one(game):
    watcher = Watcher(game)
    plan = write(game, ".forjia/plan.json", {"tasks": [task("a", "setup", "doing")]})
    assert len(watcher._read()["tasks"]) == 1
    plan.write_text('{"tasks": [{"id"', encoding="utf-8")
    assert len(watcher._read()["tasks"]) == 1
    plan.unlink()
    assert watcher._read()["tasks"] == []


@pytest.mark.parametrize("content", ["", "[]", '{"tasks": 3, "log": "x", "phases": {}}',
                                     '{"tasks": [1, {"id": null}, {"id": "a"}], "log": [null]}'])
def test_a_plan_of_another_shape_never_breaks_the_page(game, content):
    write(game, ".forjia/plan.json", content)
    write(game, "game.yaml", "game: [")
    assert read(game)["game"]["name"] == "game"


def test_captures_and_art_come_newest_first_without_packages(game):
    for number in range(MAX_PICTURES + 3):
        write(game, f".forjia/shots/{number}.png", "x", at=1000 + number)
    write(game, "art-source/new.png", "x", at=3000)
    write(game, "art-source/old.png", "x", at=2000)
    write(game, "node_modules/pkg/logo.png", "x", at=9000)
    write(game, ".forjia/cache/seen.png", "x", at=9000)
    state = read(game)
    assert len(state["captures"]) == MAX_PICTURES
    assert state["captures"][0]["path"] == f".forjia/shots/{MAX_PICTURES + 2}.png"
    assert [p["path"] for p in state["art"]] == ["art-source/new.png", "art-source/old.png"]


def test_failures_name_tasks_qa_cases_and_the_newest_bot_run(game):
    write(game, ".forjia/plan.json", {"tasks": [
        task("a", "setup", "failed", notes=["old", "The reason."]),
        task("b", "setup", "todo", attempts=1, notes=["Sent back."]),
        task("c", "setup", "done", attempts=1, notes=["Fixed."])]})
    runs = ".forjia/bot-runs"
    lost = {"policy": "scripted", "passed": False, "reason": "stuck"}
    write(game, f"{runs}/1/result.json", {**lost, "level": "fixed"}, at=1000)
    write(game, f"{runs}/2/result.json", {**lost, "level": "fixed", "passed": True}, at=2000)
    write(game, f"{runs}/3/result.json", {**lost, "level": "open"}, at=1000)
    write(game, f"{runs}/4/result.json", {**lost, "level": "luck", "policy": "random"}, at=1000)
    write(game, f"{runs}/5/result.json", {"level": "crash", "passed": False,
                                          "outcome": "error", "reason": "no start"}, at=1000)
    write(game, f"{runs}/6/result.json", {**lost, "level": "qa.menu"}, at=1000)
    write(game, COVERAGE,
          "| Case | Kind | Status | What it proves | Run or reason |\n|---|---|---|---|---|\n"
          "| menu | item | fail | It opens. | never run |\n"
          "| jump | mech | pass | It jumps. | r |\n")
    found = {(f["kind"], f["what"], f["why"]) for f in read(game)["failures"]}
    assert found == {("failed", "Title of a", "The reason."),
                     ("returned", "Title of b", "Sent back."),
                     ("qa", "It opens.", "menu: never run"),
                     ("bot", "open", "stuck"), ("bot", "crash", "no start")}


def test_a_game_can_be_played_from_its_newest_browser_build(game):
    assert read(game)["play"]["web"] is False
    write(game, ".forjia/preview/index.html", "preview", at=1000)
    assert Watcher(game).web_build() == game.resolve() / ".forjia" / "preview"
    write(game, "dist/index.html", "dist", at=2000)
    assert Watcher(game).web_build() == game.resolve() / "dist"


def test_a_godot_game_gives_its_command_once_the_prototype_is_accepted(game):
    write(game, "project.godot", "")
    write(game, ".forjia/env.json", {"data": {"tools": [{"name": "godot", "path": "/x/godot"}]}})
    write(game, ".forjia/plan.json", {"tasks": [task("core", "prototype", "review")]})
    assert read(game)["play"]["command"] == ""
    write(game, ".forjia/plan.json", {"tasks": [task("core", "prototype", "done")]})
    command = read(game)["play"]["command"]
    assert '"/x/godot" --path' in command and str(game.resolve()) in command


# ------------------------------------------------------------------ server


def test_the_server_answers_the_page_the_state_and_the_game(game, serve):
    write(game, "dist/index.html", "the game")
    write(game, "dist/assets/a b.js", "code")
    write(game, ".forjia/shots/a b.png", "picture")
    server = serve(game)
    assert server.server_address[0] == "127.0.0.1"
    page, body = get(server, "/")
    assert page.status == 200 and b"/state" in body
    assert "default-src 'none'" in page.headers["Content-Security-Policy"]
    assert json.loads(get(server, "/state")[1])["play"]["web"] is True
    assert get(server, "/play/")[1] == b"the game"
    script, _ = get(server, "/play/assets/a%20b.js")
    assert script.headers["Content-Type"].startswith("text/javascript")
    assert get(server, "/picture/.forjia/shots/a%20b.png")[1] == b"picture"
    head, body = get(server, "/", method="HEAD")
    assert head.status == 200 and body == b""


@pytest.mark.parametrize("path", [
    "/picture/../secret.png", "/picture/%2e%2e/secret.png", "/picture/..%5csecret.png",
    "/picture//etc/hostname.png", "/picture/game.yaml", "/picture/.forjia/plan.json",
    "/picture/%00.png", "/play/../game.yaml", "/play/%2e%2e/game.yaml",
    "/play/../../secret.png", "/game.yaml", "/other"])
def test_nothing_outside_the_pictures_and_the_build_is_served(game, serve, path):
    write(game.parent, "secret.png", "hidden words")
    write(game, "dist/index.html", "the game")
    write(game, ".forjia/plan.json", {})
    answer, body = get(serve(game), path)
    assert answer.status == 404 and b"hidden words" not in body


def test_a_link_to_a_file_outside_the_game_is_not_served(game, serve):
    link(game / "link.png", write(game.parent, "secret.png", "hidden words"))
    assert get(serve(game), "/picture/link.png")[0].status == 404


def test_a_build_folder_that_links_outside_is_not_a_game(game):
    link(game / "dist", write(game.parent, "elsewhere/index.html", "other").parent)
    assert Watcher(game).web_build() is None


def test_another_name_for_this_computer_is_refused(game, serve):
    server = serve(game)
    assert get(server, "/state", host="attacker.test")[0].status == 403
    assert get(server, "/state", host=f"localhost:{server.server_port}")[0].status == 200


def test_the_server_takes_no_other_method(game, serve):
    server = serve(game)
    assert {get(server, "/state", method=m)[0].status for m in ("POST", "PUT", "DELETE")} == {501}


def test_watching_writes_nothing(game, serve):
    write(game, ".forjia/plan.json", {"tasks": [task("a", "setup", "doing")]})
    write(game, "dist/index.html", "the game")
    before = files_of(game)
    server = serve(game)
    for path in ("/", "/state", "/play/", "/picture/none.png"):
        get(server, path)
    assert files_of(game) == before


def test_two_games_can_be_watched_at_once(game):
    with watch_server.open_server(game) as first, watch_server.open_server(game) as second:
        assert first.server_port != second.server_port


def test_the_page_asks_for_nothing_from_outside():
    page = watch_server.PAGE.read_text(encoding="utf-8")
    assert "http://" not in page and "https://" not in page
    assert "innerHTML" not in page


# ------------------------------------------------------------------ command


def test_the_command_says_when_there_is_no_game(forjia, tmp_path):
    code, envelope = forjia("watch", "--no-open")
    assert code == 2 and "No game here" in envelope["summary"]
    code, envelope = forjia("watch", str(tmp_path / "missing"), "--no-open")
    assert code == 2 and envelope["next"] == "forjia watch <game folder>"


def test_the_command_prints_its_address_and_stops_with_ctrl_c(forjia, game, monkeypatch):
    opened = []
    monkeypatch.setattr("webbrowser.open", opened.append)

    def interrupted(self):
        raise KeyboardInterrupt

    monkeypatch.setattr(watch_server.WatchServer, "serve_forever", interrupted)
    code, envelope = forjia("watch", str(game), "--port", "0")
    assert code == 0 and envelope["data"]["root"] == str(game.resolve())
    assert opened == [envelope["data"]["url"]]
