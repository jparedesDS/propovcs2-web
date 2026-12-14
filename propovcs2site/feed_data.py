"""The site's data (data.SiteData) from the laptop's feed (feed/feed.json): what
the old data.load read from the laptop's database, without the HLTV profile and
photos (gone in the new site). The settings changes are the laptop's for now."""

from __future__ import annotations

from propovcs2site.compat import Player, norm
from propovcs2site.data import Change, SiteData, Video, _page, slug_list


def load(feed: dict) -> SiteData:
    """Everything the site shows, from the feed."""
    videos, by_steamid = [], {}
    for pov in feed.get("povs") or []:
        video = Video(pov["youtube_id"], pov.get("title", ""), int(pov.get("views") or 0),
                      float(pov.get("published_at") or 0))
        videos.append(video)
        by_steamid.setdefault(pov.get("steamid", ""), []).append(video)
    newest = lambda found: sorted(found, key=lambda v: -v.published)  # noqa: E731
    entries = feed.get("players") or []
    slugs = slug_list([p["name"] for p in entries])
    players = []
    for entry, page_slug in zip(entries, slugs):
        snapshot = entry.get("prosettings") or {}
        player = Player(name=entry["name"], team=entry.get("team", ""),
                        demand=float(entry.get("demand") or 0), crosshair=entry.get("crosshair", ""),
                        settings=snapshot.get("settings") or {}, cvars=snapshot.get("cvars") or {},
                        gear=snapshot.get("gear") or {})
        ids = entry.get("steamids") or [entry.get("steamid", "")]
        players.append(_page(player, page_slug, lambda name: None,
                             newest([v for sid in ids if sid for v in by_steamid.get(sid, [])])))
    players.sort(key=lambda p: (-p.demand, p.name.casefold()))
    daily = feed.get("daily") or {}
    by_key = {norm(p.name): p for p in players}
    shown = by_key.get(norm(daily.get("name", "")))
    changes = []
    for item in feed.get("changes") or []:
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
