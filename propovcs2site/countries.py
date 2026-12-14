"""Country flags and names: the feed gives HLTV's English country names; the site
shows the name in its language (Babel's CLDR data) and the flag from
static/flags (flag-icons, MIT, 4x3 SVGs)."""

from __future__ import annotations

from functools import lru_cache

from babel import Locale

# HLTV's names that are not CLDR's English ones (or are shorter).
ALIASES = {"Türkiye": "tr", "Turkey": "tr", "Kosovo": "xk", "Czech Republic": "cz",
           "Czechia": "cz", "Palestine": "ps", "North Macedonia": "mk", "Russia": "ru",
           "United States": "us", "USA": "us", "United Kingdom": "gb", "UK": "gb",
           "Bosnia and Herzegovina": "ba", "South Korea": "kr", "Korea": "kr",
           "Vietnam": "vn", "Moldova": "md", "Hong Kong": "hk", "Macau": "mo", "Taiwan": "tw"}
LOCALES = {"en": "en", "ru": "ru", "pt-br": "pt_BR", "es": "es", "zh-hans": "zh_Hans",
           "zh-hant": "zh_Hant"}


@lru_cache(maxsize=1)
def _english() -> dict[str, str]:
    return {name.casefold(): code.lower()
            for code, name in Locale("en").territories.items() if len(code) == 2}


def iso(country: str) -> str:
    """"Russia" -> "ru"; "" when unknown."""
    if not country:
        return ""
    return ALIASES.get(country) or _english().get(country.casefold(), "")


@lru_cache(maxsize=None)
def name(country: str, lang: str) -> str:
    """The country's name in the site language; Kosovo and unknown ones as given."""
    code = iso(country)
    if not code or code == "xk":
        return country
    found = Locale.parse(LOCALES.get(lang, "en")).territories.get(code.upper())
    return found or country


def flag_path(country: str) -> str:
    code = iso(country)
    return f"/assets/flags/{code}.svg" if code else ""
