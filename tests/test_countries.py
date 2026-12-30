"""Flags and country names in the site's six languages."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_iso_for_every_country_in_the_feed():
    from propovcs2site.countries import iso

    feed = json.loads((ROOT / "feed" / "feed.json").read_text(encoding="utf-8"))
    countries = {p["country"] for p in feed["players"] if p.get("country")}
    assert countries
    for country in countries:
        code = iso(country)
        assert code, country
        assert (ROOT / "propovcs2site" / "static" / "flags" / f"{code}.svg").is_file(), country


def test_names_per_language():
    from propovcs2site.countries import name

    assert name("Russia", "es") == "Rusia"
    assert name("Germany", "ru") == "Германия"
    assert name("Brazil", "pt-br") == "Brasil"
    assert name("France", "zh-hans") == "法国"
    assert name("Kosovo", "es") == "Kosovo" and name("Kosovo", "ru") == "Косово"
    assert name("Atlantis", "es") == "Atlantis"  # unknown: as given


def test_flag_path():
    from propovcs2site.countries import flag_path

    assert flag_path("Türkiye") == "/assets/flags/tr.svg" and flag_path("") == ""
