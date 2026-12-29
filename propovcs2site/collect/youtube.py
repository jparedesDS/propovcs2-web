"""The videos' views from the YouTube Data API, with an API key (read-only,
public data; never the channel's own credentials). Optional: without a key,
the site shows the views the laptop's feed carries. And which videos are not on
YouTube (any more), which needs no key."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import requests

API = "https://www.googleapis.com/youtube/v3/videos"
BATCH = 50  # ids per call: 1 quota unit each
OEMBED = "https://www.youtube.com/oembed"  # a video's public card


def missing(ids: list[str], get=requests.get) -> dict[str, bool]:
    """youtube_id -> whether a visitor cannot watch it (404: deleted, 403: private);
    the ones YouTube did not answer for are left out."""
    def ask(video: str) -> int:
        try:
            return get(OEMBED, params={"format": "json",
                                       "url": f"https://www.youtube.com/watch?v={video}"},
                       timeout=20).status_code
        except (requests.RequestException, OSError):
            return 0

    with ThreadPoolExecutor(6) as pool:
        said = dict(zip(ids, pool.map(ask, ids)))
    # 401: public, only not to be shown inside other pages.
    return {video: status in (403, 404) for video, status in said.items()
            if status in (200, 401, 403, 404)}


def fetch_views(ids: list[str], key: str, get=requests.get) -> dict[str, int]:
    """youtube_id -> views; ids YouTube does not return are left out. {} on any
    error (the last views stay)."""
    if not key or not ids:
        return {}
    found: dict[str, int] = {}
    try:
        for start in range(0, len(ids), BATCH):
            got = get(API, params={"part": "statistics", "id": ",".join(ids[start:start + BATCH]),
                                   "key": key}, timeout=30)
            if got.status_code != 200:
                return {}
            for item in got.json().get("items", []):
                found[item["id"]] = int(item.get("statistics", {}).get("viewCount") or 0)
    except (requests.RequestException, OSError, ValueError, KeyError):
        return {}
    return found
