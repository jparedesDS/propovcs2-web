"""The maps the channel makes for CS2 (/mods/, 30/12/2026), the first one is the
one the notice announces. A map with no `workshop` id yet shows as "coming soon"; to
publish it, write its id here. Its texts are in i18n: mod_<key>_line and mod_<key>_text."""

from __future__ import annotations

from dataclasses import dataclass


STEAM = "https://steamcommunity.com/sharedfiles/filedetails/?id="


@dataclass(frozen=True)
class Mod:
    key: str
    name: str
    picture: str  # static/mods/
    workshop: str = ""  # the Steam Workshop id
    waiting: bool = False  # Steam is reviewing it and nobody can open it: no notice,
    # and, when it is the first map, /mods/ and /ladder/ are out of the menu, the sitemap and Google
    clip: str = ""  # a short video without sound, static/mods/
    figures: tuple[tuple[str, str], ...] = ()  # (number, i18n key or "")
    modes: tuple[str, ...] = ()  # each one's text: i18n mod_<key>_<mode>
    shots: tuple[str, ...] = ()  # static/mods/
    ladder: bool = False  # it has LADDER MODE, whose table is /ladder/
    classic: tuple[str, str, str] = ()  # its exact 1.6 copy, a small button: (name, Workshop id, picture)

    @property
    def url(self) -> str:
        return STEAM + self.workshop if self.workshop else ""

    @property
    def classic_url(self) -> str:
        return STEAM + self.classic[1] if self.classic else ""


# The page of the account that publishes them: the last button of the menu of pictures.
AUTHOR_URL = "https://steamcommunity.com/id/xhito/myworkshopfiles/?appid=730"

MODS = [
    Mod("lab", "PROPOVCS2 LAB", "lab.jpg", workshop="3866184653", clip="lab.mp4",
        figures=(("8", "mod_modes"), ("5", "mod_levels"), ("12", "mod_guns")),
        modes=("GRID", "SIX", "MICRO", "REFLEX", "MOTION", "TRACKING", "SPRAY", "STRAFE"),
        shots=("lab-ladder.webp", "lab-lives.webp", "lab-guns.webp"), ladder=True),
    Mod("soccer", "PRO POV SOCCER", "soccer.jpg", workshop="3867986753", clip="soccer.mp4",
        figures=(("5v5", ""), ("15", "mod_goals"), ("1:1", "mod_scale"))),
    # Only the CS2 version of each classic (owner, 31/12/2026): the exact copy is a small button in its box.
    Mod("tennis_cs2", "he_tennis_cs2", "tennis_cs2.jpg", workshop="3866268084", clip="tennis_cs2.mp4",
        figures=(("68", "mod_grenades"), ("5v5", ""), ("2", "mod_awps")),
        classic=("he_tennis", "3866267780", "tennis-classic.webp")),
    # Its CS2 version comes later, with better graphics: it takes the place of this one.
    Mod("scoutz", "scoutzknivez_gravity_v2", "scoutz.jpg", workshop="3866585646", clip="scoutz.mp4",
        figures=(("x10", "mod_jump"), ("10", "mod_bullets"), ("1:1", "mod_scale"))),
]
