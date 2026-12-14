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
