"""propovcs2.com/ladder/: the page of LADDER MODE's scores (30/12/2026). The service that keeps
them is in ladder/, with its own tests (node --test)."""
import json
import re
from dataclasses import replace

import pytest
from test_new_look import build, read

from propovcs2site import build as builder

LANGS = ("", "ru/", "pt-br/", "es/", "zh-hans/", "zh-hant/")


@pytest.fixture(autouse=True)
def maps_out(monkeypatch):
    """The pages as they are once Steam has approved the map."""
    monkeypatch.setattr(builder, "MODS", [replace(builder.MODS[0], waiting=False), *builder.MODS[1:]])


def test_the_page_in_every_language(tmp_path):
    out = build(tmp_path)
    for lang in LANGS:
        page = read(out, lang + "ladder/index.html")
        assert page.count("hreflang=") >= 7 and "/assets/ladder/share.png" in page
        assert "?id=3866184653" in page and f'href="/{lang}ladder/"' in read(out, lang + "index.html")
        assert not re.search(r">(ladder|mod)_\w+<", page)
        says = json.loads(re.search(r'id="ladder-texts">(.*?)</script>', page, re.S).group(1))
        assert all(says.values()) and not any(v.startswith("ladder_") for v in says.values())
        assert {"bad_code", "used", "bad_name", "slow", "down"} <= set(says) and len(set(says.values())) == len(says)
        assert 'id="promo"' not in page  # nothing over the form
    assert "https://propovcs2.com/es/ladder/" in read(out, "sitemap.xml")
    assert "¿Hasta dónde subes?" in read(out, "es/ladder/index.html")


def test_the_code_is_typed_without_help_and_the_video_waits(tmp_path):
    page = read(build(tmp_path), "ladder/index.html")
    field = re.search(r'<input id="code"[^>]*>', page).group(0)
    for part in ('autocomplete="off"', 'autocorrect="off"', 'autocapitalize="off"', 'spellcheck="false"'):
        assert part in field
    video = re.search(r"<video[^>]*>", page).group(0)
    assert "controls" in video and 'preload="none"' in video and "autoplay" not in video and "data-clip" not in video


def test_the_signature_is_not_in_the_browser(tmp_path):
    out = build(tmp_path)
    script = read(out, "assets/ladder.js") + read(out, "ladder/index.html")
    assert "imul" not in script and "propovcs2-ladder-1" not in script and "innerHTML" not in script


def test_capitals_lead_to_the_page(tmp_path):
    page = read(build(tmp_path), "404.html")
    assert "location.pathname.toLowerCase()" in page and "to !== location.pathname" in page  # no loop
    assert "workshop" in page  # the menu's name for /mods/


def test_privacy_says_what_is_kept(tmp_path):
    out = build(tmp_path)
    for rel, words in (("privacy/index.html", ("LADDER MODE", "30 days", "D1")), ("es/privacy/index.html", ("LADDER MODE", "30 días", "D1"))):
        assert all(word in read(out, rel) for word in words)


def test_no_promises_about_the_table():
    from propovcs2site import i18n

    for key, texts in i18n.TEXTS.items():
        if key.startswith(("ladder_", "desc_ladder", "title_ladder")):
            assert not re.search(r"verif|offici|oficial|cheat|trampas", " ".join(texts), re.I), key
