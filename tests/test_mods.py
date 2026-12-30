"""The maps the channel makes for CS2: their page and the notice of the newest (30/12/2026)."""
import re
from dataclasses import replace

import pytest
from test_new_look import build, read

from propovcs2site import build as builder

WORKSHOP = "https://steamcommunity.com/sharedfiles/filedetails/?id=3866184653"


@pytest.fixture(autouse=True)
def maps_out(monkeypatch):
    """The pages as they are once Steam has approved the map."""
    monkeypatch.setattr(builder, "MODS", [replace(builder.MODS[0], waiting=False), *builder.MODS[1:]])


def test_the_cookies_question_is_one_short_line():
    from propovcs2site import i18n

    assert max(len(text) for text in i18n.TEXTS["consent_text"]) <= 52


def test_the_mods_page_in_every_language(tmp_path):
    out = build(tmp_path)
    for lang in ("", "ru/", "pt-br/", "es/", "zh-hans/", "zh-hant/"):
        page = read(out, lang + "mods/index.html")
        assert page.count(f'href="{WORKSHOP}"') == 1 and "PROPOVCS2 LAB" in page and "AIMLAB" not in page
        for mode in ("GRID", "SIX", "MICRO", "REFLEX", "MOTION", "TRACKING", "SPRAY", "STRAFE"):
            assert f"<b>{mode}</b>" in page
        assert not re.search(r">(mod|lab|tennis|twins|scoutz)s?_\w+<", page)  # a text with no translation
        assert f'href="/{lang}mods/"' in read(out, lang + "index.html")
    assert "https://propovcs2.com/es/mods/" in read(out, "sitemap.xml")


def test_a_menu_of_pictures_goes_to_each_map_and_back(tmp_path):
    page = read(build(tmp_path), "es/mods/index.html")
    menu = page[page.index('class="maps"'):]
    menu = menu[:menu.index("</nav>")]
    goes = re.findall(r'href="#([\w-]+)"', menu)
    assert goes == ["lab", "tennis", "scoutz"] and menu.count("<img") == 3
    assert menu.count("Gratis") == 3 and menu.count("Gratis · 2 mapas") == menu.count("2 mapas") == 1
    assert "Próximamente" not in menu and page.index('class="maps"') < page.index('class="mod"')
    for key in goes + ["maps", "tennis_cs2"]:
        assert page.count(f'id="{key}"') == 1
    back = page[page.index('class="tomaps"') - 20:]
    assert 'href="#maps"' in back[:120] and "hidden" in back[:120]  # shown once the menu is out of sight


def test_all_about_a_map_is_in_its_own_box(tmp_path):
    page = read(build(tmp_path), "mods/index.html")
    box = page[page.index('<article class="mod"'):]
    box = box[:box.index("</article>")]
    assert "How to play" in box and box.count("<li>") == 3
    assert "<b>GRID</b>" in box and "<b>STRAFE</b>" in box and "lab-ladder.webp" in box and "lab-lives.webp" in box
    assert "<h3>LADDER MODE" in box and 'href="/ladder/"' in box


def test_a_box_is_short(tmp_path):
    """Each box fits on a screen (owner, 30/12/2026): the pictures are small, under the clip, and
    open in full; the steps are beside it; a pair's clips are beside the comparison."""
    page = read(build(tmp_path), "mods/index.html")
    beside = page[page.index('<div class="pic">'):page.index('<div class="about">')]
    assert re.findall(r'<a href="(/assets/mods/[\w.-]+)" target="_blank"><img src="\1"', beside) == [
        "/assets/mods/lab-ladder.webp", "/assets/mods/lab-lives.webp", "/assets/mods/lab-guns.webp"]
    about = page[page.index('<div class="about">'):page.index("<section")]
    assert "How to play" in about and about.count("<li>") == 3
    assert page.count('data-compare') == 1 and 'class="pair"' not in page


def test_the_two_tennis_maps_share_a_box_with_a_button_each(tmp_path):
    page = read(build(tmp_path), "mods/index.html")
    box = page[page.index('class="twins"'):]
    box = box[:box.index("</section>")]
    assert "<h3>he_<wbr>tennis</h3>" in box and "<h3>he_<wbr>tennis_<wbr>cs2</h3>" in box
    assert box.count("?id=3866267780") == box.count("?id=3866268084") == 1 and "Coming soon" not in box
    assert 'type="range"' in box and "tennis.webp" in box and "tennis_cs2.webp" in box  # drag to compare
    assert "github.com" not in page  # their repos are private: a link would be a 404


def test_a_map_with_no_workshop_id_is_coming_soon(tmp_path, monkeypatch):
    tennis = builder.TWINS[0]
    one, two = tennis.maps
    monkeypatch.setattr(builder, "TWINS", [replace(tennis, maps=(one, replace(two, workshop="")))])
    page = read(build(tmp_path), "mods/index.html")
    assert "3866268084" not in page and page.count("Coming soon") == 1  # its box; the other is out


def test_a_pair_whose_second_map_is_not_ready_shows_the_first_alone(tmp_path):
    page = read(build(tmp_path), "mods/index.html")
    assert "scoutz_cs2" not in page and "gravity_<wbr>v2_<wbr>cs2" not in page and "scoutz-both" not in page
    box = page[page.index('<article class="mod" id="scoutz"'):]
    box = box[:box.index("</article>")]
    assert "<h2>scoutzknivez_<wbr>gravity_<wbr>v2</h2>" in box and "scoutz.mp4" in box and "<b>x10</b>" in box
    assert "Original map by Joey." in box and "Coming soon" not in box and box.count("?id=3866585646") == 1
    assert box.count("<li>") == 2 and "WARM UP" not in box and "both maps" not in box  # WARM UP is the LAB's


def test_the_pair_comes_back_when_its_second_map_is_ready(tmp_path, monkeypatch):
    tennis, scoutz = builder.TWINS
    one, two = scoutz.maps
    monkeypatch.setattr(builder, "TWINS", [tennis, replace(scoutz, maps=(one, replace(two, hidden=False)))])
    page = read(build(tmp_path), "mods/index.html")
    box = page[page.index('<section class="twins" id="scoutz"'):]
    box = box[:box.index("</section>")]
    assert "Original map by Joey." in box and box.count("Coming soon") == 1 and box.count("steamcommunity") == 1
    assert "scoutz.webp" in box and "scoutz_cs2.webp" in box and "<b>x10</b>" in box


def test_every_file_the_mods_use_is_published(tmp_path):
    out = build(tmp_path)
    used = set(re.findall(r'/assets/mods/[\w.-]+', read(out, "mods/index.html") + read(out, "index.html")))
    assert len(used) >= 6
    for path in used:
        assert (out / path.lstrip("/")).is_file(), path


def test_the_maps_pages_are_hidden_while_steam_reviews_the_map(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "MODS", [replace(builder.MODS[0], waiting=True)])
    out = build(tmp_path)
    home = read(out, "es/index.html")
    assert 'id="promo"' not in home and "/mods/" not in home and "/ladder/" not in home
    assert "/mods/" not in read(out, "sitemap.xml") and "/ladder/" not in read(out, "sitemap.xml")
    # Their addresses still work: the map and its Steam page lead to them.
    for rel in ("es/mods/index.html", "es/ladder/index.html"):
        assert '<meta name="robots" content="noindex">' in read(out, rel)
    assert "noindex" not in home


def test_the_notice_is_on_the_pages_people_enter_by(tmp_path):
    out = build(tmp_path)
    for rel in ("index.html", "es/index.html", "players/donk/index.html", "crosshairs/index.html"):
        page = read(out, rel)
        notice = page[page.index('id="promo"'):]
        notice = notice[:notice.index("</aside>")]
        assert "hidden" in notice and WORKSHOP in notice and "mods/" in notice and "data-promo-close" in notice
    # Not where the map already is, nor over the privacy page.
    for rel in ("mods/index.html", "privacy/index.html", "404.html"):
        assert 'id="promo"' not in read(out, rel)
