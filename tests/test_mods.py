"""The maps the channel makes for CS2: their page and the notice of the newest (30/12/2026)."""
import hashlib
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
        for mode in ("GRID", "SIX", "MICRO", "REFLEX", "SPIDER", "MOTION", "TRACKING", "SPRAY", "STRAFE", "PEEK",
                     "AWP FLICK", "AWP HOLD"):
            assert f"<b>{mode}</b>" in page
        assert not re.search(r">(mod|lab|soccer|tennis|scoutz)s?_[\w ]+<", page)  # a text with no translation
        assert f'href="/{lang}mods/"' in read(out, lang + "index.html")
    assert "https://propovcs2.com/es/mods/" in read(out, "sitemap.xml")


def test_a_menu_of_pictures_goes_to_each_map_and_back(tmp_path):
    page = read(build(tmp_path), "es/mods/index.html")
    menu = page[page.index('class="maps"'):]
    menu = menu[:menu.index("</nav>")]
    goes = re.findall(r'href="#([\w-]+)"', menu)
    assert goes == ["lab", "soccer", "tennis_cs2", "scoutz"] and menu.count("<img") == 4
    assert menu.count("Gratis") == 4
    assert "Próximamente" not in menu and page.index('class="maps"') < page.index('class="mod"')
    for key in goes + ["maps"]:
        assert page.count(f'id="{key}"') == 1
    back = page[page.index('class="tomaps"') - 20:]
    assert 'href="#maps"' in back[:120] and "hidden" in back[:120]  # shown once the menu is out of sight


def test_the_classics_are_back_and_the_last_button_is_the_authors_workshop(tmp_path):
    out = build(tmp_path)
    for lang, says in (("", "classics"), ("ru/", "Классика"), ("pt-br/", "clássicos"), ("es/", "clásicos"),
                       ("zh-hans/", "经典"), ("zh-hant/", "經典")):
        page = read(out, lang + "mods/index.html")
        title = re.search(r"<h1>(.*?)</h1>", page).group(1)
        assert says in title and "1.6" in title and "Source" in title and "GO" in title
        menu = page[page.index('class="maps"'):]
        last = menu[:menu.index("</nav>")].rsplit("<a ", 1)[1]
        assert 'href="https://steamcommunity.com/id/xhito/myworkshopfiles/?appid=730"' in last
        assert "xhito" not in re.sub(r"<[^>]*>", "", "<a " + last)  # its name is "More mods"
        assert 'id="tennis"' not in page  # only its CS2 version, with a small button to the exact copy
        assert 'class="classic" href="https://steamcommunity.com/sharedfiles/filedetails/?id=3866267780"' in page
        assert page.count("3866267780") == 1 and "he_tennis<b>1.6</b>" in page and "tennis-classic.webp" in page


def test_all_about_a_map_is_in_its_own_box(tmp_path):
    page = read(build(tmp_path), "mods/index.html")
    box = box_of(page, "lab")
    assert "How to play" in box and box.count("<li>") == 3
    assert "<b>GRID</b>" in box and "<b>STRAFE</b>" in box and "lab-awp.webp" in box and "lab-flux.webp" in box


def test_the_labs_box_is_as_short_as_the_others(tmp_path):
    """The modes and the pictures are under a bar that opens them: a <details> right before their section, with no script (owner, 30/12/2026)."""
    box = box_of(read(build(tmp_path), "mods/index.html"), "lab")
    order = [box.index(x) for x in ("steamcommunity", "How to play", "The twelve modes", "</details>\n  <section>", "<b>GRID</b>")]
    assert order == sorted(order)
    assert re.findall(r'<a href="(/assets/mods/[\w.-]+)" target="_blank"><img src="\1"', box[order[-1]:]) == [
        "/assets/mods/lab-awp.webp", "/assets/mods/lab-warmup.webp", "/assets/mods/lab-flux.webp"]


def test_the_menu_calls_the_section_workshop(tmp_path):
    out = build(tmp_path)
    for lang, name in (("", "Workshop"), ("es/", "Workshop"), ("ru/", "Workshop"), ("zh-hans/", "创意工坊")):
        assert f'<a href="/{lang}mods/">{name}</a>' in read(out, lang + "index.html")


def test_the_logo_is_the_name_in_yellow_and_com_outside(tmp_path):
    out = build(tmp_path)
    for lang in ("", "es/", "zh-hant/"):
        assert ('<span class="slab"><span>PRO POV CS2</span></span><span class="com">.com</span></a>'
                in read(out, lang + "index.html"))


def test_a_changed_style_has_a_new_address(tmp_path):
    out = build(tmp_path)
    for name, page in (("site.css", "index.html"), ("site.js", "es/mods/index.html")):
        version = hashlib.sha256(read(out, f"assets/{name}").encode()).hexdigest()[:8]
        assert f'"/assets/{name}?v={version}"' in read(out, page)


def test_a_black_crosshair_has_a_paler_tile():
    from propovcs2site.crosshair import crosshair_dark
    black = {"cl_crosshaircolor": "5", "cl_crosshaircolor_r": "0", "cl_crosshaircolor_g": "0", "cl_crosshaircolor_b": "0",
             "cl_crosshair_drawoutline": "0"}
    assert crosshair_dark(black)
    assert not crosshair_dark(black | {"cl_crosshaircolor_g": "255"})
    light = {"cl_crosshair_drawoutline": "1", "cl_crosshairoutline_r": "0", "cl_crosshairoutline_g": "255",
             "cl_crosshairoutline_b": "255"}
    assert not crosshair_dark(black | light)
    assert crosshair_dark(black | light | {"cl_crosshairoutline_g": "0", "cl_crosshairoutline_b": "0"})


def test_the_privacy_page_says_where_it_is(tmp_path):
    out = build(tmp_path)
    assert '<p class="crumb"><a href="/es/">' in read(out, "es/privacy/index.html")


def box_of(page, key):
    box = page[re.search(rf'<article class="mod[^"]*" id="{key}"', page).start():]
    return box[:box.index("</article>")]


@pytest.mark.parametrize("key, name, workshop, says", [
    ("soccer", "PRO POV SOCCER", "3867986753", "Original mod by OneEyed."),
    ("tennis_cs2", "he_<wbr>tennis_<wbr>cs2", "3866268084", "graphics of CS2"),
    ("scoutz", "scoutzknivez_<wbr>gravity_<wbr>v2", "3866585646", "Original map by Joey.")])
def test_each_map_has_its_own_box_and_button(tmp_path, key, name, workshop, says):
    page = read(build(tmp_path), "mods/index.html")
    box = box_of(page, key)
    assert f"<h2>{name}</h2>" in box and f"/assets/mods/{key}.mp4" in box and says in box
    assert box.count(f"?id={workshop}") == page.count(f"?id={workshop}") == 1
    assert box.count("steamcommunity") == (2 if key == "tennis_cs2" else 1)  # and its 1.6 copy
    assert box.count('<div class="stats"><div><b>') == 1 and "Coming soon" not in box
    assert box.count("<li>") == 2 and "WARM UP" not in box  # WARM UP is the LAB's
    assert "github.com" not in page  # their repos are private: a link would be a 404


def test_a_map_with_no_workshop_id_is_coming_soon(tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "MODS", [*builder.MODS[:-1], replace(builder.MODS[-1], workshop="")])
    page = read(build(tmp_path), "mods/index.html")
    box = box_of(page, "scoutz")
    assert box.count("Coming soon") == 1 and "steamcommunity" not in box and "How to play" not in box
    assert page.count("Coming soon") == 2  # its box and its card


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
    assert 'id="promo"' not in home and "/mods/" not in home
    assert "/mods/" not in read(out, "sitemap.xml")
    # Their addresses still work: the map and its Steam page lead to them.
    assert '<meta name="robots" content="noindex">' in read(out, "es/mods/index.html")
    assert "noindex" not in home


def test_the_notice_is_on_the_pages_people_enter_by(tmp_path):
    out = build(tmp_path)
    for rel in ("index.html", "es/index.html", "players/donk/index.html", "crosshairs/index.html"):
        page = read(out, rel)
        notice = page[page.index('id="promo"'):]
        notice = notice[:notice.index("</aside>")]
        assert "hidden" in notice and WORKSHOP in notice and "mods/" in notice and "data-promo-close" in notice
        # Its clip, quiet, and the box that ends it.
        assert 'data-clip muted loop playsinline preload="none"' in notice and "/assets/mods/lab.mp4" in notice
        assert "data-promo-never" in notice
        # A click on it stops or starts it; the arrow shows when it stands still.
        assert 'class="clip" data-clip-button aria-label="' in notice and 'class="go"' in notice
    assert "No volver a mostrar" in read(out, "es/index.html")
    # Not where the map already is, nor over the privacy page.
    for rel in ("mods/index.html", "privacy/index.html", "404.html"):
        assert 'id="promo"' not in read(out, rel)


def test_ladder_mode_is_gone_and_its_address_goes_to_the_maps(tmp_path):
    """The owner took it out of the map (02/01/2027); the older map still shows propovcs2.com/ladder."""
    out = build(tmp_path)
    for lang in ("", "ru/", "pt-br/", "es/", "zh-hans/", "zh-hant/"):
        assert f"url=/{lang}mods/" in read(out, lang + "ladder/index.html")
    for file in out.rglob("*"):
        if file.suffix in (".html", ".xml", ".js", ".css") and file.parent.name != "ladder":
            text = file.read_text(encoding="utf-8")
            assert "LADDER" not in text and "/ladder" not in text and "ladder." not in text, file
    assert not (out / "assets/ladder").exists()


def test_capitals_lead_to_the_page(tmp_path):
    page = read(build(tmp_path), "404.html")
    assert "location.pathname.toLowerCase()" in page and "to !== location.pathname" in page  # no loop
    assert "workshop" in page  # the menu's name for /mods/
