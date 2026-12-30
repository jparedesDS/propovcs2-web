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
    ladder: bool = False  # it has LADDER MODE, whose table is /ladder/

    @property
    def url(self) -> str:
        return f"https://steamcommunity.com/sharedfiles/filedetails/?id={self.workshop}" \
            if self.workshop else ""


MODS = [
    Mod("lab", "PROPOVCS2 LAB", "lab.jpg", workshop="3866184653", waiting=True, clip="lab.mp4",
        figures=(("8", "mod_modes"), ("5", "mod_levels"), ("12", "mod_guns")),
        modes=("GRID", "SIX", "MICRO", "REFLEX", "MOTION", "TRACKING", "SPRAY", "STRAFE"),
        shots=("lab-ladder.webp", "lab-lives.webp", "lab-guns.webp"), ladder=True),
]

# One court with two looks, in one box: `<key>.webp` are pictures from the same camera,
# compared by dragging. Each map gets its button with its own Workshop id.
TWINS = (Mod("tennis", "he_tennis", "tennis.jpg", workshop="3866267780", clip="tennis.mp4"),
         Mod("tennis_cs2", "he_tennis_cs2", "tennis_cs2.jpg", workshop="3866268084",
             clip="tennis_cs2.mp4"))
