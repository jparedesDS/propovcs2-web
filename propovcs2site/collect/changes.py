"""A pro's settings, gear or crosshair that changed between two reads."""

from __future__ import annotations

from propovcs2site.data import HUD, VIEWMODEL, clean_cvars, known, tidy, video_rows

# cs2pov.roster CHANGED_SETTINGS + CHANGED_GEAR (14/12/2026), and the rest of the
# mouse's and the gear (29/12/2026).
CHANGED = ("Sensitivity", "DPI", "eDPI", "Zoom Sensitivity", "Hz", "Resolution", "Aspect Ratio",
           "Scaling Mode", "Mouse", "Monitor", "Mousepad", "Keyboard", "Headset", "Earphones")
MAX_CHANGES = 300  # the store keeps the newest


def _commands(cvars: dict, keys: tuple) -> dict[str, str]:
    return {k.removeprefix("viewmodel_").removeprefix("cl_"): tidy(v)
            for k, v in clean_cvars(cvars, keys)}


def shown(name: str, old: dict, new: dict, at: float) -> list[dict]:
    """The viewmodel's and the HUD's change, one each, between the commands the site
    showed and the ones it shows now: two sources read them, and one may publish
    today what the player has already left."""
    found = []
    for key, commands in (("viewmodel", VIEWMODEL), ("hud", HUD)):
        was, now = _commands(old, commands), _commands(new, commands)
        moved = [k for k in now if k in was and was[k] != now[k]]
        if moved:
            found.append({"at": at, "name": name, "key": key,
                          "old": "; ".join(f"{k} {was[k]}" for k in moved),
                          "new": "; ".join(f"{k} {now[k]}" for k in moved)})
    return found


def diff(name: str, old: dict, new: dict, at: float) -> list[dict]:
    """The changes from `old` to `new` ({"settings", "gear", "cvars", "code"}): a
    value that was empty before is a first read, not a change. The video settings
    go by the page's label; the viewmodel and the HUD: shown()."""
    found = []

    def add(key: str, was, now) -> None:
        was, now = tidy(str(was or "")), tidy(str(now or ""))  # "640.00" is "640"
        if was and now and was != now:
            found.append({"at": at, "name": name, "key": key, "old": was, "new": now})

    before = known({**(old.get("settings") or {}), **(old.get("gear") or {})})
    after = known({**(new.get("settings") or {}), **(new.get("gear") or {})})
    for key in CHANGED:
        add(key, before.get(key), after.get(key))
    old_cvars, new_cvars = old.get("cvars") or {}, new.get("cvars") or {}
    was, now = dict(video_rows(before, old_cvars)), dict(video_rows(after, new_cvars))
    for key in now:
        if key not in ("resolution", "aspect"):  # in CHANGED
            add(key, was.get(key), now[key])
    add("Crosshair", old.get("code"), new.get("code"))
    return found
