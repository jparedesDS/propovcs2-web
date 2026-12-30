"""The maps the channel makes for CS2 (/mods/, 30/12/2026), the newest one out first: it is
the one the notice announces. A map with no `workshop` id yet shows as "coming soon"; to
publish it, write its id here. Its texts are in i18n: mod_<key>_line and mod_<key>_text."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Mod:
    key: str
    name: str
    picture: str  # static/mods/
    workshop: str = ""  # the Steam Workshop id
    waiting: bool = False  # Steam is reviewing it and nobody can open it: no notice,
    # and, when it is the first map, /mods/ and /ladder/ are out of the menu, the sitemap and Google
    clip: str = ""  # a short video without sound, static/mods/
    figures: tuple[tuple[str, str], ...] = ()  # (number, i18n key)
    modes: tuple[str, ...] = ()  # each one's text: i18n mod_<key>_<mode>
    shots: tuple[str, ...] = ()  # static/mods/
    hidden: bool = False  # the second map of a pair, not ready: the first one shows alone
    ladder: bool = False  # it has LADDER MODE, whose table is /ladder/

    @property
    def url(self) -> str:
        return f"https://steamcommunity.com/sharedfiles/filedetails/?id={self.workshop}" \
            if self.workshop else ""


MODS = [
    Mod("lab", "PROPOVCS2 LAB", "lab.jpg", workshop="3866184653", clip="lab.mp4",
        figures=(("8", "mod_modes"), ("5", "mod_levels"), ("12", "mod_guns")),
        modes=("GRID", "SIX", "MICRO", "REFLEX", "MOTION", "TRACKING", "SPRAY", "STRAFE"),
        shots=("lab-ladder.webp", "lab-lives.webp", "lab-guns.webp"), ladder=True),
]


@dataclass(frozen=True)
class Pair:
    """One map with two looks, in one box: `<map's key>.webp` are pictures from the same camera,
    compared by dragging, and `<key>-both.webp` is the two of them for the menu. Each map gets
    its button with its own Workshop id. Texts: i18n twins_<key>_title and twins_<key>_text.
    While the second map is `hidden` the first has a box like any other map's, whose text is
    twins_<key>_alone: nothing on the page says there are two."""
    key: str
    maps: tuple[Mod, Mod]
    figures: tuple[tuple[str, str], ...]  # (number, i18n key or "")
    labels: tuple[str, str] = ("", "")  # over the pictures; empty: the maps' names


TWINS = [
    Pair("tennis", (Mod("tennis", "he_tennis", "tennis.jpg", workshop="3866267780", clip="tennis.mp4"),
                    Mod("tennis_cs2", "he_tennis_cs2", "tennis_cs2.jpg", workshop="3866268084",
                        clip="tennis_cs2.mp4")),
         figures=(("68", "twins_grenades"), ("5v5", ""), ("2", "twins_awps"))),
    Pair("scoutz", (Mod("scoutz", "scoutzknivez_gravity_v2", "scoutz.jpg", workshop="3866585646",
                        clip="scoutz.mp4"),
                    # Later: its graphics are being improved (owner, 30/12/2026). To bring it back:
                    # new pictures and clip in static/mods/ (scoutz-both.webp too), and no `hidden`.
                    Mod("scoutz_cs2", "scoutzknivez_gravity_v2_cs2", "scoutz_cs2.jpg",
                        clip="scoutz_cs2.mp4", hidden=True)),
         figures=(("x10", "twins_jump"), ("10", "twins_bullets"), ("1:1", "twins_scale")),
         labels=("1.6", "CS2")),
]
