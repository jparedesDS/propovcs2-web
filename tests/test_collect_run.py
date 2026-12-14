"""One collector run: which players are read, what is kept, what never breaks."""

NOW = 2_000_000_000.0
DAY = 86400


def player(name, demand, checked_at=0.0, steamid="1"):
    return {"name": name, "steamid": steamid, "steamids": [steamid], "demand": demand,
            "prosettings_url": f"https://prosettings.net/players/{name.lower()}/",
            "prosettings": {"checked_at": checked_at, "settings": {}, "cvars": {}, "gear": {}}}


PAGE = {"settings": {"DPI": "400"}, "cvars": {"cl_crosshair_length": "2"},
        "gear": {"Mouse": "B"}, "socials": {"x": "https://x.com/a"}}


def run(feed, data=None, pages=None, configs=None, views=None, **limits):
    from propovcs2site.collect.run import collect
    from propovcs2site.collect.store import empty

    read = []

    def prosettings_page(url, name):
        read.append(name)
        return (pages or {}).get(name, PAGE)

    def cybershoke_config(name, steamids):
        return (configs or {}).get(name)

    data = collect(feed, data or empty(), NOW, prosettings_page=prosettings_page,
                   cybershoke_config=cybershoke_config, views=lambda ids: views or {}, **limits)
    return data, read


def test_collect_reads_the_most_searched_due_players_first():
    feed = {"players": [player("a", 1), player("b", 3), player("c", 2)], "povs": []}
    data, read = run(feed, max_prosettings=2)
    assert read == ["b", "c"]
    assert data["players"]["b"]["prosettings"]["checked_at"] == NOW
    assert data["players"]["b"]["prosettings"]["socials"] == {"x": "https://x.com/a"}


def test_collect_skips_players_read_recently_here_not_only_on_the_laptop():
    # The laptop's reader never reads the advanced video settings: its read is an old one.
    from propovcs2site.collect.store import empty

    data = empty()
    data["players"]["a"] = {"prosettings": {"checked_at": NOW - DAY, "parser": 2}}
    feed = {"players": [player("a", 3), player("b", 2, checked_at=NOW - DAY), player("c", 1)],
            "povs": []}
    _, read = run(feed, data)
    assert read == ["b", "c"]


def test_collect_keeps_old_data_when_a_source_fails():
    from propovcs2site.collect.store import empty

    data = empty()
    old = {"checked_at": 5.0, "settings": {"DPI": "800"}, "cvars": {}, "gear": {}, "socials": {}}
    data["players"]["a"] = {"prosettings": dict(old)}
    feed = {"players": [player("a", 1)], "povs": []}
    data, read = run(feed, data, pages={"a": None})
    assert read == ["a"] and data["players"]["a"]["prosettings"] == old


def test_collect_records_changes():
    from propovcs2site.collect.store import empty

    data = empty()
    data["players"]["donk"] = {"prosettings": {"checked_at": 5.0, "settings": {"DPI": "800"},
                                               "cvars": {}, "gear": {}, "socials": {}}}
    feed = {"players": [player("donk", 1)], "povs": []}
    data, _ = run(feed, data)
    assert data["changes"] == [{"at": NOW, "name": "donk", "key": "DPI", "old": "800", "new": "400"}]


def test_the_laptops_snapshot_is_the_baseline_of_a_first_read():
    feed = {"players": [player("donk", 1)], "povs": []}
    feed["players"][0]["prosettings"]["settings"] = {"DPI": "800"}
    data, _ = run(feed)
    assert [c["key"] for c in data["changes"]] == ["DPI"]


def test_collect_cybershoke_only_with_matching_steam():
    feed = {"players": [player("ZywOo", 2), player("donk", 1)], "povs": []}
    config = {"code": "CS1", "updated": "2026-12-03", "cvars": {"viewmodel_fov": "68"},
              "steamid": "1"}
    data, _ = run(feed, configs={"ZywOo": config}, max_cybershoke=6)
    assert data["players"]["zywoo"]["cybershoke"]["code"] == "CS1"
    assert data["players"]["zywoo"]["cybershoke"]["checked_at"] == NOW
    assert "cybershoke" not in data["players"]["donk"]  # None: nothing stored


def test_a_new_cybershoke_crosshair_is_a_change():
    from propovcs2site.collect.store import empty

    data = empty()
    data["players"]["zywoo"] = {"cybershoke": {"checked_at": 5.0, "code": "CS0", "cvars": {}}}
    feed = {"players": [player("ZywOo", 1)], "povs": []}
    config = {"code": "CS1", "updated": "2026-12-03", "cvars": {}, "steamid": "1"}
    data, _ = run(feed, data, configs={"ZywOo": config})
    assert [(c["key"], c["old"], c["new"]) for c in data["changes"]] == [("Crosshair", "CS0", "CS1")]


def test_views_replace_only_when_there_are_some():
    from propovcs2site.collect.store import empty

    data = empty()
    data["views"] = {"v1": 3}
    feed = {"players": [], "povs": [{"youtube_id": "v1"}]}
    assert run(feed, data)[0]["views"] == {"v1": 3}
    assert run(feed, data, views={"v1": 9})[0]["views"] == {"v1": 9}


def test_changes_keep_the_newest_three_hundred():
    from propovcs2site.collect.store import empty

    data = empty()
    data["changes"] = [{"at": float(i), "name": "x", "key": "DPI", "old": "1", "new": "2"}
                       for i in range(300)]
    data["players"]["donk"] = {"prosettings": {"checked_at": 5.0, "settings": {"DPI": "800"}}}
    data, _ = run({"players": [player("donk", 1)], "povs": []}, data)
    assert len(data["changes"]) == 300 and data["changes"][0]["at"] == NOW


def test_a_source_that_raises_is_a_failed_try():
    from propovcs2site.collect.run import collect
    from propovcs2site.collect.store import empty

    def boom(*args):
        raise ValueError("parser broke on this page")

    data = empty()
    data["players"]["a"] = {"prosettings": {"checked_at": 5.0, "settings": {"DPI": "800"}}}
    feed = {"players": [player("a", 2), player("b", 1)], "povs": []}
    read = []
    collect(feed, data, NOW, prosettings_page=lambda url, name: read.append(name) or
            (boom() if name == "a" else PAGE), cybershoke_config=boom, views=lambda ids: {})
    assert read == ["a", "b"]  # the run went on
    assert data["players"]["a"]["prosettings"]["settings"] == {"DPI": "800"}
    assert data["players"]["a"]["tried"]["prosettings"] == NOW
    assert data["players"]["b"]["prosettings"]["checked_at"] == NOW


def test_a_thinner_read_is_a_failed_try():
    from propovcs2site.collect.store import empty

    data = empty()
    good = {"checked_at": 5.0, "settings": {"DPI": "800"}, "cvars": {"cl_crosshair_length": "2"},
            "gear": {"Mouse": "A"}, "socials": {}}
    data["players"]["a"] = {"prosettings": dict(good)}
    gear_only = {"settings": {}, "cvars": {}, "gear": {"Mouse": "B"}, "socials": {}}
    data, _ = run({"players": [player("a", 1)], "povs": []}, data, pages={"a": gear_only})
    assert data["players"]["a"]["prosettings"] == good and data["changes"] == []


def test_cybershoke_gets_only_real_steamids():
    from propovcs2site.collect.run import collect
    from propovcs2site.collect.store import empty

    asked = []
    nobody = {**player("x", 1), "steamid": "", "steamids": []}
    collect({"players": [nobody], "povs": []}, empty(), NOW,
            prosettings_page=lambda url, name: None,
            cybershoke_config=lambda name, ids: asked.append(ids), views=lambda ids: {})
    assert asked == []  # no SteamID: nothing to check a page against, not asked


def test_a_read_without_the_advanced_video_settings_is_due_again():
    from propovcs2site.collect.store import empty

    data = empty()
    data["players"]["a"] = {"prosettings": {"checked_at": NOW - DAY, "settings": {"DPI": "400"}}}
    data["players"]["b"] = {"prosettings": {"checked_at": NOW - DAY,
                                            "settings": {"DPI": "400", "V-Sync": "Disabled"},
                                            "parser": 2}}
    feed = {"players": [player("a", 2), player("b", 1)], "povs": []}
    _, read = run(feed, data)
    assert read == ["a"]
