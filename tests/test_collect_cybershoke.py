"""cybershoke.net's config tab: the player's real in-game config."""
from pathlib import Path

FIXTURE = (Path(__file__).parent / "fixtures" / "cybershoke_config.html").read_text(encoding="utf-8")
ZYWOO = "76561198113666193"


def test_parse_config_reads_code_date_and_cvars():
    from propovcs2site.collect.cybershoke import parse_config

    found = parse_config(FIXTURE)
    assert found["code"].startswith("CSSBxdLwAPs")
    assert found["updated"] == "2026-12-03"
    assert found["cvars"]["viewmodel_fov"] == "68" and found["cvars"]["sensitivity"] == "2"
    assert found["cvars"]["cl_crosshair_length"] == "2"
    assert "cl_showfps" not in found["cvars"]  # only crosshair, viewmodel, mouse, HUD, radar
    assert found["steamid"] == ZYWOO


def test_cybershoke_rejects_another_players_page():
    from propovcs2site.collect.cybershoke import fetch_config

    assert fetch_config("ZywOo", ["765"], render=lambda url, **kw: FIXTURE) is None
    assert fetch_config("ZywOo", [ZYWOO], render=lambda url, **kw: FIXTURE)["steamid"] == ZYWOO


def test_cybershoke_page_without_config_is_none():
    from propovcs2site.collect.cybershoke import fetch_config, parse_config

    assert parse_config("<html><body><p>Perfil</p></body></html>") is None

    def broken(url, **kw):
        raise RuntimeError("timeout")

    assert fetch_config("ZywOo", [ZYWOO], render=broken) is None


def test_config_url_is_the_robots_allowed_path():
    from propovcs2site.collect.cybershoke import config_url

    assert config_url("ZywOo") == "https://cybershoke.net/id/ZywOo/config"
    assert config_url("m0NESY") == "https://cybershoke.net/id/m0NESY/config"


def test_fetch_config_waits_for_the_code_to_show():
    from propovcs2site.collect.cybershoke import WAIT_FOR, fetch_config

    asked = []

    def render(url, wait_for=None):
        asked.append(wait_for)
        return FIXTURE

    fetch_config("ZywOo", [ZYWOO], render=render)
    assert asked == [WAIT_FOR] and WAIT_FOR.startswith("CS[")


def test_a_page_without_steam_is_never_accepted():
    from propovcs2site.collect.cybershoke import fetch_config

    no_steam = FIXTURE.replace("steamcommunity.com/profiles/76561198113666193", "example.com/x")
    assert fetch_config("ZywOo", ["", ZYWOO], render=lambda url, **kw: no_steam) is None
