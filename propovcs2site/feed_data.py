"""The site's data (data.SiteData) from the laptop's feed (feed/feed.json): what
the old data.load read from the laptop's database, without the HLTV profile and
photos (gone in the new site). The settings changes are the laptop's for now."""

from __future__ import annotations

from datetime import UTC, datetime

from propovcs2site.compat import Player, norm
from propovcs2site.data import Change, SiteData, Video, _page, slug_list


def _date(day: str) -> float:
    """"2026-12-03" -> its Unix time (UTC midnight); 0 when unreadable."""
    try:
        return datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=UTC).timestamp()
    except (TypeError, ValueError):
        return 0.0


def _values(entry: dict, mine: dict) -> tuple[dict, dict, dict, str]:
    """(settings, cvars, gear, cybershoke code) for one player: the newer of the
    laptop's prosettings snapshot and the collector's, then cybershoke's cvars
    over them when its config is at least as recent."""
    laptop = entry.get("prosettings") or {}
    read = mine.get("prosettings") or {}
    best = read if float(read.get("checked_at") or 0) > float(laptop.get("checked_at") or 0) \
        else laptop
    settings, cvars, gear = (dict(best.get(k) or {}) for k in ("settings", "cvars", "gear"))
    shoke = mine.get("cybershoke") or {}
    read_day = _date(datetime.fromtimestamp(float(best.get("checked_at") or 0), UTC)
                     .strftime("%Y-%m-%d"))
    if shoke and _date(shoke.get("updated", "")) >= read_day:  # the same day or later
        cvars.update(shoke.get("cvars") or {})
    return settings, cvars, gear, shoke.get("code", "")


def load(feed: dict, collected: dict | None = None) -> SiteData:
    """Everything the site shows, from the feed and what the collector read."""
    collected = collected or {}
    seen_views = collected.get("views") or {}
    videos, by_steamid = [], {}
    for pov in feed.get("povs") or []:
        views = seen_views.get(pov["youtube_id"], pov.get("views") or 0)
        video = Video(pov["youtube_id"], pov.get("title", ""), int(views or 0),
                      float(pov.get("published_at") or 0))
        videos.append(video)
        by_steamid.setdefault(pov.get("steamid", ""), []).append(video)
    newest = lambda found: sorted(found, key=lambda v: -v.published)  # noqa: E731
    entries = feed.get("players") or []
    slugs = slug_list([p["name"] for p in entries])
    players = []
    for entry, page_slug in zip(entries, slugs):
        mine = (collected.get("players") or {}).get(norm(entry["name"])) or {}
        settings, cvars, gear, shoke_code = _values(entry, mine)
        player = Player(name=entry["name"], team=entry.get("team", ""),
                        demand=float(entry.get("demand") or 0),
                        crosshair=entry.get("crosshair") or shoke_code,
                        settings=settings, cvars=cvars, gear=gear)
        ids = entry.get("steamids") or [entry.get("steamid", "")]
        page = _page(player, page_slug, lambda name: None,
                     newest([v for sid in ids if sid for v in by_steamid.get(sid, [])]))
        page.socials = dict((mine.get("prosettings") or {}).get("socials") or {})
        steamid = entry.get("steamid", "")
        page.steam = f"https://steamcommunity.com/profiles/{steamid}" if steamid else ""
        players.append(page)
    players.sort(key=lambda p: (-p.demand, p.name.casefold()))
    daily = feed.get("daily") or {}
    by_key = {norm(p.name): p for p in players}
    shown = by_key.get(norm(daily.get("name", "")))
    changes, known = [], set()
    merged = sorted([*(collected.get("changes") or []), *(feed.get("changes") or [])],
                    key=lambda c: -float(c.get("at") or 0))
    for item in merged:
        key = (norm(item.get("name", "")), item.get("key", ""), str(item.get("new", "")))
        if key in known:
            continue
        known.add(key)
        page = by_key.get(norm(item.get("name", "")))
        change = Change(float(item.get("at") or 0), item.get("name", ""),
                        page.slug if page else "", item.get("key", ""),
                        str(item.get("old", "")), str(item.get("new", "")))
        changes.append(change)
        if page is not None:
            page.changes.append(change)
    return SiteData(players=players, videos=newest(videos)[:8], changes=changes,
                    totals={"povs": len(videos), "players": len(players),
                            "views": sum(v.views for v in videos)},
                    daily=shown.slug if shown and (shown.crosshair_code or shown.crosshair) else "")
