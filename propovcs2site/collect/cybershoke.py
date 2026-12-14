"""cybershoke.net's config tab: the config a pro's own game sent while playing on
cybershoke's servers (crosshair code, sensitivity, viewmodel, HUD, radar), with
its date. Read by text: the page's class names are generated and change. Only
https://cybershoke.net/id/<nickname>/config (robots.txt allows it; English, no prefix), and only
when its Steam account is one of the player's (anyone can be called "donk")."""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from urllib.parse import quote

from bs4 import BeautifulSoup

log = logging.getLogger(__name__)

CODE_RE = re.compile(r"^CS[A-Za-z0-9]{40,}$")
UPDATED_RE = re.compile(r"(?:Updated|Actualizado)\s+(\d{2})\.(\d{2})\.(\d{4})")
PAIR_RE = re.compile(r'"([a-z_0-9]+)"\s*:\s*"([^"]*)"')
CVAR_RE = re.compile(r"^(cl_crosshair\w*|cl_fixedcrosshairgap|viewmodel_\w+|sensitivity"
                     r"|zoom_sensitivity_ratio|m_yaw|m_pitch|cl_hud_\w+|hud_scaling|cl_radar_\w+)$")
STEAM_RE = re.compile(r"steamcommunity\.com/profiles/(\d{17})")
# The page is built by JavaScript: wait until a crosshair code is on screen.
WAIT_FOR = r"CS[A-Za-z0-9]{40,}"


def config_url(nickname: str) -> str:
    return f"https://cybershoke.net/id/{quote(nickname)}/config"


def parse_config(html: str) -> dict | None:
    """{"code", "updated" (YYYY-MM-DD or ""), "cvars", "steamid"}, or None when
    the page shows no config."""
    soup = BeautifulSoup(html, "html.parser")
    texts = [t.strip() for t in soup.find_all(string=True) if t.strip()]
    code = next((t for t in texts if CODE_RE.match(t)), "")
    cvars = {}
    for text in texts:
        for name, value in PAIR_RE.findall(text):
            if CVAR_RE.match(name):
                cvars.setdefault(name, value)
    if not code and not cvars:
        return None
    date = next((m for t in texts if (m := UPDATED_RE.search(t))), None)
    steam = next((m.group(1) for a in soup.find_all("a", href=True)
                  if (m := STEAM_RE.search(a["href"]))), "")
    return {"code": code, "updated": f"{date[3]}-{date[2]}-{date[1]}" if date else "",
            "cvars": cvars, "steamid": steam}


def fetch_config(nickname: str, steamids: list[str], render: Callable[[str], str]) -> dict | None:
    """The player's config, or None: no page, no config, or another person's."""
    try:
        found = parse_config(render(config_url(nickname), wait_for=WAIT_FOR))
    except Exception as exc:  # a failed page: nothing learnt, the old data stays
        log.info("cybershoke.net: %s not read: %s", nickname, exc)
        return None
    if found is None:
        log.info("cybershoke.net: %s has no config", nickname)
        return None
    if not found["steamid"] or found["steamid"] not in {s for s in steamids if s}:
        log.info("cybershoke.net: %s is another Steam account (%s)", nickname,
                 found["steamid"] or "none")
        return None
    return found
