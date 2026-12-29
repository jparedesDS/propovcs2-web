"""What a look at every page found wrong (29/12/2026)."""
import json
import re

from test_feed_data import collected, feed
from test_new_look import build, read


def test_unknown_is_no_value(tmp_path):
    """mazay's page said "zoom_sensitivity_ratio Unknown", ready to copy."""
    data = feed()
    data["players"][0]["prosettings"]["settings"].update({
        "Zoom Sensitivity": "Unknown", "Hz": "unknown", "Resolution": "Unknown",
        "Aspect Ratio": "Unknown", "Scaling Mode": "Unknown", "V-Sync": "Unknown"})
    data["players"][0]["prosettings"]["gear"]["Monitor"] = "Unknown"
    store = collected(donk={"prosettings": {"checked_at": 1.0, "cvars": {}, "gear": {},
                                            "settings": {"V-Sync": "Disabled"}}})
    out = build(tmp_path, data, store)
    page = read(out, "players/donk/index.html")
    assert "nknown" not in page and "nknown" not in read(out, "players/donk/donk.cfg")
    assert "V-Sync<b>Disabled</b>" in page  # known from the other read
    # Only the brightness known: no empty screen drawn (mazay's page).
    del store["players"]["donk"]
    data["players"][0]["prosettings"]["settings"]["Brightness"] = "111%"
    assert 'class="mon"' not in read(build(tmp_path, data, store), "players/donk/index.html")


def test_the_aspect_is_the_resolutions():
    """chelo's page: 1280x960 and 5:4."""
    from propovcs2site.data import video_rows

    def aspect(resolution, said):
        return dict(video_rows({"Resolution": resolution, "Aspect Ratio": said,
                                "Scaling Mode": "Black Bars"}, {}))["aspect"]

    assert aspect("1280x960", "5:4") == "4:3 Black Bars"
    assert aspect("1280x1024", "4:3") == "5:4 Black Bars"
    assert aspect("1920x1080", "16:9") == "16:9 Black Bars"
    assert aspect("1600x1024", "16:10") == "16:10 Black Bars"  # none of them: as said


def test_texture_filtering_is_written_out_and_values_are_in_the_pages_language(tmp_path):
    from propovcs2site import i18n
    from propovcs2site.data import video_rows

    assert dict(video_rows({}, {"setting.r_texturefilteringquality": "5"}))["filtering"] == "Anisotropic 16x"
    assert dict(video_rows({}, {"setting.msaa_samples": "4"}))["msaa"] == "4x"
    assert i18n.value("es", "Disabled") == "Desactivado" and i18n.value("en", "Disabled") == "Disabled"
    assert i18n.value("es", "ZOWIE XL2586X+") == "ZOWIE XL2586X+"
    assert all(len(texts) == len(i18n.LANGS) - 1 and all(texts) for texts in i18n.VALUES.values())
    data = feed()
    data["players"][0]["prosettings"]["settings"].update({
        "V-Sync": "Disabled", "Resolution": "1280x960", "Aspect Ratio": "4:3", "Scaling Mode": "Stretched"})
    out = build(tmp_path, data)
    page = read(out, "es/players/donk/index.html")
    assert "V-Sync<b>Desactivado</b>" in page and "<b>Estirado</b>" in page
    assert "V-Sync<b>Disabled</b>" in read(out, "players/donk/index.html")


def bare(name, **more):
    return {**feed()["players"][0], "name": name, "steamid": "9", "steamids": ["9"], "crosshair": "",
            "playlist_id": "", "prosettings_url": "", "demand": 0.0,
            "prosettings": {"checked_at": 0.0, "settings": {}, "cvars": {}, "gear": {}}, **more}


def test_a_page_promises_only_what_it_has(tmp_path):
    data = feed()
    data["players"] += [bare("empty"), bare("aimer", crosshair="CSh6cDwObZ4jahyG8EJtLvFxpLssOsqXkt4KnrpqoGCySZ")]
    out = build(tmp_path, data)
    empty, aimer, donk = (read(out, f"es/players/{n}/index.html") for n in ("empty", "aimer", "donk"))
    assert "Todavía no hay ajustes de empty" in empty and "partidas completas" not in empty.split("<footer")[0]
    assert "Mira de aimer" in aimer and "sensibilidad" not in re.search(
        r'name="description" content="([^"]*)"', aimer).group(1)
    assert "sus partidas completas" in donk
    # Nothing on it yet: not for the search engines until there is.
    assert 'content="noindex"' in empty and 'content="noindex"' not in aimer + donk
    sitemap = read(out, "sitemap.xml")
    assert "/players/empty/" not in sitemap and "/players/aimer/" in sitemap


def test_the_players_page_is_home(tmp_path):
    """The same page at two addresses, in six languages."""
    out = build(tmp_path)
    assert 'url=/es/"' in read(out, "es/players/index.html")
    assert "propovcs2.com/players/</loc>" not in read(out, "sitemap.xml")


def test_home_can_say_that_nobody_matches_and_sort_by_the_countrys_name(tmp_path):
    page = read(build(tmp_path), "es/index.html")
    assert re.search(r"<p[^>]*data-none[^>]*hidden[^>]*>Ningún jugador", page)
    script = read(build(tmp_path), "assets/site.js")
    assert "country: 'data-country-name'" in script


def test_the_gear_page_counts_the_pros_with_gear(tmp_path):
    data = feed()
    with_gear = sum(bool(p["prosettings"]["gear"]) for p in data["players"])
    data["players"].append(bare("empty"))
    assert f"los {with_gear} pros" in read(build(tmp_path, data), "es/gear/index.html")


def test_a_change_is_between_two_known_values():
    from propovcs2site.collect.changes import diff
    from propovcs2site.feed_data import load

    old = {"settings": {"eDPI": "640.00", "Hz": "Unknown", "DPI": "400"}}
    new = {"settings": {"eDPI": "640", "Hz": "1000", "DPI": "800.00"}}
    assert [(c["key"], c["old"], c["new"]) for c in diff("donk", old, new, 1.0)] == [("DPI", "400", "800")]
    data = feed()
    data["changes"] = [{"at": 5.0, "name": "donk", "key": "eDPI", "old": "640.00", "new": "640"},
                       {"at": 4.0, "name": "donk", "key": "Hz", "old": "Unknown", "new": "1000"},
                       {"at": 3.0, "name": "donk", "key": "eDPI", "old": "1600.00", "new": "1320.00"}]
    assert [(c.old, c.new) for c in load(data).changes] == [("1600", "1320")]


class Answer:
    def __init__(self, status):
        self.status_code = status


def test_videos_not_on_youtube():
    from propovcs2site.collect.youtube import missing

    status = {"ok": 200, "deleted": 404, "private": 403, "no embedding": 401, "busy": 429}

    def get(url, params=None, timeout=None):
        found = params["url"].rsplit("=", 1)[1]
        if found == "down":
            raise OSError("no network")
        return Answer(status[found])

    # None: not known now.
    assert missing([*status, "down"], get=get) == {"ok": False, "deleted": True, "private": True,
                                                   "no embedding": False}


def test_a_video_gone_from_youtube_leaves_the_site_and_comes_back(tmp_path):
    from propovcs2site.collect.run import gone_videos
    from propovcs2site.feed_data import load

    povs = [{"youtube_id": f"v{i}", "published_at": 1000.0 - i} for i in range(40)]
    asked = []

    def check(gone):
        def missing(ids):
            asked.append(ids)
            return {i: i in gone for i in ids}
        return missing

    data = {}
    gone_videos(povs, data, 1e9, check({"v5"}))
    assert data["gone"] == ["v5"] and len(asked[-1]) == 40
    gone_videos(povs, data, 1e9 + 3600, check(set()))  # soon after: the newest ones and the gone ones
    assert data["gone"] == [] and "v5" in asked[-1] and "v0" in asked[-1] and len(asked[-1]) < 20
    gone_videos(povs, data, 1e9 + 90000, check({p["youtube_id"] for p in povs}))
    assert data["gone"] == [] and len(asked[-1]) == 40  # all at once: YouTube's answer, not the videos
    gone_videos(povs, data, 1e9 + 200000, lambda ids: None)
    assert data["gone"] == []

    shown = load(feed())
    first = next(p for p in shown.players if p.povs)
    video = first.povs[0].youtube_id
    now = load(feed(), {"gone": [video]})
    assert now.totals["povs"] == shown.totals["povs"] - 1
    assert all(v.youtube_id != video for p in now.players for v in p.povs)


def test_the_sites_own_check_tells_an_odd_team_name():
    from propovcs2site.check import problems
    from propovcs2site.feed_data import load

    data = feed()
    data["players"][0].update(team="HOTU (loan) Loaned by Insilio", hltv_team="")
    assert any("HOTU (loan)" in p and "Nombre de equipo" in p for p in problems(load(json.loads(json.dumps(data)))))
