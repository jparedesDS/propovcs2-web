"""The new look (14/12/2026): the home list, the player page, the cfg, the
removed pages' redirects, the videos page."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = Path(__file__).parent / "fixtures" / "feed.json"


def build(tmp_path, feed=None, collected=None):
    from propovcs2site.build import build as build_site
    from propovcs2site.compat import SiteConfig
    from propovcs2site.feed_data import load

    feed = feed or json.loads(FIXTURE.read_text(encoding="utf-8"))
    logos = tmp_path / "logos"
    logos.mkdir(exist_ok=True)
    (logos / "spirit.png").write_bytes((ROOT / "branding" / "avatar-800.png").read_bytes())
    out = tmp_path / "site"
    build_site(load(feed, collected), SiteConfig(), out, ROOT / "branding" / "source" / "fonts",
               links=["▶️ YouTube: https://www.youtube.com/@Pro.POV.CS2",
                      "🟣 Twitch (24/7): https://www.twitch.tv/propovcs2"], logos_dir=logos)
    return out


def read(out, rel):
    return (out / rel).read_text(encoding="utf-8")


def test_home_is_the_players_list(tmp_path):
    out = build(tmp_path)
    for rel in ("index.html", "players/index.html", "es/index.html"):
        page = read(out, rel)
        assert 'class="tcard"' in page and 'data-name="donk"' in page
        assert 'href="https://www.youtube.com/playlist?list=PLdonk"' in page
        assert 'data-copy="CS263KX"' in page and "/assets/flags/ru.svg" in page
    assert (out / "assets" / "flags" / "ru.svg").is_file()
    assert (out / "assets" / "teams" / "spirit.png").is_file()


def test_home_players_without_a_team_close_the_list_in_two_columns(tmp_path):
    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    feed["players"].append({**feed["players"][0], "name": "loner", "team": "", "hltv_team": "",
                            "steamid": "1", "steamids": ["1"], "demand": 1e9})
    page = read(build(tmp_path, feed), "index.html")
    cards = re.split(r'(?=<div class="tcard)', page)[1:]
    assert [c.startswith('<div class="tcard free"') for c in cards] == [False] * (len(cards) - 1) + [True]
    assert 'data-name="loner"' in cards[-1]


def test_benched_players_close_their_team_with_a_label(tmp_path):
    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    donk = feed["players"][0]
    feed["players"].append({**donk, "name": "sub", "steamid": "1", "steamids": ["1"],
                            "hltv_team": "", "benched": True, "demand": 1e9})
    out = build(tmp_path, feed)
    for rel, label in (("index.html", "Benched"), ("es/index.html", "Suplente")):
        page = read(out, rel)
        assert page.index('data-name="donk"') < page.index('data-name="sub"')  # though searched more
        assert page.count(f'<span class="bench">{label}</span>') == 1
    assert '<span class="bench">Benched</span>' in read(out, "players/sub/index.html")
    head = read(out, "players/donk/index.html").split('class="phead"')[1].split("</section>")[0]
    assert 'class="bench"' not in head


def test_home_daily_crosshair(tmp_path):
    page = read(build(tmp_path), "index.html")
    daily = page[page.index('class="daily"'):page.index('data-players')]
    assert "donk" in daily and "watch?v=vid9" in daily


def test_home_rows_carry_filter_data(tmp_path):
    page = read(build(tmp_path), "index.html")
    row = re.search(r'<div class="row" data-name="donk"[^>]*>', page).group(0)
    assert 'data-team="Spirit"' in row and 'data-country="ru"' in row and 'data-povs="2"' in row


def test_player_page_sections_in_order(tmp_path):
    page = read(build(tmp_path), "players/donk/index.html")
    # the owner, 14/12: the commands shown (not folded), then the POVs, as first designed
    assert page.index('id="settings"') < page.index('id="commands"') < page.index('class="povs"')
    assert '<details class="fold" id="commands"' not in page


def test_crosshair_sources_are_labelled(tmp_path):
    from propovcs2site.collect.store import empty

    collected = empty()
    collected["players"]["donk"] = {"cybershoke": {"updated": "2027-01-01", "code": "CSx",
                                                   "cvars": {"viewmodel_fov": "60"}}}
    page = read(build(tmp_path, collected=collected), "es/players/donk/index.html")
    src = page[page.index('class="src"'):]
    src = src[:src.index("</p>")]
    assert "demo de su partido" in src and "cybershoke.net" in src


def test_cfg_text(tmp_path):
    out = build(tmp_path)
    cfg = read(out, "players/donk/donk.cfg")
    assert cfg.startswith("// donk: CS2 config from propovcs2.com")
    lines = [line for line in cfg.splitlines() if line and not line.startswith("//")]
    assert "cl_crosshair_screen_height 960" in lines
    assert lines.index("cl_crosshair_screen_height 960") > lines.index("cl_crosshair_length 2")
    assert not any(line.startswith("sv_") for line in lines)
    assert 'href="/players/donk/donk.cfg" download' in read(out, "es/players/donk/index.html")


def test_cfg_file_name_is_ascii(tmp_path):
    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    feed["players"].append({"name": "Магистр", "steamid": "9", "steamids": ["9"], "team": "",
                            "prosettings": {"settings": {"DPI": "400"}, "cvars": {
                                "cl_crosshair_length": "3"}, "gear": {}}})
    out = build(tmp_path, feed)
    folders = [p.name for p in (out / "players").iterdir() if p.is_dir()]
    odd = [f for f in folders if f not in ("donk", "m0nesy")]
    assert odd and all(re.fullmatch(r"[a-z0-9-]+", f) for f in odd)
    assert (out / "players" / odd[0] / f"{odd[0]}.cfg").is_file()


def test_player_page_with_almost_nothing(tmp_path):
    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    feed["players"].append({"name": "x", "prosettings": {"settings": {"DPI": "400"}}})
    page = read(build(tmp_path, feed), "players/x/index.html")
    assert "None" not in page and 'class="povs"' not in page
    main = page[page.index("<main>"):page.index("</main>")]
    assert 'class="pv' not in main


def test_player_json_ld(tmp_path):
    page = read(build(tmp_path), "players/donk/index.html")
    raw = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1)
    data = json.loads(raw.replace("<\\/", "</"))
    types = [item["@type"] for item in data["@graph"]]
    assert "Person" in types and data["@graph"][1]["itemListElement"][0]["@type"] == "VideoObject"


def test_removed_pages_redirect(tmp_path):
    out = build(tmp_path)
    assert 'http-equiv="refresh" content="0; url=/"' in read(out, "compare/index.html")
    assert 'url=/es/"' in read(out, "es/compare/index.html")
    assert "url=/?team=Spirit" in read(out, "teams/spirit/index.html")
    for rel in ("mouse-settings", "video-settings", "changes", "teams"):
        assert "http-equiv" in read(out, f"{rel}/index.html")


def test_sitemap_has_videos_not_removed_pages(tmp_path):
    sitemap = read(build(tmp_path), "sitemap.xml")
    assert "/videos/" in sitemap and "/compare/" not in sitemap and "/teams/" not in sitemap


def test_videos_page_lists_the_newest_povs(tmp_path):
    page = read(build(tmp_path), "videos/index.html")
    assert page.index("watch?v=vid9") < page.index("watch?v=vid1")


def test_no_unfilled_placeholders(tmp_path):
    out = build(tmp_path)
    for rel in ("index.html", "es/index.html", "players/donk/index.html", "es/players/donk/index.html",
                "videos/index.html", "crosshairs/index.html", "gear/index.html"):
        page = read(out, rel)
        assert not re.search(r"\{[a-z_]+\}", page.replace("{%", "").replace("{{", "")), rel


def test_no_crosshair_is_drawn_without_commands(tmp_path):
    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    feed["players"].append({"name": "codeonly", "crosshair": "CSabc", "team": "",
                            "prosettings": {"settings": {"DPI": "400"}}})
    page = read(build(tmp_path, feed), "players/codeonly/index.html")
    big = page[page.index('<section class="phead">'):]
    big = big[:big.index("</span>")]
    assert "<svg" not in big and "⌖" in big


def test_player_socials_and_our_networks_have_icons(tmp_path):
    from propovcs2site.collect.store import empty

    collected = empty()
    collected["players"]["donk"] = {"prosettings": {"checked_at": 2e9, "settings": {}, "cvars": {},
                                                    "gear": {}, "socials": {"x": "https://x.com/d", "twitch": "https://twitch.tv/d"}}}
    out = build(tmp_path, collected=collected)
    page = read(out, "players/donk/index.html")
    soc = page[page.index('class="soc"'):]
    soc = soc[:soc.index("</div>")]
    assert soc.count("<svg") == 3  # X, Twitch and Steam
    top = page[page.index('<header'):page.index("</header>")]
    assert top.count('class="topnet"') >= 1 and "<svg" in top


def test_cfg_headers_never_break_lines(tmp_path):
    from propovcs2site.cfg import cfg_text
    from propovcs2site.data import PlayerPage

    page = PlayerPage(slug="x", name="Evil\nquit", team="", demand=0, crosshair_code="CS1\nquit",
                      code_source=("demo", 0.0))
    assert not any(line.strip() == "quit" for line in cfg_text(page, "https://s", "today").splitlines())


def test_the_commands_box_is_closed_before_the_povs(tmp_path):
    page = read(build(tmp_path), "players/donk/index.html")
    box = page[page.index('<div class="cmds">'):page.index('class="povs"')]
    assert box.count("<div") == box.count("</div>") and "</details>" not in box


def test_video_box_keeps_four_values_the_rest_below(tmp_path):
    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    snap = feed["players"][0]["prosettings"]
    snap["cvars"].update({"setting.videocfg_shadow_quality": "0", "setting.videocfg_texture_detail": "0",
                          "setting.msaa_samples": "4", "setting.shaderquality": "0",
                          "setting.videocfg_particle_detail": "0", "setting.videocfg_ao_detail": "0"})
    page = read(build(tmp_path, feed), "players/donk/index.html")
    box = page[page.index('<h3>VIDEO'):]
    box = box[:box.index("</section>")]
    video_box = box[:box.index('class="allvideo"')] if 'class="allvideo"' in box else box
    assert video_box.count("<b>") <= 4
    assert 'class="allvideo"' in page and page.count("Particles") >= 1


def test_video_box_shows_vsync_and_reflex_the_rest_below(tmp_path):
    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    snap = feed["players"][0]["prosettings"]
    snap["settings"].update({"Brightness": "93%", "Display Mode": "Fullscreen", "V-Sync": "Disabled",
                             "NVIDIA Reflex": "Enabled", "NVIDIA G-Sync": "Disabled", "Max FPS": "400"})
    snap["cvars"].update({"setting.msaa_samples": "4", "setting.videocfg_shadow_quality": "2",
                          "r_player_visibility_mode": "1"})
    page = read(build(tmp_path, feed), "players/donk/index.html")
    box = page[page.index('<h3>VIDEO'):]
    box = box[:box.index("</section>")]
    assert "V-Sync" in box and "NVIDIA Reflex" in box
    assert "MSAA" not in box and "Shadow" not in box
    strip = page[page.index('class="allvideo"'):]
    strip = strip[:strip.index("</section>")]
    for text in ("Brightness", "93%", "Display mode", "Fullscreen", "Boost player contrast",
                 "G-Sync", "Max FPS", "400", "MSAA", "4x", "Shadows", "High"):
        assert text in strip, text
    assert "V-Sync" not in strip and "Reflex" not in strip
    assert strip.index("Brightness") < strip.index("Max FPS") < strip.index("MSAA")


def test_unknown_video_values_are_not_shown(tmp_path):
    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    feed["players"][0]["prosettings"]["settings"].update({"V-Sync": "Unknown", "Max FPS": "Unknown"})
    page = read(build(tmp_path, feed), "players/donk/index.html")
    assert "Unknown" not in page


def test_cfg_download_sits_next_to_copy_code(tmp_path):
    page = read(build(tmp_path), "es/players/donk/index.html")
    btns = page[page.index('<div class="btns">'):]
    btns = btns[:btns.index("</div>")]
    assert 'href="/players/donk/donk.cfg" download' in btns
    assert btns.index("copy") < btns.index(".cfg")
    assert page.count(".cfg\" download") == 1


def test_phone_settings_boxes_one_per_row():
    css = (ROOT / "propovcs2site" / "static" / "site.css").read_text(encoding="utf-8")
    phone = css[css.index("@media (max-width: 560px)"):]
    assert ".grid4 { grid-template-columns: minmax(0, 1fr)" in phone[:phone.index("\n}")]
    assert "overflow-wrap: anywhere" not in css[css.index(".kv b"):css.index("\n", css.index(".kv b"))]


def test_players_json_indexes_every_page(tmp_path):
    from datetime import UTC, datetime

    out = build(tmp_path)
    index = json.loads(read(out, "players.json"))
    assert index["players"]["donk"] == "/players/donk/"
    pages = [p for p in (out / "players").iterdir() if (p / "index.html").is_file()]
    assert len(index["players"]) == len(pages)
    made = datetime.fromisoformat(index["generated_at"])
    assert abs((datetime.now(UTC) - made).total_seconds()) < 60
