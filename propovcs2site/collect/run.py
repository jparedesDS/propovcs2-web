"""One collector run: a few players' prosettings.net pages and cybershoke.net
configs (the most searched due first), the views, and the changes they show.
A source that fails changes nothing; a failed or empty try waits a day."""

from __future__ import annotations

from collections.abc import Callable

from propovcs2site.collect import changes as changing
from propovcs2site.compat import norm

WEEK = 7 * 86400
RETRY = 86400  # a failed or empty try is not repeated sooner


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
        if not url or not _due(entry, "prosettings", checked, now):
            continue
        read += 1
        entry.setdefault("tried", {})["prosettings"] = now
        page = prosettings_page(url, player["name"])
        if page is None:
            continue
        before = mine if mine and mine.get("checked_at", 0) >= laptop.get("checked_at", 0) else laptop
        found += changing.diff(player["name"], before, page, now)
        entry["prosettings"] = {**page, "checked_at": now}
    read = 0
    for player in players:
        if read >= max_cybershoke:
            break
        entry = _entry(data, player["name"])
        mine = entry.get("cybershoke") or {}
        if not _due(entry, "cybershoke", float(mine.get("checked_at") or 0), now):
            continue
        read += 1
        entry.setdefault("tried", {})["cybershoke"] = now
        config = cybershoke_config(player["name"], player.get("steamids") or [player.get("steamid", "")])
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
