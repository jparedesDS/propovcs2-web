"""One collector run: the prosettings.net pages edited since they were last read
(its sitemap says when; the most searched first), some cybershoke.net configs,
the views, and the changes they show: the crosshair's from whichever source has
the newest one. A source that fails changes nothing; a failed try waits a day."""

from __future__ import annotations

import logging
from collections.abc import Callable

from propovcs2site.collect import changes as changing
from propovcs2site.compat import norm
from propovcs2site.crosshair import look, newest
from propovcs2site.feed_data import commands, day_time

log = logging.getLogger(__name__)

WEEK = 7 * 86400
MONTH = 30 * 86400  # a page not edited since its last read is read again anyway
RETRY = 86400  # a failed or empty try is not repeated sooner
CONFIG_EVERY = 20 * 3600  # cybershoke.net, a player with a config there; the rest, weekly
NEWEST_VIDEOS = 12  # asked for at every run: today's may not be public yet
SETTLE = 6 * 3600  # an edited page may still be served as it was: read again after this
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


def _page_due(entry: dict, laptop: dict, now: float) -> bool:
    """Whether the player's prosettings.net page is read now: edited since our last
    read, or, when the sitemap does not say, a week after the last one (the
    laptop's counts too)."""
    mine = entry.get("prosettings") or {}
    checked = float(mine.get("checked_at") or 0)
    if entry.get("tried", {}).get("prosettings", 0.0) > max(checked, now - RETRY):
        return False  # the last try failed, less than a day ago
    if int(mine.get("parser") or 1) < PARSER:
        return True  # by an older reader (or only the laptop's): it lacks settings this one reads
    if entry.get("modified"):
        return checked < min(entry["modified"] + SETTLE, now) or checked < now - MONTH
    return max(checked, float(laptop.get("checked_at") or 0)) < now - WEEK


def _crosshairs(player: dict, entry: dict) -> tuple[tuple[str, float], tuple[str, float]]:
    """The player's last demo's crosshair and cybershoke.net's, each with its time."""
    shoke = entry.get("cybershoke") or {}
    return ((player.get("crosshair") or "", float(player.get("crosshair_at") or 0)),
            (shoke.get("code") or "", day_time(shoke.get("updated", ""))))


def _crosshair_change(player: dict, entry: dict, changes: list[dict]) -> list[dict]:
    """The player's crosshair now (entry["crosshair"]), and the change when it does
    not look like the one before."""
    code, _, at = newest(*_crosshairs(player, entry))
    before, entry["crosshair"] = entry["crosshair"], {"code": code, "at": at}
    if not code or not before["code"] or at <= before["at"] or look(before["code"]) == look(code):
        return []
    if any(c["key"] == "Crosshair" and c["name"] == player["name"] and c["at"] >= at
           and look(c["new"]) == look(code) for c in changes):
        return []  # told already
    return [{"at": at, "name": player["name"], "key": "Crosshair", "old": before["code"],
             "new": code}]


def gone_videos(povs: list[dict], data: dict, now: float,
                missing: Callable[[list[str]], dict[str, bool]]) -> None:
    """data["gone"]: the POVs a visitor cannot watch (deleted or private), which the
    site leaves out. All of them are asked for once a day, the newest ones and those
    already gone at every run. Many lost at once is YouTube refusing to answer."""
    ids = [p["youtube_id"] for p in sorted(povs, key=lambda p: -float(p.get("published_at") or 0))
           if p.get("youtube_id")]
    gone = set(data.get("gone") or []) & set(ids)
    whole = now - float(data.get("videos_at") or 0) >= CONFIG_EVERY
    asked = [video for n, video in enumerate(ids) if whole or n < NEWEST_VIDEOS or video in gone]
    said = _safe(missing, asked) or {}
    lost = {video for video, is_gone in said.items() if is_gone}
    if len(lost - gone) > max(3, len(asked) // 4):
        log.warning("YouTube: %d of %d videos not found at once, not believed", len(lost), len(asked))
        return
    data["gone"] = sorted((gone - set(said)) | lost)
    if whole and said:
        data["videos_at"] = now


def collect(feed: dict, data: dict, now: float, *,
            prosettings_page: Callable[[str, str], dict | None],
            cybershoke_config: Callable[[str, list[str]], dict | None],
            views: Callable[[list[str]], dict[str, int]],
            modified: Callable[[float], tuple[dict[str, float], float]] | None = None,
            missing: Callable[[list[str]], dict[str, bool]] | None = None,
            max_prosettings: int = 12, max_cybershoke: int = 20) -> dict:
    """The store after one run (also changed in place). `modified`: the pages
    edited since a time, and the time to ask from next (prosettings.Client)."""
    players = sorted(feed.get("players") or [], key=lambda p: (-float(p.get("demand") or 0),
                                                               p["name"].casefold()))
    found: list[dict] = []
    before = {p["name"]: commands(p, _entry(data, p["name"])) for p in players}
    for player in players:  # not followed yet: from what the site has shown until now
        entry = _entry(data, player["name"])
        if "crosshair" not in entry:
            demo, shoke = _crosshairs(player, entry)
            code, at = demo if demo[0] else shoke
            entry["crosshair"] = {"code": code, "at": at}
    told = _safe(modified, float(data.get("sitemap") or 0)) if modified else None
    if told is not None:
        edited, data["sitemap"] = told
        for player in players:
            when = edited.get((player.get("prosettings_url") or "").rstrip("/"))
            if when:
                _entry(data, player["name"])["modified"] = when
    read = 0
    for player in players:
        if read >= max_prosettings:
            break
        url = player.get("prosettings_url") or ""
        entry = _entry(data, player["name"])
        mine = entry.get("prosettings") or {}
        laptop = player.get("prosettings") or {}
        if not url or not _page_due(entry, laptop, now):
            continue
        read += 1
        entry.setdefault("tried", {})["prosettings"] = now
        page = _safe(prosettings_page, url, player["name"])
        if page is None:
            continue
        last = mine if mine and mine.get("checked_at", 0) >= laptop.get("checked_at", 0) else laptop
        if (not page.get("settings") and not page.get("cvars")
                and (last.get("settings") or last.get("cvars"))):
            log.info("prosettings.net: %s's page lost its settings, kept the old ones", player["name"])
            continue  # a thinner read (the page's markup changed?) never replaces a good one
        found += changing.diff(player["name"], last, page, now)
        entry["prosettings"] = {**page, "checked_at": now, "parser": PARSER}
    read = 0

    def turn(player: dict) -> tuple:
        """Who has a config there first; then the longest without a try."""
        entry = _entry(data, player["name"])
        return (0, 0.0) if entry.get("cybershoke") else (
            1, entry.get("tried", {}).get("cybershoke", 0.0))

    for player in sorted(players, key=turn):
        if read >= max_cybershoke:
            break
        steamids = [s for s in (player.get("steamids") or [player.get("steamid", "")]) if s]
        if not steamids:
            continue  # nothing to check a cybershoke page against
        entry = _entry(data, player["name"])
        mine = entry.get("cybershoke") or {}
        wait = CONFIG_EVERY if mine else WEEK
        if entry.get("tried", {}).get("cybershoke", 0.0) > now - wait:
            continue
        read += 1
        entry.setdefault("tried", {})["cybershoke"] = now
        config = _safe(cybershoke_config, player["name"], steamids)
        if config is None:
            continue
        entry["cybershoke"] = {**config, "checked_at": now}
    for player in players:
        entry = _entry(data, player["name"])
        found += _crosshair_change(player, entry, data.get("changes") or [])
        found += changing.shown(player["name"], before[player["name"]], commands(player, entry), now)
    for entry in data["players"].values():
        if not entry.get("crosshair", {}).get("code"):
            entry.pop("crosshair", None)  # none known yet
    data["players"] = {k: v for k, v in data["players"].items() if v}
    got = views([p["youtube_id"] for p in feed.get("povs") or [] if p.get("youtube_id")])
    if got:
        data["views"] = got
    if missing:
        gone_videos(feed.get("povs") or [], data, now, missing)
    data["changes"] = sorted(found + list(data.get("changes") or []),
                             key=lambda c: -float(c["at"]))[:changing.MAX_CHANGES]
    return data
