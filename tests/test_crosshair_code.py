"""CS2's crosshair codes ("CS" and 44 characters) read and drawn (17/12/2026: the
drawing came from prosettings.net and the code from the last demo, so they differed)."""
import json
from pathlib import Path

from propovcs2site.crosshair import crosshair_svg, decode
from propovcs2site.data import preview_cvars

HEAVYGOD = "CSmvCoRjzt9i8m9x72zRBjhLtjOpHd4uMBRetab6kzJrKZ"
ELIGE = "CSoMd5fj8sX7J4v378j2RxV9YGEBioAdKVVKWhub8j6Gqm"
JORKO = "CSkDkEsnCOuodbOGsw5zfoZkp3NOixEOUuDCWMoNz79hkX"
BELCHONOKK = "CSDRPhrEG49ifvT2XUD94rcMOTY39xAGxMqC7uQMZieWpJ"
FROZEN = "CS5dwv3qxPbofjno2CC4pdLYvVwC7inTLXDSuCmAK7ksbW"
FIXTURE = Path(__file__).parent / "fixtures" / "feed.json"


def test_decode_gives_the_codes_commands():
    """The same values cybershoke.net shows next to each code."""
    elige = decode(ELIGE)
    assert {k.removeprefix("cl_crosshair"): v for k, v in elige.items()} == {
        "_screen_height": "1080", "style": "4", "dot": "0", "_drawoutline": "1",
        "_thickness": "1", "_gap": "0", "_length": "3",
        "color": "5", "color_r": "0", "color_g": "0", "color_b": "0", "color_a": "255",
        "outline_r": "0", "outline_g": "255", "outline_b": "255", "outline_a": "255",
        "_dynamic_spread_limit": "255", "_dynamic_splitdist": "4",
        "_dynamic_splitalpha_innermod": "0", "_dynamic_splitalpha_outermod": "1",
        "_dynamic_maxdist_splitratio": "1"}
    jorko = decode(JORKO)
    assert (jorko["cl_crosshair_gap"], jorko["cl_crosshairdot"]) == ("-5", "1")
    split = decode(BELCHONOKK)
    assert [split[f"cl_crosshair_dynamic_{k}"] for k in (
        "splitdist", "splitalpha_innermod", "splitalpha_outermod", "maxdist_splitratio")] == [
        "6", "1", "0.45", "0.3"]
    assert decode(HEAVYGOD)["cl_crosshair_dynamic_splitalpha_outermod"] == "0.3"


def test_decode_never_guesses():
    for bad in ("", "CS263KX", "CSGO-abcde-abcde-abcde-abcde-abcde", ELIGE[:-1], ELIGE + "A",
                ELIGE[:-1] + "n", ELIGE.replace("o", "0"), "CS" + "9" * 44):
        assert decode(bad) == {}, bad


def svg(code):
    return crosshair_svg(preview_cvars(decode(code)), 96, 48)  # 2 units per game pixel at 960


def test_the_outline_has_its_colour_and_goes_outside():
    drawn = svg(ELIGE)
    assert drawn.count('fill="#00ffff"') == 4 and drawn.count('fill="#000000"') == 4
    assert drawn.rindex('#00ffff') < drawn.index('#000000')  # under every arm
    assert svg(HEAVYGOD).count("<rect") == 4  # no outline


def test_an_outline_of_two_is_only_above_and_left():
    import re

    rects = [[float(v) for v in r] for r in re.findall(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', svg(FROZEN))]
    edges, arms = rects[:4], rects[4:]
    for (x, y, w, h), (ax, ay, aw, ah) in zip(edges, arms):
        assert x < ax and y < ay
        assert abs((x + w) - (ax + aw)) < 0.02 and abs((y + h) - (ay + ah)) < 0.02


def _player(**entry):
    from propovcs2site.feed_data import load

    feed = json.loads(FIXTURE.read_text(encoding="utf-8"))
    donk = next(p for p in feed["players"] if p["name"] == "donk")
    donk.update(entry)
    return next(p for p in load(feed).players if p.name == "donk")


def test_a_player_is_drawn_from_their_code():
    donk = _player(crosshair=ELIGE, crosshair_at=900.0)
    # The newest demo's, not the last POV's (which goes with the previous ones).
    assert donk.crosshair_code == ELIGE and donk.code_source == ("demo", 900.0)
    assert [code for code, _ in donk.previous_crosshairs] == ["CS263KX"]
    shown = dict(donk.crosshair)
    assert shown["cl_crosshair_length"] == "3" and shown["cl_crosshairoutline_g"] == "255"
    assert donk.crosshair_view == {**preview_cvars(decode(ELIGE)), **{
        k: v for k, v in donk.crosshair_view.items() if k == "cl_crosshair_recoil"}}
    assert donk.crosshair_from_code
    # A code that cannot be read: the commands are drawn, as before.
    assert not _player().crosshair_from_code and _player().crosshair
