"""Copied from cs2pov's tests/test_site_ideas.py (14/12/2026): the generator's own tests."""
import json
import re
from datetime import UTC, datetime
from test_site import built, sample_site


def test_numbers_lose_their_empty_decimals():
    from propovcs2site.data import tidy

    assert tidy("800.00") == "800" and tidy("1.00") == "1" and tidy("1000.0") == "1000"
    assert tidy("1.250") == "1.25" and tidy("0.85") == "0.85" and tidy("-2.50") == "-2.5"
    assert tidy("400") == "400" and tidy("Logitech 1.0") == "Logitech 1.0" and tidy("") == ""


def compare_data(page: str) -> list[dict]:
    found = re.search(r'<script type="application/json" id="compare-data">(.*?)</script>',
                      page, re.S)
    return json.loads(found.group(1))


def test_gear_counts_the_pros_by_product_the_most_used_first():
    from propovcs2site.build import gear_summary
    from propovcs2site.data import PlayerPage

    players = [PlayerPage(slug=f"p{i}", name=f"p{i}", team="", demand=10.0 - i,
                          gear={"Mouse": mouse, **({"Monitor": "XL2566X+"} if i < 2 else {})})
               for i, mouse in enumerate(["Viper V3 Pro", "Superlight 2", "Viper V3 Pro",
                                          "Viper V3 Pro"])]
    found = dict(gear_summary(players))
    mice = found["Mouse"]
    assert [(g["product"], g["n"], g["pct"]) for g in mice] == [
        ("Viper V3 Pro", 3, 75), ("Superlight 2", 1, 25)]
    assert [p.slug for p in mice[0]["players"]] == ["p0", "p2", "p3"]  # most searched first
    assert [(g["product"], g["n"], g["pct"]) for g in found["Monitor"]] == [("XL2566X+", 2, 100)]
    assert "Keyboard" not in found  # no one listed one


def test_the_gear_page_links_amazon_and_the_players(tmp_path):
    out, _ = built(tmp_path, amazon_tag="tag-20")
    for lang in ("", "ru/", "pt-br/", "es/", "zh-hans/", "zh-hant/"):
        assert (out / lang / "gear" / "index.html").is_file(), lang
    page = (out / "gear" / "index.html").read_text(encoding="utf-8")
    assert "https://www.amazon.com/s?k=ZOWIE+x+donk&amp;tag=tag-20" in page
    assert 'href="/players/donk/"' in page
    assert 'href="/gear/"' in (out / "index.html").read_text(encoding="utf-8")  # the menu
    assert "https://propovcs2.com/gear/" in (out / "sitemap.xml").read_text(encoding="utf-8")


def test_the_new_texts_exist_in_every_language():
    from propovcs2site.i18n import TEXTS

    for key in ("nav_compare", "title_compare", "desc_compare", "compare_with", "compare_pick",
                "nav_gear", "title_gear", "desc_gear", "used_by", "and_more"):
        assert len(TEXTS[key]) == 6 and all(TEXTS[key]), key


def test_the_same_model_in_other_colours_counts_once():
    from propovcs2site.build import gear_model, gear_summary
    from propovcs2site.data import PlayerPage

    assert gear_model("Logitech G Pro X Superlight 2 Magenta") == "Logitech G Pro X Superlight 2"
    assert gear_model("Razer Viper V4 Pro Black") == "Razer Viper V4 Pro"
    assert gear_model("ZOWIE EC2-DW Black") == "ZOWIE EC2-DW"
    assert gear_model("SteelSeries QcK Heavy") == "SteelSeries QcK Heavy"
    assert gear_model("Black") == "Black"  # never nothing left
    players = [PlayerPage(slug=f"p{i}", name=f"p{i}", team="", demand=1.0, gear={"Mouse": m})
               for i, m in enumerate(["Superlight 2 Black", "Superlight 2 White", "EC2 Black"])]
    mice = dict(gear_summary(players))["Mouse"]
    assert [(g["product"], g["n"]) for g in mice] == [("Superlight 2", 2), ("EC2", 1)]
