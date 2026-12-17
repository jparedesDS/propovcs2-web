"""The site's own check (propovcs2site.check)."""
import json

from test_new_look import FIXTURE, build, read

GOOD = "CSoMd5fj8sX7J4v378j2RxV9YGEBioAdKVVKWhub8j6Gqm"


def load(change=lambda feed: None):
    from propovcs2site.feed_data import load as load_feed

    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    first = {**feed["players"][0], "crosshair": GOOD}
    feed["teams"] = [{"name": "Spirit", "logo": "spirit.png"}]
    feed["povs"] = []
    feed["players"] = [{**first, "name": f"p{i}", "steamid": str(i), "steamids": [str(i)],
                        "team": "Spirit", "hltv_team": "Spirit"} for i in range(5)]
    change(feed)
    return load_feed(feed)


def found(change=lambda feed: None):
    from propovcs2site.check import problems

    return problems(load(change))


def test_nothing_to_say_about_a_good_site():
    assert found() == []


def test_what_was_wrong_on_the_front_page_is_caught():
    def alone(feed):
        feed["players"].append({**feed["players"][0], "name": "sub", "steamid": "9",
                                "steamids": ["9"], "team": "Team Spirit", "hltv_team": ""})

    assert found(alone) == ["El mismo equipo dos veces: Spirit y Team Spirit",
                            "Equipo con solo 1 jugador: Team Spirit", "Equipo sin logo: Team Spirit"]

    def twice(feed):
        feed["players"][1]["steamid"] = "0"

    assert found(twice) == ["El mismo jugador dos veces: p0 y p1"]

    def unread(feed):
        feed["players"][2]["crosshair"] = "CSnew-format"

    assert found(unread) == ["Código de mira que no se sabe leer: p2"]


def test_a_drawing_that_is_not_its_codes_is_caught():
    from propovcs2site.check import problems

    data = load()
    data.players[0].crosshair = [(k, "9" if k == "cl_crosshair_gap" else v)
                                 for k, v in data.players[0].crosshair]
    assert problems(data) == [f"La mira dibujada no es la de su código: {data.players[0].name}"]


def test_the_laptop_reads_them_in_players_json(tmp_path):
    index = json.loads(read(build(tmp_path), "players.json"))
    assert isinstance(index["problems"], list) and index["problems"]  # the fixture's short teams
