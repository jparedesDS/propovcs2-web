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
               links=["▶️ YouTube: https://www.youtube.com/@Pro.POV.CS2"], logos_dir=logos)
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
    assert page.index('class="povs"') < page.index('id="commands"') < page.index('id="gear"')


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
