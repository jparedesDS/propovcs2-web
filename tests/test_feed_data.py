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
