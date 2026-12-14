"""Copied from cs2pov's tests/test_site.py (14/12/2026): the generator's own tests."""
import re
from datetime import UTC, datetime
ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]


def test_slugs_are_ascii_unique_and_stable():
    from propovcs2site.data import unique_slugs

    names = ["m0NESY", "910", "s1mple", "Zyw.Oo", "Магистр", "zywoo", "zyw-oo"]
    got = unique_slugs(names)
    assert got["m0NESY"] == "m0nesy" and got["910"] == "910" and got["s1mple"] == "s1mple"
    assert got["Zyw.Oo"] == "zyw-oo" and got["zywoo"] == "zywoo"
    assert all(re.fullmatch(r"[a-z0-9-]+", s) for s in got.values())
    assert len(set(got.values())) == len(names)  # "zyw-oo" twice: one gets "-2"
    assert unique_slugs(names) == got


def test_console_line_drops_what_cs2_would_reject():
    from propovcs2site.data import clean_cvars, console_line

    keys = ["viewmodel_fov", "viewmodel_offset_x", "cl_righthand", "cl_bob_lower_amt"]
    cvars = {"viewmodel_fov": "68", "viewmodel_offset_x": " 2.5", "cl_righthand": "",
             "cl_bob_lower_amt": "default value", "sv_cheats": "1"}
    assert console_line(clean_cvars(cvars, keys)) == "viewmodel_fov 68; viewmodel_offset_x 2.5"


def test_crosshair_svg_draws_arms_dot_and_colour():
    from propovcs2site.crosshair import crosshair_svg

    base = {"cl_crosshairsize": "2", "cl_crosshairthickness": "1", "cl_crosshairgap": "-2",
            "cl_crosshaircolor": "1"}
    svg = crosshair_svg(base)
    assert svg.startswith("<svg") and svg.count("<rect") == 4
    assert "#00ff00" in svg.lower() and "<circle" not in svg
    assert "<circle" in crosshair_svg({**base, "cl_crosshairdot": "1"})
    assert crosshair_svg({**base, "cl_crosshair_t": "1"}).count("<rect") == 3
    custom = crosshair_svg({**base, "cl_crosshaircolor": "5", "cl_crosshaircolor_r": "255",
                            "cl_crosshaircolor_g": "0", "cl_crosshaircolor_b": "255"})
    assert "#ff00ff" in custom.lower()


def test_crosshair_style():
    from propovcs2site.crosshair import crosshair_style

    assert crosshair_style({"cl_crosshairdot": "1", "cl_crosshairsize": "0"}) == "dot"
    assert crosshair_style({"cl_crosshairsize": "2"}) == "small"
    assert crosshair_style({"cl_crosshairsize": "3"}) == "classic"
    assert crosshair_style({"cl_crosshairsize": "4.5"}) == "large"
    assert crosshair_style({}) == "large"  # CS2's default size is 5


def test_every_language_has_every_key():
    from propovcs2site import i18n

    assert i18n.LANGS == ["en", "ru", "pt-br", "es", "zh-hans", "zh-hant"]
    for key, texts in i18n.TEXTS.items():
        assert len(texts) == len(i18n.LANGS) and all(t.strip() for t in texts), key


def test_t_formats_and_falls_back():
    from propovcs2site.i18n import HTML_LANG, prefix, t

    assert "donk" in t("ru", "title_player", name="donk")
    assert t("ru", "title_player", name="donk") != t("en", "title_player", name="donk")
    assert t("xx", "copy") == t("en", "copy") and t("es", "no_such_key") == "no_such_key"
    assert prefix("en") == "" and prefix("pt-br") == "/pt-br" and HTML_LANG["zh-hant"] == "zh-Hant"


def sample_site():
    from propovcs2site.data import PlayerPage, SiteData, Video

    videos = [Video("vid1", "donk POV 1", 20, 200.0), Video("vid0", "donk POV 0", 10, 100.0)]
    donk = PlayerPage(
        slug="donk", name="donk", team="Spirit", demand=500.0,
        hltv={"real_name": "Danil Kryshkovets", "country": "Russia", "age": 19, "rating": "1.33",
              "top20": [{"rank": 1, "year": 2024}], "majors": 1, "major_mvps": 1, "mvps": 13,
              "trophies": [{"name": "IEM Katowice 2024", "kind": "event",
                            "icon": "https://img-cdn.hltv.org/eventtrophy/x.png", "year": 2024}],
              "fetched_at": 1_794_000_000.0},
        crosshair_code="CS263KX", crosshair=[("cl_crosshairsize", "2"), ("cl_crosshairgap", "-3")],
        mouse={"DPI": "800", "Sensitivity": "1.25", "eDPI": "1000"},
        video=[("resolution", "1280×960"), ("aspect", "4:3 Stretched"), ("shadows", "High")],
        viewmodel=[("viewmodel_fov", "68"), ("viewmodel_offset_x", "2.5")],
        hud=[("hud_scaling", "0.85")], gear={"Mouse": "ZOWIE x donk"}, videos=videos,
        hltv_id="21167")
    bare = PlayerPage(slug="m0nesy", name="m0NESY", team="", demand=10.0,
                      crosshair_code="CSabc")
    extra = [PlayerPage(slug=f"p{i}", name=f"p{i}", team="T", demand=1.0,
                        mouse={"DPI": "400", "Sensitivity": str(s), "eDPI": str(e)})
             for i, (s, e) in enumerate(((2.0, 800), (3.0, 1200)))]
    return SiteData(players=[donk, bare, *extra], videos=videos,
                    totals={"povs": 2, "players": 4, "views": 30})


def test_build_writes_every_page_in_every_language(tmp_path):
    out, written = built(tmp_path)
    for lang in ("", "ru/", "pt-br/", "es/", "zh-hans/", "zh-hant/"):
        for page in ("index.html", "players/donk/index.html", "players/m0nesy/index.html",
                     "crosshairs/index.html", "mouse-settings/index.html",
                     "video-settings/index.html"):
            assert (out / lang / page).is_file(), lang + page
    assert (out / "CNAME").read_text().strip() == "propovcs2.com"
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "https://propovcs2.com/" in readme and "ko-fi.com/jparedesds" in readme
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://propovcs2.com/players/donk/" in sitemap
    assert "https://propovcs2.com/ru/crosshairs/" in sitemap
    assert "Sitemap: https://propovcs2.com/sitemap.xml" in (out / "robots.txt").read_text()
    assert (out / "assets" / "site.css").is_file() and (out / "assets" / "site.js").is_file()
    assert "players/donk/index.html" in written


def test_player_page_has_copyable_commands_and_hreflang(tmp_path):
    out, _ = built(tmp_path)
    page = (out / "players" / "donk" / "index.html").read_text(encoding="utf-8")
    assert 'data-copy="viewmodel_fov 68; viewmodel_offset_x 2.5"' in page
    assert 'data-copy="CS263KX"' in page and "<svg" in page
    assert 'hreflang="ru" href="https://propovcs2.com/ru/players/donk/"' in page
    assert 'hreflang="x-default" href="https://propovcs2.com/players/donk/"' in page
    assert "Danil Kryshkovets" in page and "IEM Katowice 2024" in page
    assert '"@type": "Person"' in page and '"@type": "VideoObject"' in page
    assert "https://www.youtube.com/watch?v=vid1" in page
    ru = (out / "ru" / "players" / "donk" / "index.html").read_text(encoding="utf-8")
    assert 'lang="ru"' in ru and "Прицел" in ru


def test_partial_player_page_leaves_out_empty_boxes(tmp_path):
    from propovcs2site.i18n import t

    out, _ = built(tmp_path)
    page = (out / "players" / "m0nesy" / "index.html").read_text(encoding="utf-8")
    assert 'data-copy="CSabc"' in page
    for key in ("gear", "their_povs", "video", "mouse", "trophies"):
        assert f">{t('en', key)}<" not in page, key
    assert "None" not in page


def test_amazon_link_carries_the_tag_only_when_set():
    from propovcs2site.build import amazon_link

    assert amazon_link("ZOWIE x donk", "") == "https://www.amazon.com/s?k=ZOWIE+x+donk"
    assert amazon_link("ZOWIE x donk", "pro-20") == \
        "https://www.amazon.com/s?k=ZOWIE+x+donk&tag=pro-20"


def test_comments_only_with_the_comments_server(tmp_path):
    """18/11/2026: Cusdis' server down for days: the comments are Isso's, on
    our own server (comments.propovcs2.com), in the page's language."""
    out, _ = built(tmp_path)
    page = (out / "players" / "donk" / "index.html").read_text(encoding="utf-8")
    assert "isso" not in page and "cusdis" not in page
    out, _ = built(tmp_path / "b", comments_url="https://comments.example.com/")
    page = (out / "players" / "donk" / "index.html").read_text(encoding="utf-8")
    assert 'data-isso="https://comments.example.com/"' in page
    assert 'src="https://comments.example.com/js/embed.min.js"' in page
    assert 'id="isso-thread"' in page and 'data-isso-id="en/donk"' in page
    assert 'data-isso-lang="en"' in page and "cusdis" not in page
    for lang, isso in (("ru", "ru"), ("pt-br", "pt_BR"), ("zh-hans", "zh_CN"), ("zh-hant", "zh_TW")):
        page = (out / lang / "players" / "donk" / "index.html").read_text(encoding="utf-8")
        assert f'data-isso-lang="{isso}"' in page and f'data-isso-id="{lang}/donk"' in page


def test_index_summaries(tmp_path):
    out, _ = built(tmp_path)
    mouse = (out / "mouse-settings" / "index.html").read_text(encoding="utf-8")
    assert 'data-stat="median-edpi">1000<' in mouse  # 800, 1000, 1200
    video = (out / "video-settings" / "index.html").read_text(encoding="utf-8")
    assert "1280×960" in video
    cross = (out / "crosshairs" / "index.html").read_text(encoding="utf-8")
    assert 'data-style="small"' in cross and "CSabc" in cross


def test_no_private_data_in_the_site(tmp_path):
    out, _ = built(tmp_path)
    for path in out.rglob("*"):
        if path.is_file() and path.suffix in (".html", ".xml", ".txt", ".js", ".css"):
            text = path.read_text(encoding="utf-8")
            assert "config.yaml" not in text and "765" not in text, path


def test_crosshair_cvars_become_cs2_commands():
    from propovcs2site.data import CROSSHAIR, clean_cvars

    cvars = {"cl_crosshair_length": "2", "cl_crosshair_thickness": "1", "cl_crosshair_gap": "-3",
             "cl_crosshaircolor_r": "0", "cl_crosshaircolor_g": "255", "cl_crosshaircolor_b": "247",
             "cl_crosshaircolor_a": "255", "cl_crosshairoutline_r": "0",
             "cl_crosshair_screen_height": "960", "cl_crosshairdot": "0"}
    got = clean_cvars(cvars, CROSSHAIR)
    # prosettings.net's names are CS2's own current commands (its client.dll:
    # "Length of each crosshair bar, scaled with screen resolution"), kept as
    # they are; the screen height they were set at goes last, since setting a
    # size resets it (14/12/2026).
    assert dict(got) == {"cl_crosshair_length": "2", "cl_crosshair_thickness": "1",
                         "cl_crosshair_gap": "-3", "cl_crosshaircolor": "5",
                         "cl_crosshaircolor_r": "0", "cl_crosshaircolor_g": "255",
                         "cl_crosshaircolor_b": "247", "cl_crosshaircolor_a": "255",
                         "cl_crosshairoutline_r": "0", "cl_crosshair_screen_height": "960",
                         "cl_crosshairdot": "0"}
    assert got[-1] == ("cl_crosshair_screen_height", "960")


def test_the_preview_draws_prosettings_pixels_at_their_screen_height():
    from propovcs2site.data import preview_cvars

    donk = {"cl_crosshair_length": "2", "cl_crosshair_thickness": "2", "cl_crosshair_gap": "1",
            "cl_crosshair_screen_height": "960", "cl_crosshaircolor_r": "255"}
    view = preview_cvars(donk)
    assert (view["cl_crosshairsize"], view["cl_crosshairthickness"], view["cl_crosshairgap"]) == (
        "1", "1", "-2")
    taller = preview_cvars({**donk, "cl_crosshair_length": "4", "cl_crosshair_screen_height": "1920"})
    assert taller["cl_crosshairsize"] == "1"
    # CS2's own values, when known, are kept as they are.
    assert preview_cvars({**donk, "cl_crosshairsize": "1.5"})["cl_crosshairsize"] == "1.5"
    assert "cl_crosshairsize" not in preview_cvars({"cl_crosshair_length": "x"})


def test_home_shows_eight_most_searched_and_the_latest_povs_before_all_players(tmp_path):
    from propovcs2site import build as building
    from propovcs2site.i18n import t

    assert building.HOME_TOP == 8
    out, _ = built(tmp_path)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert home.index(t("en", "latest_povs")) < home.index(t("en", "see_all", n=4))


def test_player_photos_keep_the_head_in_view():
    css = (ROOT / "propovcs2site" / "static" / "site.css").read_text(encoding="utf-8")
    assert "object-position: 50% 0" in css


def test_networks_are_icons_with_their_name(tmp_path):
    from propovcs2site.build import _socials

    found = _socials(["🎵 TikTok: https://www.tiktok.com/@propov_cs2",
                      "🟣 Twitch (24/7): https://www.twitch.tv/propovcs2"])
    assert [s["key"] for s in found] == ["youtube", "tiktok", "twitch"]
    assert found[1]["label"] == "TikTok" and found[2]["always"]
    out, _ = built(tmp_path)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert home.count('class="net-ico"') >= 3 and "<svg" in home


def test_home_invites_to_follow_with_the_247_stream(tmp_path):
    """12/11/2026: the follow block is every page's footer, its networks as
    the minimal buttons with their icon; only the home page's footer has the Kick
    stream, playing at once (Twitch's player would wait for a click)."""
    out, _ = built(tmp_path)
    home = (out / "index.html").read_text(encoding="utf-8")
    kick = '<iframe src="https://player.kick.com/propovcs2?autoplay=true&amp;muted=true"'
    foot = home[home.index('<footer'):]
    assert kick in foot and 'class="follow' in foot and foot.count('class="net big"') == 3
    assert home.index('class="net big"') < home.index('class="search"')  # the hero's row stays
    page = (out / "players" / "donk" / "index.html").read_text(encoding="utf-8")
    foot = page[page.index('<footer'):]
    assert 'class="follow' in foot and foot.count('class="net big"') == 3
    assert "player.kick.com" not in page


def test_video_page_splits_resolutions_and_aspect(tmp_path):
    from propovcs2site.i18n import t

    out, _ = built(tmp_path)
    video = (out / "video-settings" / "index.html").read_text(encoding="utf-8")
    assert 'class="shares-col"' in video and video.count('class="shares-col"') == 2
    assert t("en", "top_aspects") in video


def test_crosshair_commands_fold_away_but_copy_whole(tmp_path):
    out, _ = built(tmp_path)
    page = (out / "players" / "donk" / "index.html").read_text(encoding="utf-8")
    assert '<details class="cmds">' in page
    assert 'data-copy="cl_crosshairsize 2; cl_crosshairgap -3"' in page


def test_players_page_shows_every_player_with_photo(tmp_path):
    out, _ = built(tmp_path)
    for lang in ("", "ru/"):
        page = (out / lang / "players" / "index.html").read_text(encoding="utf-8")
        assert page.count('class="pl"') == 4  # every player, not only the most searched
        assert 'data-search=".grid .pl"' in page
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/players/"' in home  # the menu's Players
    assert "https://propovcs2.com/players/" in (out / "sitemap.xml").read_text(encoding="utf-8")


def test_favicon_and_404(tmp_path):
    from PIL import Image

    out, _ = built(tmp_path)
    assert Image.open(out / "favicon.ico").size == (48, 48)
    assert Image.open(out / "assets" / "apple-touch-icon.png").size == (180, 180)
    page = (out / "players" / "donk" / "index.html").read_text(encoding="utf-8")
    assert '<link rel="icon" href="/favicon.ico"' in page
    assert '<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">' in page
    missing = (out / "404.html").read_text(encoding="utf-8")
    assert 'href="/players/"' in missing and 'name="robots" content="noindex"' in missing


def test_fonts_are_woff2(tmp_path):
    out, _ = built(tmp_path)
    fonts = sorted(p.name for p in (out / "assets" / "fonts").iterdir())
    assert all(not f.endswith(".ttf") for f in fonts)
    assert "BigShouldersDisplay-Black.woff2" in fonts and "OFL-jetbrainsmono.txt" in fonts
    css = (out / "assets" / "site.css").read_text(encoding="utf-8")
    assert "BigShouldersDisplay-Black.woff2) format(\"woff2\")" in css and ".ttf" not in css
    page = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/assets/fonts/BigShouldersDisplay-Black.woff2" as="font" type="font/woff2"' in page


def test_analytics_only_with_a_token(tmp_path):
    out, _ = built(tmp_path)
    assert "cloudflareinsights" not in (out / "index.html").read_text(encoding="utf-8")
    out, _ = built(tmp_path / "b", analytics_token="0123abcd")
    page = (out / "players" / "donk" / "index.html").read_text(encoding="utf-8")
    assert 'src="https://static.cloudflareinsights.com/beacon.min.js"' in page
    assert '"token": "0123abcd"' in page


def test_privacy_page_in_english_and_spanish_linked_from_every_footer(tmp_path):
    out, _ = built(tmp_path, amazon_tag="pro-20", comments_url="https://c.example.com/",
                    analytics_token="t")
    en = (out / "privacy" / "index.html").read_text(encoding="utf-8")
    es = (out / "es" / "privacy" / "index.html").read_text(encoding="utf-8")
    for text, words in ((en, ("cookies", "Amazon", "Cloudflare", "Kick", "Isso")),
                        (es, ("cookies", "Amazon", "Cloudflare", "Kick", "Isso"))):
        assert all(w in text for w in words)
    assert 'href="/privacy/"' in (out / "players" / "donk" / "index.html").read_text(encoding="utf-8")
    assert 'href="/es/privacy/"' in (out / "es" / "index.html").read_text(encoding="utf-8")
    assert 'href="/privacy/"' in (out / "ru" / "index.html").read_text(encoding="utf-8")
    assert "https://propovcs2.com/privacy/" in (out / "sitemap.xml").read_text(encoding="utf-8")
    assert 'hreflang="ru"' not in en and 'hreflang="es" href="https://propovcs2.com/es/privacy/"' in en


def test_google_analytics_only_after_consent(tmp_path):
    """GA sets cookies: in the EU it may only run once the visitor accepts.
    The page carries the banner and the ID; site.js loads gtag on "yes"."""
    out, _ = built(tmp_path)
    page = (out / "index.html").read_text(encoding="utf-8")
    assert 'id="consent"' not in page and "googletagmanager" not in page
    out, _ = built(tmp_path / "b", ga_id="G-2667EZYBGK")
    page = (out / "es" / "players" / "donk" / "index.html").read_text(encoding="utf-8")
    assert 'id="consent" hidden data-ga="G-2667EZYBGK"' in page
    assert "googletagmanager" not in page  # never in the page itself: only site.js, on "yes"
    assert 'data-consent="yes"' in page and 'data-consent="no"' in page
    assert 'data-consent-reset' in page  # the footer's "Cookies" asks again
    js = (out / "assets" / "site.js").read_text(encoding="utf-8")
    assert "https://www.googletagmanager.com/gtag/js?id=" in js and "localStorage" in js
    es = (out / "es" / "privacy" / "index.html").read_text(encoding="utf-8")
    assert "Google Analytics" in es
    en = (out / "privacy" / "index.html").read_text(encoding="utf-8")
    assert "Google Analytics" in en


def built(tmp_path, data=None, logos_dir=None, **cfg):
    from propovcs2site.build import build
    from propovcs2site.compat import SiteConfig

    out = tmp_path / "site"
    written = build(data or sample_site(), SiteConfig(**cfg), out, ROOT / "branding" / "source" / "fonts",
                    links=["▶️ YouTube: https://youtube.com/@propovcs2",
                           "🟣 Twitch (24/7): https://www.twitch.tv/propovcs2",
                           "🟢 Kick (24/7): https://kick.com/propovcs2"],
                    logos_dir=logos_dir)
    return out, written
