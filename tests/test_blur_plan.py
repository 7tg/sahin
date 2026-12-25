import json, subprocess, sys, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
GEN = ROOT / "profile/blur/make-blur-plan.py"

def plan(tmp_path):
    out = tmp_path / "BLUR.json"
    subprocess.run([sys.executable, str(GEN), str(out)], check=True)
    return json.loads(out.read_text())

def all_placements(p):
    for o in [p] + p["options"]:
        for key in ("game_files", "system_files"):
            yield from o.get(key, [])

def test_identity(tmp_path):
    p = plan(tmp_path)
    assert (p["schema"], p["game"], p["prefix"]) == (1, "BLUR", "sahin")
    assert p["profile"]["id"] == "pb-blur"
    assert p["profile"]["executable"] == "C:\\Games\\BLUR\\Blur.exe"
    assert "dsound=n,b" in p["profile"]["dll_overrides"]

BUNDLED = {"asi-loader", "playstation-prompts"}

def test_every_source_pinned_and_downloadable(tmp_path):
    for sid, s in plan(tmp_path)["sources"].items():
        assert re.fullmatch(r"[0-9a-f]{64}", s["sha256"]), sid
        assert s["size"] > 0, sid
        if sid in BUNDLED:
            assert "url" not in s, sid
        else:
            assert s["url"].startswith("https://"), sid

def test_placements_match_the_parser(tmp_path):
    p = plan(tmp_path)
    for g in all_placements(p):
        assert g["source"] in p["sources"]
        m, to = g.get("member", ""), g["to"]
        if m.endswith("/"):
            assert to == "" or to.endswith("/")
        else:
            assert to and not to.endswith("/")
        assert "\\" not in m + to

def test_mods_and_options(tmp_path):
    p = plan(tmp_path)
    targets = {g["to"].lower() for g in p["game_files"]}
    assert "dsound.dll" in targets
    opts = {o["id"]: o for o in p["options"]}
    assert opts["online"]["default"] is True
    assert {g["to"].lower() for g in opts["online"]["game_files"]} == {"scripts/amax-redirect.asi"}
    assert any(t["to"].lower() == "scripts/amax-redirect.cfg" for t in opts["online"]["texts"])
    assert opts["amax-client"]["default"] is False
    placed = {(g.get("member", ""), g["to"]) for g in opts["amax-client"]["game_files"]}
    assert ("amax/", "amax/") in placed and ("d3d9.dll", "d3d9.dll") in placed

def test_strip_lists_mod_leftovers(tmp_path):
    strip = {s.lower() for s in plan(tmp_path)["strip"]}
    assert {"dsound.dll", "dinput8.dll", "d3d9.dll", "scripts", "amax", "lua5.1.dll", "discord-rpc.dll"} <= strip

def test_players_save_seeds_blurs_save_folder(tmp_path):
    assert plan(tmp_path)["user_seeds"] == [
        {"from": "blursave", "file": "AppData/Roaming/Bizarre Creations/Blur/save/blursave"}]

def test_resolution_reaches_blurs_settings(tmp_path):
    files = plan(tmp_path)["user_files"]
    assert files == [{
        "file": "AppData/Roaming/Bizarre Creations/Blur/settings.xml",
        "element": "shared_graphical_settings",
        "attributes": {"width": "{width}", "height": "{height}"},
    }]
    for f in files:
        parts = f["file"].split("/")
        assert all(p not in ("", ".", "..") for p in parts) and "\\" not in f["file"]

def test_no_copyrighted_inline_content(tmp_path):
    text = json.dumps(plan(tmp_path))
    assert "blur_12" not in text and "speed.exe" not in text

def test_playstation_prompts(tmp_path):
    p = plan(tmp_path)
    prompts = [g for g in p["game_files"] if g["source"] == "playstation-prompts"]
    assert {g["to"] for g in prompts} == {"scripts/DS2TexInject.asi", "DS2TexInject.ini", "texmod/"}
    assert all(g["source"] != "playstation-prompts" for o in p["options"] for g in o.get("game_files", []))
    assert {"texmod", "DS2TexInject.ini"} <= set(p["strip"])

def test_no_intro_movies(tmp_path):
    strip = plan(tmp_path)["strip"]
    assert {"UI/movies/atvi.bik", "UI/movies/BizarreSplash.bik", "UI/movies/BlurAttract.bik"} <= set(strip)

def test_base_placements_have_no_external_sources(tmp_path):
    p = plan(tmp_path)
    for placement in p["game_files"] + p["system_files"]:
        assert "url" not in p["sources"][placement["source"]]


def test_checked_in_plan_matches_generated_plan(tmp_path):
    generated = plan(tmp_path)
    checked_in = json.loads((ROOT / "launcher/assets/plans/BLUR.json").read_text())
    assert checked_in == generated


def test_turkish_text(tmp_path):
    p = plan(tmp_path)
    opts = {o["id"]: o for o in p["options"]}
    tr = opts["turkish"]
    # Off by default, on by default on a Turkish console; the game stays English underneath.
    assert tr["default"] is False and tr["default_languages"] == ["tr"] and tr["language"] == "english"
    assert {(g["member"], g["to"]) for g in tr["game_files"]} == {
        ("scripts/blur_tr.asi", "scripts/blur_tr.asi"),
        ("scripts/blur-tr-oltx/", "scripts/blur-tr-oltx/")}
    assert p["sources"]["turkish"]["url"].startswith("https://github.com/7tg/blur-tr/releases/download/")
    assert all(g["source"] != "turkish" for g in p["game_files"])
