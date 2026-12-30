"""free-assets: which sites may answer, the cache, the check of each file, archives, the search in
every source and Sketchfab. The network is fake."""

import hashlib
import io
import json
import os
import zipfile

import pytest
from test_skill_free_assets import load, opener_for

SEARCH = "https://api.sketchfab.com/v3/search"
UID = "a" * 32
ARCHIVE = "https://sketchfab-prod-media.s3.amazonaws.com/x.zip?signature=1"


def packed(**files):
    held = io.BytesIO()
    with zipfile.ZipFile(held, "w") as archive:
        for name, data in files.items():
            archive.writestr(name.replace("__", "/").replace("_dot_", "."), data)
    return held.getvalue()


@pytest.fixture
def skill():
    return load()


@pytest.fixture
def get(skill, tmp_path, capsys):
    def call(source, asset, opener, *more):
        code = skill.main(["get", source, asset, "--out", str(tmp_path / "art"), "--ledger",
                           str(tmp_path / "assets.csv"), *more], opener)
        return code, json.loads(capsys.readouterr().out)
    return call


@pytest.mark.parametrize("url", ["https://example.com/a", "http://polyhaven.com/a",
                                 "file:///etc/passwd", "https://polyhaven.com.example.com/a",
                                 "https://user@example.com:443/polyhaven.com"])
def test_only_the_sites_of_the_sources_are_asked(skill, url):
    import free_web

    with pytest.raises(free_web.Problem, match="refusing"):
        free_web.http_get(url)


def test_a_redirect_to_another_site_is_refused(skill):
    import free_web

    handler = free_web._Checked()
    with pytest.raises(free_web.Problem, match="refusing"):
        handler.redirect_request(None, None, 302, "", {}, "https://example.com/x")


def test_a_site_the_person_denied_is_not_asked(skill, monkeypatch):
    import free_web

    monkeypatch.setenv("FORJIA_DENIED_SITES", "polyhaven.com example.org")
    with pytest.raises(free_web.Problem, match=r"does not allow api\.polyhaven"):
        free_web.check_address("https://api.polyhaven.com/assets")
    free_web.check_address("https://ambientcg.com/x")


def registry(model):
    base = "https://raw.githubusercontent.com/"
    data = f"{base}ToxSam/open-source-3d-assets/main/data"
    return opener_for({
        f"{data}/projects.json": [{"id": "p", "license": "CC0", "asset_data_file": "assets/p"}],
        f"{data}/assets/p": [{"id": "m", "name": "m", "format": "GLB",
                              "model_file_url": f"{base}x/m.glb"}],
        f"{base}x/m.glb": model})


def test_a_second_download_comes_from_the_cache(get, tmp_path):
    opener = registry(b"glTF one")
    assert get("registry", "m", opener)[1]["data"]["from_cache"] == 0
    code, said = get("registry", "m", opener)
    assert code == 0 and said["data"]["from_cache"] == 1
    assert sum(url.endswith("m.glb") for url in opener.calls) == 1
    cached = next((tmp_path / "home/.forjia/cache/assets").iterdir())
    old = cached.stat().st_mtime - 40 * 86400
    os.utime(cached, (old, old))
    assert get("registry", "m", opener)[1]["data"]["from_cache"] == 0  # it may have changed


def test_a_page_with_the_name_of_a_file_is_refused(get, tmp_path):
    code, said = get("registry", "m", registry(b"<html>sign in</html>"))
    assert code == 1 and "is not a .glb file" in said["summary"]
    assert not (tmp_path / "art").exists() and not (tmp_path / "assets.csv").exists()


def polyhaven(data, md5):
    return opener_for({
        "https://api.polyhaven.com/info/wall": {"name": "Wall", "type": 1},
        "https://api.polyhaven.com/files/wall": {"Diffuse": {"2k": {"png": {
            "url": "https://dl.polyhaven.org/wall.png", "md5": md5}}}},
        "https://dl.polyhaven.org/": data})


def test_a_file_that_is_not_the_listed_one_is_refused(get):
    data = b"\x89PNG wall"
    right = hashlib.md5(data).hexdigest()
    assert "md5 differs" in get("polyhaven", "wall", polyhaven(data, "0" * 32))[1]["summary"]
    assert get("polyhaven", "wall", polyhaven(data, right))[0] == 0
    # The source changed the file: the cached one is no longer the listed one.
    new = b"\x89PNG new"
    changed = polyhaven(new, hashlib.md5(new).hexdigest())
    assert get("polyhaven", "wall", changed)[1]["data"]["from_cache"] == 0


def ambientcg(archive):
    return opener_for({
        "https://ambientcg.com/api/v3/assets": {"assets": [{"id": "Rock1", "downloads": [
            {"url": "https://ambientcg.com/get?file=Rock1_2K-PNG.zip"}]}]},
        "https://ambientcg.com/get": archive})


def test_an_archive_is_unpacked_without_what_no_game_reads(get, tmp_path):
    code, said = get("ambientcg", "Rock1", ambientcg(packed(
        Rock1_Color_dot_png=b"\x89PNG", maps__Rock1_dot_exr=b"\x76\x2f\x31\x01",
        run_dot_exe=b"MZ")))
    assert code == 0, said
    folder = tmp_path / "art" / "ambientcg-Rock1"
    assert sorted(p.name for p in folder.rglob("*") if p.is_file()) == ["Rock1.exr",
                                                                        "Rock1_Color.png"]


@pytest.mark.parametrize("name", ["../out.png", "/out.png", "c:/out.png", "..\\out.png"])
def test_an_archive_cannot_write_outside_its_folder(get, tmp_path, name):
    code, said = get("ambientcg", "Rock1", ambientcg(packed(**{name: b"\x89PNG"})))
    assert code == 1 and "outside" in said["summary"] and not (tmp_path / "art").exists()


def test_a_copy_the_game_already_has_is_said(get, tmp_path):
    twin = tmp_path / "art" / "old" / "chair.glb"
    twin.parent.mkdir(parents=True)
    twin.write_bytes(b"glTF one")
    code, said = get("registry", "m", registry(b"glTF one"))
    assert code == 0 and "chair.glb" in said["warnings"][0]


def sketchfab(label="CC Attribution", **more):
    return {f"https://api.sketchfab.com/v3/models/{UID}/download": {"gltf": {"url": ARCHIVE}},
            f"https://api.sketchfab.com/v3/models/{UID}": {
                "name": "Lamp", "license": {"label": label}, "viewerUrl": "https://sketchfab.com/x",
                "user": {"displayName": "Ann"}}, **more}


def test_sketchfab_needs_a_token_and_sends_it_to_nobody_else(get, tmp_path, monkeypatch):
    archive = packed(scene_dot_gltf=b"{}", scene_dot_bin=b"1", textures__a_dot_png=b"\x89PNG")
    answer, tokens = opener_for(sketchfab(**{ARCHIVE: archive})), []

    def opener(url, token=None):
        tokens.append((url, token))
        return answer(url)
    monkeypatch.delenv("SKETCHFAB_API_TOKEN", raising=False)
    code, said = get("sketchfab", UID, opener)
    assert code == 3 and "forjia services connect sketchfab" in said["summary"]
    monkeypatch.setenv("SKETCHFAB_API_TOKEN", "secret")
    code, said = get("sketchfab", UID, opener)
    assert code == 0 and said["data"]["credit"] is True
    assert '"Lamp" by Ann' in said["warnings"][0]
    assert [url for url, token in tokens if token] == [
        f"https://api.sketchfab.com/v3/models/{UID}/download"]
    assert (tmp_path / "art" / f"sketchfab-{UID}" / "scene.gltf").is_file()
    assert "secret" not in (tmp_path / "assets.csv").read_text() + json.dumps(said)
    # The address changes each time, and the model is the same.
    assert get("sketchfab", UID, opener)[1]["data"]["from_cache"] == 1


@pytest.mark.parametrize("label", ["CC Attribution-NonCommercial", "CC Attribution-NoDerivs",
                                   "Standard", ""])
def test_sketchfab_takes_only_licences_that_let_sell_and_change(get, monkeypatch, label):
    monkeypatch.setenv("SKETCHFAB_API_TOKEN", "secret")
    code, said = get("sketchfab", UID, opener_for(sketchfab(label)))
    assert code == 1 and "only CC0 and CC-BY" in said["summary"]


def model(uid, faces, **more):
    return {"uid": uid, "name": uid, "faceCount": faces, "viewerUrl": "https://sketchfab.com/x",
            "user": {"displayName": "Ann"},
            "archives": {"gltf": {"faceCount": faces, "textureMaxResolution": 2048}}, **more}


@pytest.fixture
def find(skill, capsys):
    def call(opener, *args):
        code = skill.main(["search", *args], opener)
        return code, json.loads(capsys.readouterr().out)
    return call


def test_one_source_takes_the_same_kinds_as_all(find):
    opener = opener_for({"https://ambientcg.com/api/v3/assets": {"assets": [{"id": "Rock1"}]}})
    code, said = find(opener, "ambientcg", "rock", "--type", "textures")
    assert code == 0 and said["data"]["results"][0]["type"] == "material"
    assert "type=material" in "".join(opener.calls)


def test_one_search_asks_every_source_and_one_that_fails_does_not_stop_it(find):
    opener = opener_for({
        SEARCH: {"results": [model("lamp1", 900), model("adult", 1, isAgeRestricted=True)]},
        "https://api.polyhaven.com/assets": {
            "lamp2": {"name": "Lamp", "type": 2, "polycount": 9000, "max_resolution": [4096, 4096]},
            "lamp3": {"name": "Lamp", "type": 2, "polycount": 100, "max_resolution": [1024, 1024]},
        }})
    code, said = find(opener, "all", "lamp", "--type", "models", "--max-triangles", "1000",
                      "--min-res", "2048")
    ids = {hit["id"]: hit for hit in said["data"]["results"]}
    assert code == 0 and "lamp1" in ids and not {"lamp2", "lamp3", "adult"} & set(ids)
    assert ids["lamp1"]["source"] == "sketchfab"
    assert "max_face_count=1000" in "".join(opener.calls)
    assert any(line.startswith("ambientcg:") for line in said["warnings"])
    assert any("does not say their triangles" in line for line in said["warnings"])
    assert find(opener, "all", "lamp")[0] == 2


def test_a_style_leaves_out_the_sources_of_another(find):
    code, said = find(opener_for({}), "all", "chair", "--type", "models", "--style", "low-poly")
    assert code == 0 and "polyhaven" not in said["data"]["searched"]
    assert {hit["source"] for hit in said["data"]["results"]} == {"kaykit"}
