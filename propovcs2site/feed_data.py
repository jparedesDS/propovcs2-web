"""The site's data (data.SiteData) from the laptop's feed (feed/feed.json): what
the old data.load read from the laptop's database, without the HLTV profile and
photos (gone in the new site). The settings changes are the laptop's for now."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime

from propovcs2site.compat import Player, norm
from propovcs2site.crosshair import decode, newest as newest_crosshair
from propovcs2site.data import (ADVANCED_VIDEO, Change, SiteData, TeamGroup, Video, _page, known, safe_socials, slug,
                                slug_list, tidy)


def day_time(day: str) -> float:
    """"2026-12-03" -> its Unix time (UTC midnight); 0 when unreadable."""
    try:
        return datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=UTC).timestamp()
    except (TypeError, ValueError):
        return 0.0


def _values(entry: dict, mine: dict) -> tuple[dict, dict, dict, str, tuple[str, float]]:
    """(settings, cvars, gear, cybershoke code, the commands' source) for one
    player: the newer of the laptop's prosettings snapshot and the collector's,
    then cybershoke's cvars over them when its config is at least as recent."""
    laptop = entry.get("prosettings") or {}
    read = mine.get("prosettings") or {}
    best = read if float(read.get("checked_at") or 0) > float(laptop.get("checked_at") or 0) \
        else laptop
    settings, cvars, gear = (known(best.get(k)) for k in ("settings", "cvars", "gear"))
    if best is laptop:  # its reader does not know the advanced video settings
        settings |= {k: v for k, v in known(read.get("settings")).items()
                     if k in ADVANCED_VIDEO and k not in settings}
    shoke = mine.get("cybershoke") or {}
    read_day = day_time(datetime.fromtimestamp(float(best.get("checked_at") or 0), UTC)
                     .strftime("%Y-%m-%d"))
    source = ("prosettings", float(best.get("checked_at") or 0)) if cvars else ("", 0.0)
    if shoke and day_time(shoke.get("updated", "")) >= read_day:  # the same day or later
        cvars.update(shoke.get("cvars") or {})
        if shoke.get("cvars"):
            source = ("cybershoke", day_time(shoke.get("updated", "")))
    return settings, cvars, gear, shoke.get("code", ""), source


def commands(entry: dict, mine: dict) -> dict:
    """The player's commands as their page shows them, from its newest source."""
    return _values(entry, mine)[1]


NOT_IN_CODE = ("cl_crosshair_recoil", "cl_crosshair_sniper_width")


def load(feed: dict, collected: dict | None = None) -> SiteData:
    """Everything the site shows, from the feed and what the collector read."""
    collected = collected or {}
    seen_views = collected.get("views") or {}
    videos, by_steamid = [], {}
    gone = set(collected.get("gone") or [])  # deleted or private (collect.run.gone_videos)
    for pov in feed.get("povs") or []:
        if pov["youtube_id"] in gone:
            continue
        views = seen_views.get(pov["youtube_id"], pov.get("views") or 0)
        video = Video(pov["youtube_id"], pov.get("title", ""), int(views or 0),
                      float(pov.get("published_at") or 0), pov.get("map", ""),
                      pov.get("event", ""), pov.get("crosshair_code", ""))
        videos.append(video)
        by_steamid.setdefault(pov.get("steamid", ""), []).append(video)
    newest = lambda found: sorted(found, key=lambda v: -v.published)  # noqa: E731
    logos = {t["name"]: t.get("logo", "") for t in feed.get("teams") or []}
    entries = feed.get("players") or []
    slugs = slug_list([p["name"] for p in entries])
    players = []
    for entry, page_slug in zip(entries, slugs):
        mine = (collected.get("players") or {}).get(norm(entry["name"])) or {}
        settings, cvars, gear, shoke_code, commands_source = _values(entry, mine)
        ids = entry.get("steamids") or [entry.get("steamid", "")]
        povs = newest([v for sid in ids if sid for v in by_steamid.get(sid, [])])
        coded = next((v for v in povs if v.crosshair_code), None)
        demo = ("", 0.0)
        if entry.get("crosshair"):  # the last demo's, their POV or not
            demo = (entry["crosshair"], max(
                float(entry.get("crosshair_at") or 0), coded.published
                if coded and coded.crosshair_code == entry["crosshair"] else 0.0))
        elif coded is not None:
            demo = (coded.crosshair_code, coded.published)
        code, *code_source = newest_crosshair(demo, (
            shoke_code, day_time((mine.get("cybershoke") or {}).get("updated", ""))))
        code_source = tuple(code_source)
        # The crosshair shown and drawn is the code's; the commands read elsewhere
        # may be of another day (17/12/2026: 72 drawings were not their code's).
        read = decode(code)
        if read:
            cvars = {**{k: v for k, v in cvars.items()
                        if not k.startswith(("cl_crosshair", "cl_fixedcrosshair"))
                        or k in NOT_IN_CODE}, **read}
        player = Player(name=entry["name"], team=entry.get("team", ""),
                        demand=float(entry.get("demand") or 0), crosshair=code,
                        settings=settings, cvars=cvars, gear=gear)
        page = _page(player, page_slug, lambda name: None, povs)
        page.povs, page.pov_count = povs, len(povs)
        page.last_pov = povs[0].published if povs else 0.0
        page.code_source, page.commands_source = code_source, commands_source
        page.crosshair_from_code = bool(read)
        seen = {code}
        for pov in povs:
            if pov.crosshair_code and pov.crosshair_code not in seen:
                seen.add(pov.crosshair_code)
                page.previous_crosshairs.append((pov.crosshair_code, pov))
        page.country = entry.get("country", "")
        page.benched = bool(entry.get("benched"))
        page.team_logo = logos.get(entry.get("team", ""), "")
        playlist = entry.get("playlist_id", "")
        page.playlist = f"https://www.youtube.com/playlist?list={playlist}" if playlist else ""
        page.socials = safe_socials((mine.get("prosettings") or {}).get("socials") or {})
        steamid = entry.get("steamid", "")
        page.steam = f"https://steamcommunity.com/profiles/{steamid}" if steamid else ""
        players.append(page)
    players.sort(key=lambda p: (-p.demand, p.name.casefold()))
    daily = feed.get("daily") or {}
    by_key = {norm(p.name): p for p in players}
    shown = by_key.get(norm(daily.get("name", "")))
    changes, told = [], set()
    merged = sorted([*(collected.get("changes") or []), *(feed.get("changes") or [])],
                    key=lambda c: -float(c.get("at") or 0))
    for item in merged:
        both = known({k: tidy(str(item.get(k, ""))) for k in ("old", "new")})
        if len(both) < 2 or both["old"] == both["new"]:
            continue  # "640.00" -> "640", or a value nobody knew before
        key = (norm(item.get("name", "")), item.get("key", ""), both["new"])
        if key in told:
            continue
        told.add(key)
        page = by_key.get(norm(item.get("name", "")))
        change = Change(float(item.get("at") or 0), item.get("name", ""),
                        page.slug if page else "", item.get("key", ""),
                        both["old"], both["new"])
        changes.append(change)
        if page is not None:
            page.changes.append(change)
    # Teams: HLTV's rosters (hltv_team) in HLTV's ranking first, then the other
    # names, grouped whatever their case ("TYLOO" and "tyloo"), the most searched first.
    hltv = {norm(e["name"]): e.get("hltv_team", "") for e in entries}
    groups: dict[str, list] = {}
    for p in players:  # already the most searched first
        groups.setdefault(norm(hltv.get(norm(p.name)) or p.team), []).append(p)
    rank = {norm(name): i for i, name in enumerate(feed.get("ranking") or [])}
    teams = []
    for key, members in groups.items():
        names = Counter(hltv.get(norm(m.name)) or m.team for m in members)
        name = max(names, key=lambda n: (names[n], n == n.lower())) if key else ""
        logo = Counter(m.team_logo for m in members if m.team_logo).most_common(1)
        teams.append(TeamGroup(name, slug(name) if name else "", logo[0][0] if logo else "",
                               sorted(members, key=lambda m: m.benched),  # the bench, last
                               sum(m.pov_count for m in members)))
    teams.sort(key=lambda t: (t.name == "", rank.get(norm(t.name), len(rank)),
                              -max(m.demand for m in t.players)))
    daily_slug = shown.slug if shown and (shown.crosshair_code or shown.crosshair) else ""
    return SiteData(players=players, videos=newest(videos)[:8], changes=changes,
                    totals={"povs": len(videos), "players": len(players),
                            "views": sum(v.views for v in videos)},
                    daily=daily_slug, teams=teams,
                    daily_pov=shown.povs[0] if daily_slug and shown.povs else None)
