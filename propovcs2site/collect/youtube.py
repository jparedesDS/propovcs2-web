"""The videos' views from the YouTube Data API, with an API key (read-only,
public data; never the channel's own credentials). Optional: without a key,
the site shows the views the laptop's feed carries."""

from __future__ import annotations

import requests

API = "https://www.googleapis.com/youtube/v3/videos"
BATCH = 50  # ids per call: 1 quota unit each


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
