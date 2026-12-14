"""One collector run: a few players' prosettings.net pages and cybershoke.net
configs (the most searched due first), the views, and the changes they show.
A source that fails changes nothing; a failed or empty try waits a day."""

from __future__ import annotations

import logging
from collections.abc import Callable

from propovcs2site.collect import changes as changing
from propovcs2site.compat import norm

log = logging.getLogger(__name__)

WEEK = 7 * 86400
RETRY = 86400  # a failed or empty try is not repeated sooner
# The prosettings reader's version: a read by an older one is read again
# (2: the advanced video settings, 14/12/2026).
PARSER = 2


def _safe(read: Callable, *args):
    """A source's answer, or None when it raised: one bad page never stops a run
    (and with it every deploy, as the same player would come first again)."""
    try:
        return read(*args)
    except Exception as exc:
        log.warning("%s failed on %s: %s", getattr(read, "__name__", "a source"), args[0], exc)
        return None


def _entry(data: dict, name: str) -> dict:
    return data["players"].setdefault(norm(name), {})


def _due(entry: dict, source: str, checked: float, now: float) -> bool:
    return checked < now - WEEK and entry.get("tried", {}).get(source, 0.0) < now - RETRY


def collect(feed: dict, data: dict, now: float, *,
            prosettings_page: Callable[[str, str], dict | None],
            cybershoke_config: Callable[[str, list[str]], dict | None],
            views: Callable[[list[str]], dict[str, int]],
            max_prosettings: int = 12, max_cybershoke: int = 6) -> dict:
    """The store after one run (also changed in place)."""
    players = sorted(feed.get("players") or [], key=lambda p: (-float(p.get("demand") or 0),
                                                               p["name"].casefold()))
    found: list[dict] = []
    read = 0
    for player in players:
        if read >= max_prosettings:
            break
        url = player.get("prosettings_url") or ""
        entry = _entry(data, player["name"])
        mine = entry.get("prosettings") or {}
        laptop = player.get("prosettings") or {}
        checked = max(float(mine.get("checked_at") or 0), float(laptop.get("checked_at") or 0))
        if int(mine.get("parser") or 1) < PARSER:
            checked = 0.0  # read by an older reader (the laptop's too): it lacks settings this one reads
        if not url or not _due(entry, "prosettings", checked, now):
            continue
        read += 1
        entry.setdefault("tried", {})["prosettings"] = now
        page = _safe(prosettings_page, url, player["name"])
        if page is None:
            continue
        before = mine if mine and mine.get("checked_at", 0) >= laptop.get("checked_at", 0) else laptop
        if (not page.get("settings") and not page.get("cvars")
                and (before.get("settings") or before.get("cvars"))):
            log.info("prosettings.net: %s's page lost its settings, kept the old ones", player["name"])
            continue  # a thinner read (the page's markup changed?) never replaces a good one
        found += changing.diff(player["name"], before, page, now)
        entry["prosettings"] = {**page, "checked_at": now, "parser": PARSER}
    read = 0
    for player in players:
        if read >= max_cybershoke:
            break
        steamids = [s for s in (player.get("steamids") or [player.get("steamid", "")]) if s]
        if not steamids:
            continue  # nothing to check a cybershoke page against
        entry = _entry(data, player["name"])
        mine = entry.get("cybershoke") or {}
        if not _due(entry, "cybershoke", float(mine.get("checked_at") or 0), now):
            continue
        read += 1
        entry.setdefault("tried", {})["cybershoke"] = now
        config = _safe(cybershoke_config, player["name"], steamids)
        if config is None:
            continue
        found += changing.diff(player["name"], {"code": mine.get("code")}, {"code": config["code"]}, now)
        entry["cybershoke"] = {**config, "checked_at": now}
    data["players"] = {k: v for k, v in data["players"].items() if v}
    got = views([p["youtube_id"] for p in feed.get("povs") or [] if p.get("youtube_id")])
    if got:
        data["views"] = got
    data["changes"] = (found + list(data.get("changes") or []))[:changing.MAX_CHANGES]
    return data
