"""The site's data from the laptop's feed (propovcs2site.feed_data)."""
import json
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "feed.json"


def load():
    from propovcs2site.feed_data import load

    return load(json.loads(FIXTURE.read_text(encoding="utf-8")))


def page(data, name):
    return next(p for p in data.players if p.name == name)


def test_load_builds_player_pages_from_the_feed():
    data = load()
    assert [p.name for p in data.players] == ["donk", "m0NESY"]  # the most searched first
    donk = page(data, "donk")
    assert donk.slug == "donk" and donk.team == "Spirit" and donk.crosshair_code == "CS263KX"
    assert donk.mouse["DPI"] == "800" and donk.gear["Mouse"] == "ZOWIE x donk"
    assert ("cl_crosshair_length", "2") in donk.crosshair
    assert donk.viewmodel == [("viewmodel_fov", "68")] and donk.hud == [("hud_scaling", "0.85")]
    assert donk.hltv == {} and donk.photo == ""


def test_load_uses_every_steamid_of_a_player():
    donk = page(load(), "donk")
    assert [v.youtube_id for v in donk.videos] == ["vid9", "vid1"]  # vid9 is his second id's


def test_load_totals_and_daily():
    data = load()
    assert data.totals["povs"] == 2 and data.totals["players"] == 2
    assert data.daily == "donk"
    assert [v.youtube_id for v in data.videos] == ["vid9", "vid1"]


def test_load_without_daily_or_povs():
    from propovcs2site.feed_data import load as load_feed

    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    feed["daily"], feed["povs"] = None, []
    data = load_feed(feed)
    assert data.daily == "" and data.totals["povs"] == 0 and page(data, "donk").videos == []


def test_load_views_and_settings_changes():
    data = load()
    assert data.totals["views"] == 42
    assert [(c.name, c.key, c.slug) for c in data.changes] == [("donk", "Mouse", "donk"),
                                                               ("ghost", "DPI", "")]
    assert [c.key for c in page(data, "donk").changes] == ["Mouse"]


def collected(**players):
    from propovcs2site.collect.store import empty

    data = empty()
    data["players"] = players
    return data


def feed():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_load_keeps_the_newest_prosettings():
    from propovcs2site.feed_data import load as load_feed

    newer = collected(donk={"prosettings": {"checked_at": 2e9, "settings": {"DPI": "400"},
                                            "cvars": {}, "gear": {}, "socials": {}}})
    assert page(load_feed(feed(), newer), "donk").mouse["DPI"] == "400"
    older = collected(donk={"prosettings": {"checked_at": 1e9, "settings": {"DPI": "400"},
                                            "cvars": {}, "gear": {}, "socials": {}}})
    assert page(load_feed(feed(), older), "donk").mouse["DPI"] == "800"


def test_load_cybershoke_cvars_when_newer():
    from propovcs2site.feed_data import load as load_feed

    newer = collected(donk={"cybershoke": {"updated": "2027-01-01", "code": "CSx",
                                           "cvars": {"viewmodel_fov": "60"}}})
    assert ("viewmodel_fov", "60") in page(load_feed(feed(), newer), "donk").viewmodel
    older = collected(donk={"cybershoke": {"updated": "2020-01-01", "code": "CSx",
                                           "cvars": {"viewmodel_fov": "60"}}})
    assert ("viewmodel_fov", "68") in page(load_feed(feed(), older), "donk").viewmodel


def test_load_crosshair_code_from_the_demo_first():
    from propovcs2site.feed_data import load as load_feed

    data = collected(donk={"cybershoke": {"updated": "2027-01-01", "code": "CSx", "cvars": {}}},
                     m0nesy={"cybershoke": {"updated": "2027-01-01", "code": "CSm", "cvars": {}}})
    loaded = load_feed(feed(), data)
    assert page(loaded, "donk").crosshair_code == "CS263KX"  # the feed's demo code
    assert page(loaded, "m0NESY").crosshair_code == "CSm"  # no demo code: cybershoke's


def test_load_socials_and_steam():
    from propovcs2site.feed_data import load as load_feed

    data = collected(donk={"prosettings": {"checked_at": 1.0, "settings": {}, "cvars": {},
                                           "gear": {}, "socials": {"x": "https://twitter.com/donk1337"}}})
    donk = page(load_feed(feed(), data), "donk")
    assert donk.socials == {"x": "https://twitter.com/donk1337"}
    assert donk.steam == "https://steamcommunity.com/profiles/765"


def test_load_collected_views_and_merged_changes():
    from propovcs2site.feed_data import load as load_feed

    data = collected()
    data["views"] = {"vid9": 99}
    data["changes"] = [{"at": 10.0, "name": "donk", "key": "DPI", "old": "800", "new": "400"},
                       {"at": 9.0, "name": "donk", "key": "Mouse", "old": "A", "new": "B"}]
    loaded = load_feed(feed(), data)
    assert {v.youtube_id: v.views for v in loaded.videos}["vid9"] == 99
    assert [(c.key, c.at) for c in loaded.changes] == [("DPI", 10.0), ("Mouse", 9.0),
                                                       ("DPI", 8.0)]  # no duplicate Mouse


def test_load_without_collected_is_unchanged():
    from propovcs2site.feed_data import load as load_feed

    assert load_feed(feed()) == load_feed(feed(), None)


def test_load_same_day_cybershoke_wins():
    from propovcs2site.feed_data import load as load_feed

    # prosettings read at 2026-12-11 15:00 UTC; cybershoke's config of the same day
    data = collected(donk={"prosettings": {"checked_at": 1797001200.0, "settings": {}, "cvars": {
        "viewmodel_fov": "68"}, "gear": {}, "socials": {}},
        "cybershoke": {"updated": "2026-12-11", "code": "CSx", "cvars": {"viewmodel_fov": "60"}}})
    assert ("viewmodel_fov", "60") in page(load_feed(feed(), data), "donk").viewmodel


def with_pov(code, when, yid="vidold"):
    data = feed()
    data["povs"].append({"youtube_id": yid, "steamid": "765", "title": "donk POV old",
                         "published_at": when, "map": "de_nuke", "event": "", "source": "hltv",
                         "crosshair_code": code, "views": 1})
    return data


def test_player_povs_and_previous_crosshairs():
    from propovcs2site.feed_data import load as load_feed

    donk = page(load_feed(feed()), "donk")
    assert [p.youtube_id for p in donk.povs] == ["vid9", "vid1"]
    assert donk.povs[0].crosshair_code == "CS263KX" and donk.povs[0].map == "de_dust2"
    assert donk.previous_crosshairs == []
    donk = page(load_feed(with_pov("CSold", 100.0)), "donk")
    assert [(code, p.youtube_id) for code, p in donk.previous_crosshairs] == [("CSold", "vidold")]


def test_crosshair_sources():
    from propovcs2site.feed_data import load as load_feed

    donk = page(load_feed(feed()), "donk")
    assert donk.code_source == ("demo", 300.0)  # vid9, the newest POV with a code
    assert donk.commands_source == ("prosettings", 1797000000.0)
    newer = collected(donk={"cybershoke": {"updated": "2027-01-01", "code": "CSx",
                                           "cvars": {"viewmodel_fov": "60"}}})
    donk = page(load_feed(feed(), newer), "donk")
    assert donk.commands_source[0] == "cybershoke" and donk.code_source[0] == "demo"
    m0 = page(load_feed(feed(), collected(m0nesy={"cybershoke": {
        "updated": "2027-01-01", "code": "CSm", "cvars": {}}})), "m0NESY")
    assert m0.crosshair_code == "CSm" and m0.code_source[0] == "cybershoke"


def test_playlist_country_logo_counts():
    from propovcs2site.feed_data import load as load_feed

    data = load_feed(feed())
    donk = page(data, "donk")
    assert donk.playlist == "https://www.youtube.com/playlist?list=PLdonk"
    assert donk.country == "Russia" and donk.team_logo == "spirit.png"
    assert donk.pov_count == 2 and donk.last_pov == 300.0
    assert page(data, "m0NESY").playlist == "" and page(data, "m0NESY").pov_count == 0


def test_teams_grouped():
    from propovcs2site.feed_data import load as load_feed

    data = load_feed(feed())
    assert [t.name for t in data.teams] == ["Falcons", "Spirit"]  # HLTV's ranking
    spirit = data.teams[1]
    assert spirit.logo == "spirit.png" and spirit.pov_count == 2 and spirit.slug == "spirit"
    assert [p.name for p in spirit.players] == ["donk"]
    assert data.daily_pov.youtube_id == "vid9"


def test_socials_only_https():
    from propovcs2site.data import safe_socials
    from propovcs2site.feed_data import load as load_feed

    assert safe_socials({"x": "https://x.com/a", "twitch": "javascript:alert(1)",
                         "kick": "http://k"}) == {"x": "https://x.com/a"}
    data = collected(donk={"prosettings": {"checked_at": 1.0, "settings": {}, "cvars": {}, "gear": {},
                                           "socials": {"x": "javascript:x", "twitch": "https://t.tv/d"}}})
    assert page(load_feed(feed(), data), "donk").socials == {"twitch": "https://t.tv/d"}


def test_current_crosshair_names_win_over_the_old_ones():
    from propovcs2site.data import CROSSHAIR, clean_cvars, preview_cvars

    cvars = {"cl_crosshair_length": "2", "cl_crosshair_thickness": "2", "cl_crosshair_gap": "1",
             "cl_crosshairsize": "100.000", "cl_crosshairthickness": "1", "cl_crosshairgap": "-3",
             "cl_crosshair_screen_height": "960"}
    commands = dict(clean_cvars(cvars, CROSSHAIR))
    assert "cl_crosshairsize" not in commands and "cl_crosshairgap" not in commands
    assert commands["cl_crosshair_length"] == "2"
    view = preview_cvars(cvars)
    assert view["cl_crosshairsize"] == "1" and view["cl_crosshairgap"] == "-2"  # from the pixels
    old_only = {"cl_crosshairsize": "1.5", "cl_crosshairgap": "-3"}
    assert dict(clean_cvars(old_only, CROSSHAIR)) == old_only  # rows with only the old names keep them


def test_small_tiles_zoom_in():
    from propovcs2site.crosshair import crosshair_svg

    small = crosshair_svg({"cl_crosshairsize": "1", "cl_crosshairthickness": "1", "cl_crosshairgap": "-2"}, 30, 12)
    widths = [float(w) for w in __import__("re").findall(r'width="([0-9.]+)" height', small)[1:]]
    assert max(widths) >= 4  # an arm is visible at 30 px


def test_teams_by_hltv_roster_then_by_name_whatever_the_case():
    from propovcs2site.feed_data import load as load_feed

    data = feed()
    data["ranking"] = []
    data["players"].append({"name": "a", "team": "TYLOO", "hltv_team": "", "demand": 1})
    data["players"].append({"name": "b", "team": "tyloo", "hltv_team": "", "demand": 2})
    data["players"].append({"name": "c", "team": "tyloo", "hltv_team": "", "demand": 3})
    teams = {t.name: [p.name for p in t.players] for t in load_feed(data).teams}
    assert teams["tyloo"] == ["c", "b", "a"] and "TYLOO" not in teams  # the most common spelling
    data = feed()
    data["players"].append({"name": "zont1x", "team": "Team Spirit", "hltv_team": "Spirit", "demand": 0})
    spirit = next(t for t in load_feed(data).teams if t.name == "Spirit")
    assert [p.name for p in spirit.players] == ["donk", "zont1x"]  # the roster, not the demo's name
