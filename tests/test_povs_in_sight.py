"""The POVs in sight at once: whoever comes for a crosshair sees them too (29/12/2026)."""
import json
import re

from test_new_look import FIXTURE, build, read


def povs_feed():
    """donk (the crosshair of the day) with two POVs, and five more players with one."""
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    donk = next(p for p in data["players"] if p["name"] == "donk")
    data["daily"] = {"name": "donk", "code": donk["crosshair"], "at": 1.0}
    mine = {"title": "POV", "map": "", "event": "", "source": "faceit", "crosshair_code": "", "views": 3}
    data["povs"] = [{**mine, "youtube_id": "donknew", "steamid": donk["steamid"], "published_at": 900.0},
                    {**mine, "youtube_id": "donkold", "steamid": donk["steamid"], "published_at": 890.0}]
    for n in range(5):
        data["players"].append({**donk, "name": f"p{n}", "steamid": f"9{n}", "steamids": [f"9{n}"]})
        data["povs"] += [{**mine, "youtube_id": f"p{n}new", "steamid": f"9{n}", "published_at": 800.0 - n},
                         {**mine, "youtube_id": f"p{n}old", "steamid": f"9{n}", "published_at": 700.0 - n}]
    return data


def test_home_opens_with_the_days_pov_and_the_latest_ones(tmp_path):
    page = read(build(tmp_path, povs_feed()), "es/index.html")
    top = page[:page.index("data-players")]
    daily = top[top.index('class="daily'):top.index("data-latest")]
    assert "watch?v=donknew" in daily and "vi/donknew/" in daily and "data-copy" in daily
    # Then the newest of four other players, one each, before the list.
    strip = top[top.index("data-latest"):]
    assert re.findall(r"watch\?v=(\w+)", strip) == ["p0new", "p1new", "p2new", "p3new"]
    assert "maxresdefault" not in strip  # one thin line of small pictures: the list is what people come for
    assert 'href="/es/videos/"' in strip and "{n}" not in strip
    assert top.count("data-focus-search") == 1  # the list is further down: a way to its search


def test_no_text_is_written_twice():
    from propovcs2site import i18n

    keys = re.findall(r'^    "([^"]+)": \(', open(i18n.__file__, encoding="utf-8").read(), re.M)
    assert len(keys) == len(set(keys))  # the second one would win in silence


def test_home_without_a_pov_of_the_day_keeps_the_crosshair(tmp_path):
    data = povs_feed()
    data["povs"] = [p for p in data["povs"] if not p["youtube_id"].startswith("donk")]
    page = read(build(tmp_path, data), "index.html")
    daily = page[page.index('class="daily'):page.index("data-latest")]
    assert "data-copy" in daily and "povpic" not in daily
    data["povs"] = []
    assert "data-latest" not in read(build(tmp_path, data), "index.html")


def test_a_players_page_shows_their_latest_pov_at_the_top(tmp_path):
    out = build(tmp_path, povs_feed())
    page = read(out, "players/donk/index.html")
    head = page[page.index('class="phead"'):page.index('class="tabs"')]
    assert re.findall(r"watch\?v=(\w+)", head) == ["donknew"] and "povpic" in head
