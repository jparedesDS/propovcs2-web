"""Following the pros' changes: which prosettings.net pages were edited, the newest
crosshair of all the sources, and every setting that changed (29/12/2026)."""
from propovcs2site.collect.store import empty
from propovcs2site.crosshair import at_height, decode, look, newest
from test_collect_run import DAY, NOW, PAGE, player, run
from test_feed_data import collected, feed, page

# molodoy's, really: the demo of 24/12/2026 (played at 960 high) and cybershoke.net's
# two days later, which always writes 1080.
DEMO = "CSh6cDwObZ4jahyG8EJtLvFxpLssOsqXkt4KnrpqoGCySZ"
SHOKE = "CSO8mFF38nOjzaqekXrxXNtKRROrE9AtUtR4ODtEs4ZvGF"
OTHER = "CSoNqZQYnLQy2EsHW4PSpHm57ODDjptTOJTe8svX4bDVWM"  # donk's on cybershoke.net, 27/12/2026: with a dot


def test_cybershokes_code_at_the_players_height_is_the_demos():
    assert decode(SHOKE)["cl_crosshair_screen_height"] == "1080"
    assert SHOKE != DEMO and at_height(SHOKE, "960") == DEMO
    assert at_height("CSx", "960") == "CSx" and at_height(DEMO, "") == DEMO
    assert look(SHOKE) == look(DEMO) != look(OTHER)
    assert look("CSx") == "CSx"  # unreadable: only the very same code is the same


def test_the_newest_crosshair_is_shown_whatever_its_source():
    fixed = at_height(OTHER, "960")
    assert newest((DEMO, 100.0), (OTHER, 200.0)) == (fixed, "cybershoke", 200.0)
    assert newest((DEMO, 300.0), (OTHER, 200.0)) == (DEMO, "demo", 300.0)
    assert newest((DEMO, 100.0), (SHOKE, 200.0)) == (DEMO, "demo", 100.0)  # the same one
    assert newest((DEMO, 100.0), ("CSx", 200.0)) == (DEMO, "demo", 100.0)  # unreadable
    assert newest(("", 0.0), (OTHER, 200.0)) == (OTHER, "cybershoke", 200.0)
    assert newest(("", 0.0), ("", 0.0)) == ("", "", 0.0)


def test_the_page_shows_a_newer_cybershoke_crosshair():
    from propovcs2site.feed_data import load

    data = feed()
    next(p for p in data["players"] if p["name"] == "donk").update(crosshair=DEMO, crosshair_at=5.0)
    store = collected(donk={"cybershoke": {"updated": "2026-12-27", "code": OTHER, "cvars": {}}})
    donk = page(load(data, store), "donk")
    assert donk.crosshair_code == at_height(OTHER, "960") and donk.code_source[0] == "cybershoke"
    assert dict(donk.crosshair)["cl_crosshairdot"] == "1"


def test_a_newer_laptop_read_keeps_the_advanced_video_settings():
    from propovcs2site.feed_data import load

    store = collected(donk={"prosettings": {"checked_at": 1.0, "cvars": {}, "gear": {}, "settings": {
        "V-Sync": "Disabled", "DPI": "1600"}}})
    donk = page(load(feed(), store), "donk")
    assert donk.mouse["DPI"] == "800" and ("vsync", "Disabled") in donk.video


def crosshair(entry, code, at):
    return {**entry, "crosshair": code, "crosshair_at": at}


def test_a_new_crosshair_is_a_change_from_any_source():
    first = {"players": [crosshair(player("donk", 1), DEMO, 100.0)], "povs": []}
    data, _ = run(first)
    assert data["changes"] == []  # the first one seen
    again, _ = run({"players": [crosshair(player("donk", 1), SHOKE, 150.0)], "povs": []}, data)
    assert again["changes"] == []  # the same crosshair at another height
    data, _ = run({"players": [crosshair(player("donk", 1), OTHER, 200.0)], "povs": []}, again)
    assert data["changes"] == [{"at": 200.0, "name": "donk", "key": "Crosshair",
                                "old": SHOKE, "new": OTHER}]
    data, _ = run({"players": [crosshair(player("donk", 1), OTHER, 200.0)], "povs": []}, data)
    assert len(data["changes"]) == 1  # once


def test_a_cybershoke_config_newer_than_the_demo_is_a_change():
    entry = crosshair(player("donk", 1), DEMO, 100.0)
    config = {"code": OTHER, "updated": "2026-12-27", "cvars": {}, "steamid": "1"}
    data, _ = run({"players": [entry], "povs": []}, configs={"donk": config})
    (change,) = data["changes"]
    assert (change["old"], change["new"]) == (DEMO, at_height(OTHER, "960"))


# --- which pages are read --------------------------------------------------------

def read_with(modified, *players, since=0.0):
    data = empty()
    for name, checked in players:
        data["players"][name] = {"prosettings": {"checked_at": checked, "parser": 2,
                                                 "settings": {"DPI": "800"}},
                                 "tried": {"prosettings": checked}}
    data["sitemap"] = since
    asked = []

    def pages(at):
        asked.append(at)
        return {f"https://prosettings.net/players/{n}": t for n, t in modified.items()}, NOW - 5

    found = {"players": [player(name, 9 - i) for i, (name, _) in enumerate(players)], "povs": []}
    data, read = run(found, data, modified=pages)
    return data, read, asked


def test_only_the_pages_edited_since_their_last_read_are_read():
    data, read, asked = read_with({"a": NOW - 9000, "b": NOW - 9 * DAY},
                                  ("a", NOW - DAY / 2), ("b", NOW - 8 * DAY), since=7.0)
    assert read == ["a"]  # b: older than a week, but not edited since
    assert asked == [7.0] and data["sitemap"] == NOW - 5


def test_an_edit_not_read_yet_waits_for_the_next_run():
    data, read, _ = read_with({"a": NOW - 9000, "b": NOW - 9000}, ("a", 9.0), ("b", 9.0))
    assert read == ["a", "b"]
    data["players"]["b"]["prosettings"]["checked_at"] = data["players"]["b"]["tried"]["prosettings"] = 9.0
    found = {"players": [player("a", 2), player("b", 1)], "povs": []}
    _, read = run(found, data, modified=lambda at: ({}, at))
    assert read == ["b"]  # known from the last run


def test_a_page_read_just_after_an_edit_is_read_again():
    # The site may still have served the old page (its cache).
    _, read, _ = read_with({"a": NOW - 3 * 3600, "b": NOW - 9 * 3600},
                           ("a", NOW - 2.9 * 3600), ("b", NOW - 3600))
    assert read == ["a"]


def test_without_the_sitemap_pages_are_read_weekly_as_before():
    def broken(at):
        raise OSError("down")

    data = empty()
    for name, checked in (("a", NOW - 8 * DAY), ("b", NOW - DAY)):
        data["players"][name] = {"prosettings": {"checked_at": checked, "parser": 2}}
    data, read = run({"players": [player("a", 2), player("b", 1)], "povs": []}, data, modified=broken)
    assert read == ["a"]


def test_the_sitemap_gives_the_players_pages_edited_since():
    from propovcs2site.collect.prosettings import BASE_URL, Client
    from test_collect_prosettings import Response, robots

    def urls(*items):
        return "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in items)

    pages = {
        f"{BASE_URL}/robots.txt": robots(),
        f"{BASE_URL}/sitemap_index.xml": urls(
            (f"{BASE_URL}/post-sitemap.xml", "2026-12-29T09:00:00+00:00"),
            (f"{BASE_URL}/player-sitemap.xml", "2026-12-01T00:00:00+00:00"),
            (f"{BASE_URL}/player-sitemap2.xml", "2026-12-29T08:00:00+00:00")),
        f"{BASE_URL}/player-sitemap2.xml": urls(
            (f"{BASE_URL}/players/donk/", "2026-12-29T08:00:00+00:00")),
    }
    asked = []

    def get(url, **kwargs):
        asked.append(url)
        return Response(200, pages[url]) if url in pages else Response(500)

    client = Client(get=get, sleep=lambda s: None)
    since = 1798000000.0  # 23/12/2026
    found, newest_at = client.modified(since)
    assert found == {f"{BASE_URL}/players/donk": 1798531200.0} and newest_at == 1798531200.0
    assert f"{BASE_URL}/player-sitemap.xml" not in asked  # nothing new in it
    # One that cannot be read: asked for again next time.
    found, newest_at = client.modified(0.0)
    assert f"{BASE_URL}/players/donk" in found and newest_at == 0.0


def test_cybershoke_reads_who_has_a_config_daily_and_the_rest_weekly():
    data = empty()
    config = {"code": "CS1", "updated": "2026-12-03", "cvars": {}, "checked_at": NOW - DAY}
    data["players"] = {
        "none": {"tried": {"cybershoke": NOW - 2 * DAY}},
        "has": {"cybershoke": dict(config), "tried": {"cybershoke": NOW - DAY}},
        "today": {"cybershoke": dict(config), "tried": {"cybershoke": NOW - 3600}},
        "old": {"tried": {"cybershoke": NOW - 8 * DAY}}}
    feed_ = {"players": [player(n, 9 - i) for i, n in enumerate(
        ("none", "today", "old", "new", "has"))], "povs": []}
    asked = []
    from propovcs2site.collect.run import collect

    collect(feed_, data, NOW, prosettings_page=lambda url, name: PAGE,
            cybershoke_config=lambda name, ids: asked.append(name), views=lambda ids: {})
    assert asked == ["has", "new", "old"]


# --- what counts as a change -------------------------------------------------------

def test_every_setting_is_followed():
    from propovcs2site.collect.changes import diff, shown

    old = {"settings": {"V-Sync": "Disabled", "Hz": "1000"}, "cvars": {
        "viewmodel_fov": "60", "viewmodel_offset_x": "2.50", "cl_radar_scale": "0.4",
        "setting.videocfg_shadow_quality": "0", "cl_crosshair_length": "1"}}
    new = {"settings": {"V-Sync": "Enabled", "Hz": "4000"}, "cvars": {
        "viewmodel_fov": "68", "viewmodel_offset_x": "2.5", "cl_radar_scale": "0.7",
        "setting.videocfg_shadow_quality": "2", "cl_crosshair_length": "2",
        "viewmodel_offset_y": "0"}}
    found = {c["key"]: (c["old"], c["new"]) for c in 
        diff("donk", old, new, 1.0) + shown("donk", old["cvars"], new["cvars"], 1.0)}
    assert found.pop("Hz") == ("1000", "4000") and found.pop("vsync") == ("Disabled", "Enabled")
    assert found.pop("viewmodel") == ("fov 60", "fov 68")  # 2.50 is 2.5; y: a first read
    assert found.pop("hud") == ("radar_scale 0.4", "radar_scale 0.7")
    (shadows,) = found.values()  # the crosshair: by its code only
    assert shadows == ("Low", "High")


def test_changes_are_kept_newest_first():
    data = empty()
    data["changes"] = [{"at": NOW - 5, "name": "x", "key": "DPI", "old": "1", "new": "2"}]
    entry = crosshair(player("donk", 1), DEMO, 100.0)
    config = {"code": OTHER, "updated": "2026-12-27", "cvars": {}, "steamid": "1"}
    data, _ = run({"players": [entry], "povs": []}, data, configs={"donk": config})
    assert [c["name"] for c in data["changes"]] == ["x", "donk"]


def test_a_crosshair_change_is_drawn_and_home_shows_different_players(tmp_path):
    from test_new_look import build, read

    store = empty()
    store["changes"] = [
        {"at": 90.0, "name": "donk", "key": "Crosshair", "old": DEMO, "new": OTHER},
        {"at": 80.0, "name": "donk", "key": "viewmodel", "old": "fov 60", "new": "fov 68"},
        {"at": 70.0, "name": "m0NESY", "key": "vsync", "old": "Disabled", "new": "Enabled"}]
    out = build(tmp_path, collected=store)
    home = read(out, "index.html")
    cards = home[home.index('class="chs"'):home.index('class="cta"')]
    assert cards.count("<svg") == 2 and OTHER not in cards  # drawn, not 46 letters
    assert cards.count('class="ch"') == 3 and "V-Sync" in cards  # donk, m0NESY and ghost, once each
    donk = read(out, "players/donk/index.html")
    listed = donk[donk.index('class="changes"'):]
    listed = listed[:listed.index("</ul>")]
    assert listed.count("<svg") == 2 and "fov 60" in listed


def test_the_viewmodel_followed_is_the_one_shown():
    """29/12/2026: prosettings.net published the y 1 donk had just left, the day his
    own config (cybershoke.net) went back to 0: one change, not two opposite ones."""
    from datetime import UTC, datetime

    today = datetime.fromtimestamp(NOW, UTC).strftime("%Y-%m-%d")
    data = empty()
    data["players"]["donk"] = {
        "prosettings": {"checked_at": NOW - 8 * DAY, "parser": 2, "settings": {"DPI": "800"},
                        "cvars": {"viewmodel_offset_y": "0"}},
        "cybershoke": {"checked_at": NOW - DAY, "code": "", "cvars": {"viewmodel_offset_y": "1"},
                       "updated": datetime.fromtimestamp(NOW - 2 * DAY, UTC).strftime("%Y-%m-%d")}}
    published = {"settings": {"DPI": "800"}, "cvars": {"viewmodel_offset_y": "1"}, "gear": {},
                 "socials": {}}
    config = {"code": "", "updated": today, "cvars": {"viewmodel_offset_y": "0"}, "steamid": "1"}
    data, read = run({"players": [player("donk", 1)], "povs": []}, data,
                     pages={"donk": published}, configs={"donk": config})
    assert read == ["donk"]
    assert [(c["key"], c["old"], c["new"]) for c in data["changes"]] == [
        ("viewmodel", "offset_y 1", "offset_y 0")]
