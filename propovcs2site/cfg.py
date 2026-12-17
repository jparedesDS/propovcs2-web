"""A player's CS2 config file (players/<slug>/<slug>.cfg): their crosshair,
viewmodel and sensitivity as console commands, one per line, ready for the game's
cfg folder (`exec <slug>` in the console)."""

from __future__ import annotations

from propovcs2site.data import VALUE, PlayerPage

SOURCES = {"demo": "a match demo", "cybershoke": "cybershoke.net", "prosettings": "prosettings.net"}


def _flat(text: str) -> str:
    """A header field on one line: a name or code never starts a command line."""
    return " ".join(str(text).split())


def _line(kind: str, when: str) -> str:
    return f"{SOURCES.get(kind, kind)}{', ' + when if when else ''}"


def cfg_text(page: PlayerPage, site: str, when: str, code_when: str = "",
             commands_when: str = "") -> str:
    """The file's text. `site` is https://<domain>; the dates are already formatted."""
    lines = [f"// {_flat(page.name)}: CS2 config from propovcs2.com ({site}/players/{page.slug}/), {when}"]
    if page.crosshair_code:
        lines.append(f"// Crosshair code ({_line(page.code_source[0], code_when)}): {_flat(page.crosshair_code)}")
    if page.viewmodel or page.crosshair and not page.crosshair_from_code:
        lines.append(f"// Commands: {_line(page.commands_source[0], commands_when)}")
    pairs = [*page.crosshair, *page.viewmodel]
    sens = {"Sensitivity": "sensitivity", "Zoom Sensitivity": "zoom_sensitivity_ratio"}
    pairs += [(cvar, page.mouse[label]) for label, cvar in sens.items() if page.mouse.get(label)]
    last = [(k, v) for k, v in pairs if k == "cl_crosshair_screen_height"]
    body = [f"{k} {v}" for k, v in pairs if k != "cl_crosshair_screen_height" and VALUE.fullmatch(str(v))]
    body += [f"{k} {v}" for k, v in last if VALUE.fullmatch(str(v))]
    return "\n".join(lines + [""] + body) + "\n"
