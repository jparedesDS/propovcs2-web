"""The site's own check, at every build: what a visitor would notice before us. It goes
in players.json ("problems"), which the laptop reads once a day and tells on Discord.

17/12/2026: a team twice under two names, a logo missing for FaZe and crosshairs drawn
from another day's settings were all found by looking at the page."""

from __future__ import annotations

import re
from collections import Counter

from propovcs2site.crosshair import decode
from propovcs2site.data import SiteData

EXTRA = {"team", "esports", "esport", "gaming", "clan"}  # a club's name goes with or without
FEW = 3  # a team with fewer players than this is an incomplete one


def _club(name: str) -> str:
    words = re.findall(r"[0-9a-z]+", name.casefold())
    return "".join(w for w in words if w not in EXTRA) or name.casefold()


def problems(data: SiteData) -> list[str]:
    """One line for each, in Spanish (the owner's Discord); [] when all is well."""
    found = []
    teams = [t for t in data.teams if t.name]
    spellings: dict[str, list[str]] = {}
    for team in teams:
        spellings.setdefault(_club(team.name), []).append(team.name)
    found += [f"El mismo equipo dos veces: {' y '.join(names)}"
              for names in spellings.values() if len(names) > 1]
    found += [f"Nombre de equipo raro: {t.name}" for t in teams if "(" in t.name]
    found += [f"Equipo sin logo: {t.name}" for t in teams if not t.logo]
    found += [f"Equipo con solo {len(t.players)} jugador{'es' * (len(t.players) > 1)}: {t.name}"
              for t in teams if len(t.players) < FEW]
    accounts = Counter(p.steam for p in data.players if p.steam)
    for steam, times in accounts.items():
        if times > 1:
            found.append("El mismo jugador dos veces: " + " y ".join(
                p.name for p in data.players if p.steam == steam))
    for p in data.players:
        read = decode(p.crosshair_code)
        if p.crosshair_code and not read:
            found.append(f"Código de mira que no se sabe leer: {p.name}")
        elif any(dict(p.crosshair).get(k) != v for k, v in read.items()):
            found.append(f"La mira dibujada no es la de su código: {p.name}")
    return sorted(found)
