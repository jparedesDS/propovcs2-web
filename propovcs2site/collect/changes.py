"""A pro's settings, gear or crosshair that changed between two reads."""

from __future__ import annotations

# cs2pov.roster CHANGED_SETTINGS + CHANGED_GEAR (14/12/2026)
CHANGED = ("Sensitivity", "DPI", "eDPI", "Zoom Sensitivity", "Resolution", "Aspect Ratio",
           "Scaling Mode", "Mouse", "Monitor", "Mousepad", "Keyboard", "Headset")
MAX_CHANGES = 300  # the store keeps the newest


def diff(name: str, old: dict, new: dict, at: float) -> list[dict]:
    """The changes from `old` to `new` ({"settings", "gear", "code"}): a value
    that was empty before is a first read, not a change."""
    found = []
    before = {**(old.get("settings") or {}), **(old.get("gear") or {})}
    after = {**(new.get("settings") or {}), **(new.get("gear") or {})}
    for key in CHANGED:
        was, now = str(before.get(key) or ""), str(after.get(key) or "")
        if was and now and was != now:
            found.append({"at": at, "name": name, "key": key, "old": was, "new": now})
    if old.get("code") and new.get("code") and old["code"] != new["code"]:
        found.append({"at": at, "name": name, "key": "Crosshair", "old": old["code"],
                      "new": new["code"]})
    return found
