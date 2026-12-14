"""The collector's store (data/collected.json) and the settings changes."""


def test_store_round_trip_and_unchanged_bytes(tmp_path):
    from propovcs2site.collect.store import load_store, save_store

    path = tmp_path / "data" / "collected.json"
    assert load_store(path) == {"players": {}, "views": {}, "changes": []}
    data = load_store(path)
    data["players"]["donk"] = {"prosettings": {"checked_at": 1.0, "settings": {"DPI": "800"}}}
    data["views"]["vid1"] = 5
    assert save_store(path, data) is True
    again = load_store(path)
    assert again == data
    assert save_store(path, again) is False  # same bytes: nothing to commit


def test_diff_reports_settings_gear_and_crosshair():
    from propovcs2site.collect.changes import diff

    old = {"settings": {"DPI": "800"}, "gear": {"Mouse": "A"}, "code": "CS1"}
    new = {"settings": {"DPI": "400"}, "gear": {"Mouse": "A"}, "code": "CS2"}
    assert diff("donk", old, new, 9.0) == [
        {"at": 9.0, "name": "donk", "key": "DPI", "old": "800", "new": "400"},
        {"at": 9.0, "name": "donk", "key": "Crosshair", "old": "CS1", "new": "CS2"},
    ]


def test_a_first_read_is_not_a_change():
    from propovcs2site.collect.changes import diff

    assert diff("donk", {"settings": {}, "gear": {}}, {"settings": {"DPI": "400"},
                                                      "gear": {"Mouse": "A"}, "code": "CS2"}, 1.0) == []
