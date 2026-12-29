"""What the website shows, read from the database (nothing is written): one
PlayerPage per pro with settings, the channel's videos and its totals."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Callable

from propovcs2site.compat import MSAA, VIDEO_LABELS, Player, norm

MOUSE_KEYS = ["DPI", "Sensitivity", "eDPI", "Zoom Sensitivity", "Hz", "Windows Sensitivity"]
# A decimal number: "800.00" is shown "800" (14/11/2026).
DECIMAL = re.compile(r"-?\d+\.\d+")
# A value CS2's console takes as it is: a number, or one plain word.
VALUE = re.compile(r"-?\d+(\.\d+)?|[A-Za-z0-9_.-]+")
# The console commands CS2 takes, by block: only these are shown and copied.
# Crosshair: CS2's current commands (sizes in pixels, scaled with the screen's
# height: cl_crosshair_length/_thickness/_gap, cl_crosshair_screen_height), and
# the older ones (cl_crosshairsize...) for the few rows that still have them.
CROSSHAIR = (
    "cl_crosshairstyle", "cl_crosshair_length", "cl_crosshair_thickness", "cl_crosshair_gap",
    "cl_crosshairsize", "cl_crosshairthickness", "cl_crosshairgap",
    "cl_crosshairdot", "cl_crosshair_t", "cl_crosshair_drawoutline",
    "cl_crosshair_outlinethickness", "cl_crosshaircolor", "cl_crosshaircolor_r",
    "cl_crosshaircolor_g", "cl_crosshaircolor_b", "cl_crosshaircolor_a", "cl_crosshairalpha",
    "cl_crosshairusealpha", "cl_crosshairoutline_r", "cl_crosshairoutline_g",
    "cl_crosshairoutline_b", "cl_crosshairoutline_a", "cl_crosshair_recoil",
    "cl_crosshairgap_useweaponvalue", "cl_fixedcrosshairgap", "cl_crosshair_dynamic_spread_limit",
    "cl_crosshair_dynamic_splitdist", "cl_crosshair_dynamic_splitalpha_innermod",
    "cl_crosshair_dynamic_splitalpha_outermod", "cl_crosshair_dynamic_maxdist_splitratio",
    "cl_crosshair_sniper_width", "cl_crosshair_screen_height")
# CS2's current size commands and the old ones they replaced: a source that gives
# both (cybershoke.net keeps the old ones) is read by the current ones only.
CURRENT = ("cl_crosshair_length", "cl_crosshair_thickness", "cl_crosshair_gap")
LEGACY = ("cl_crosshairsize", "cl_crosshairthickness", "cl_crosshairgap")
# Goes after the sizes: CS2 sets it to the screen's height whenever a size changes.
LAST = "cl_crosshair_screen_height"
VIEWMODEL = ("viewmodel_fov", "viewmodel_offset_x", "viewmodel_offset_y", "viewmodel_offset_z",
             "viewmodel_presetpos", "cl_righthand", "cl_prefer_lefthanded")
HUD = ("hud_scaling", "cl_hud_color", "cl_radar_always_centered", "cl_radar_rotate",
       "cl_radar_scale", "cl_hud_radar_scale", "cl_radar_square_with_scoreboard",
       "cl_radar_icon_scale_min")
# prosettings.net's names for crosshair settings -> CS2's commands.
RENAMES = {"cl_crosshair_outline_thickness": "cl_crosshair_outlinethickness",
           "cl_crosshair_style": "cl_crosshairstyle", "cl_crosshair_dot": "cl_crosshairdot"}
# CS2's length, thickness and gap: pixels at the player's screen height
# (cl_crosshair_screen_height, e.g. 960). The preview draws them: at 960 high,
# one pixel is one of its units.
PIXELS = ("cl_crosshair_length", "cl_crosshair_thickness", "cl_crosshair_gap")
# cs2_video.txt's key -> the site's label key (cs2pov.site.i18n), most copied first.
VIDEO_KEYS = {
    "msaa_samples": "msaa", "videocfg_shadow_quality": "shadows",
    "videocfg_dynamic_shadows": "dynamic_shadows", "videocfg_texture_detail": "textures",
    "r_texturefilteringquality": "filtering", "shaderquality": "shaders",
    "videocfg_particle_detail": "particles", "videocfg_ao_detail": "ao",
    "videocfg_hdr_detail": "hdr", "videocfg_fsr_detail": "fsr",
}
# prosettings.net's advanced video rows -> the site's label key, in the game's order.
ADVANCED_VIDEO = {"Brightness": "brightness", "Display Mode": "display_mode",
                  "V-Sync": "vsync", "NVIDIA Reflex": "reflex", "NVIDIA G-Sync": "gsync",
                  "Max FPS": "max_fps"}
WORDS = {"veryhigh": "Very high", "sunonly": "Sun only", "anisotropic2x": "Anisotropic 2x",
         "anisotropic4x": "Anisotropic 4x", "anisotropic8x": "Anisotropic 8x",
         "anisotropic16x": "Anisotropic 16x", "disabledhighestquality": "Disabled",
         "ultraquality": "Ultra quality"}


@dataclass
class Video:
    youtube_id: str
    title: str
    views: int
    published: float
    map: str = ""
    event: str = ""
    crosshair_code: str = ""  # the crosshair of this POV's demo


Pov = Video  # a POV on the channel


@dataclass
class Change:
    """A pro's setting or gear that changed (cs2pov.roster.CHANGES_KEY)."""

    at: float
    name: str
    slug: str  # their page; "" without one
    key: str  # "Sensitivity", "Mouse"...
    old: str
    new: str


@dataclass
class PlayerPage:
    slug: str
    name: str
    team: str
    demand: float
    hltv: dict = field(default_factory=dict)
    photo: str = ""  # the source photo's path on this computer (build copies it)
    photo_credit: str = ""
    crosshair_code: str = ""
    crosshair: list[tuple[str, str]] = field(default_factory=list)
    crosshair_view: dict[str, str] = field(default_factory=dict)  # for the preview only
    mouse: dict[str, str] = field(default_factory=dict)
    video: list[tuple[str, str]] = field(default_factory=list)
    viewmodel: list[tuple[str, str]] = field(default_factory=list)
    hud: list[tuple[str, str]] = field(default_factory=list)
    gear: dict[str, str] = field(default_factory=dict)
    videos: list[Video] = field(default_factory=list)
    hltv_id: str = ""
    changes: list[Change] = field(default_factory=list)
    socials: dict[str, str] = field(default_factory=dict)  # network -> their profile (prosettings.net)
    steam: str = ""  # their Steam profile, from their SteamID
    benched: bool = False  # on HLTV's bench of their team
    crosshair_from_code: bool = False  # the crosshair's commands were read from its code
    country: str = ""  # in English, as the feed gives it
    team_logo: str = ""  # the feed's logo file name
    playlist: str = ""  # their POVs' YouTube playlist
    pov_count: int = 0
    last_pov: float = 0.0
    povs: list[Video] = field(default_factory=list)  # all, newest first
    previous_crosshairs: list[tuple[str, Video]] = field(default_factory=list)
    # Where the crosshair code and the commands come from, and when:
    # ("demo" | "cybershoke" | "prosettings" | "", Unix time or 0)
    code_source: tuple[str, float] = ("", 0.0)
    commands_source: tuple[str, float] = ("", 0.0)

    def __post_init__(self):
        if not self.crosshair_view:  # a page made without one: its commands
            self.crosshair_view = dict(self.crosshair)
        if not self.povs and self.videos:  # a page made with its videos only
            self.povs = list(self.videos)
            self.pov_count = self.pov_count or len(self.povs)
            self.last_pov = self.last_pov or max(v.published for v in self.povs)


@dataclass
class TeamGroup:
    name: str  # "" for players without a team
    slug: str
    logo: str
    players: list[PlayerPage]
    pov_count: int


@dataclass
class SiteData:
    players: list[PlayerPage]
    videos: list[Video]
    totals: dict[str, int]
    changes: list[Change] = field(default_factory=list)  # newest first
    daily: str = ""  # the crosshair of the day: the last crosshair clip's player's slug
    teams: list[TeamGroup] = field(default_factory=list)  # the most searched first
    daily_pov: Video | None = None  # the daily player's newest POV


def safe_socials(socials: dict[str, str]) -> dict[str, str]:
    """Only https links (a page never links javascript: or plain http)."""
    return {k: v for k, v in (socials or {}).items()
            if isinstance(v, str) and v.startswith("https://")}


@dataclass
class Team:
    name: str
    slug: str
    players: list[PlayerPage]


def teams(players: list[PlayerPage], least: int = 2) -> list[Team]:
    """The teams with `least` players on the site or more, the most searched
    first; their players the same way (13/11/2026: "<team> crosshairs")."""
    groups: dict[str, list[PlayerPage]] = {}
    for player in players:
        if player.team.strip():
            groups.setdefault(norm(player.team), []).append(player)
    kept = [same for same in groups.values() if len(same) >= least]
    kept.sort(key=lambda same: (-sum(p.demand for p in same), same[0].team.casefold()))
    slugs = slug_list([same[0].team for same in kept])
    return [Team(same[0].team, team_slug, sorted(same, key=lambda p: (-p.demand, p.name)))
            for same, team_slug in zip(kept, slugs)]


def slug(name: str) -> str:
    """"m0NESY" -> "m0nesy", "Zyw.Oo" -> "zyw-oo"; "player" when nothing is left."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.casefold()).strip("-") or "player"


def slug_list(names: list[str]) -> list[str]:
    """Each name's slug, in the given order; a slug already taken gets "-2", "-3"..."""
    taken: set[str] = set()
    found = []
    for name in names:
        base = slug(name)
        candidate, n = base, 1
        while candidate in taken:
            n += 1
            candidate = f"{base}-{n}"
        taken.add(candidate)
        found.append(candidate)
    return found


def unique_slugs(names: list[str]) -> dict[str, str]:
    return dict(zip(names, slug_list(names)))


def clean_cvars(cvars: dict[str, str], keys) -> list[tuple[str, str]]:
    """The (command, value) pairs among `keys` (CS2's own command names; the
    site's names are renamed first, RENAMES) whose value CS2's console takes
    as it is; anything else is left out. A custom colour (r/g/b) without its
    preset gets cl_crosshaircolor 5."""
    keys = tuple(keys)
    found: dict[str, str] = {}
    for key, value in cvars.items():
        key = RENAMES.get(key, key)
        value = str(value).strip()
        if key in keys and value and VALUE.fullmatch(value):
            found[key] = value
    if ("cl_crosshaircolor" in keys and "cl_crosshaircolor" not in found
            and any(f"cl_crosshaircolor_{c}" in found for c in "rgb")):
        found = {"cl_crosshaircolor": "5", **found}
    if any(k in found for k in CURRENT):  # the old names next to the current ones are stale
        for old in LEGACY:
            found.pop(old, None)
    if LAST in found:
        found[LAST] = found.pop(LAST)
    return list(found.items())


def preview_cvars(cvars: dict[str, str]) -> dict[str, str]:
    """The crosshair's commands plus, for the preview (crosshair_svg) and its
    style, the older commands' size, thickness and gap (what it draws) from
    the current pixel ones (PIXELS), when a row has no older ones. Never shown
    as commands."""
    view = dict(clean_cvars(cvars, CROSSHAIR))
    try:
        scale = 960 / float(cvars.get("cl_crosshair_screen_height") or 960)
    except (TypeError, ValueError, ZeroDivisionError):
        scale = 1.0
    if scale <= 0:
        scale = 1.0
    px = {}
    for key in PIXELS:
        try:
            px[key] = float(cvars[key]) * scale
        except (KeyError, TypeError, ValueError):
            pass
    # crosshair_svg draws size and thickness at 2 units each, the gap at (gap + 4) / 2.
    for cvar, key, value in (("cl_crosshairsize", "cl_crosshair_length", lambda v: v / 2),
                             ("cl_crosshairthickness", "cl_crosshair_thickness", lambda v: v / 2),
                             ("cl_crosshairgap", "cl_crosshair_gap", lambda v: v * 2 - 4)):
        if key in px:
            view[cvar] = f"{value(px[key]):g}"  # the current pixels over any old value
    if px:  # CS2's current outline is one of those pixels
        view["cl_crosshair_outlinethickness"] = f"{scale:g}"
    return view


def known(values: dict | None) -> dict:
    """The values that say something: prosettings.net writes "Unknown" for the rest."""
    return {k: v for k, v in (values or {}).items()
            if str(v).strip().casefold() not in ("", "unknown", "n/a", "-")}


def tidy(value: str) -> str:
    """"800.00" -> "800", "1.250" -> "1.25"; anything not a plain decimal as it is."""
    if not DECIMAL.fullmatch(value):
        return value
    return value.rstrip("0").rstrip(".")


def console_line(commands: list[tuple[str, str]]) -> str:
    return "; ".join(f"{key} {value}" for key, value in commands)


def _word(value: str) -> str:
    return WORDS.get(value, value.capitalize())


def _aspect(resolution: str, said: str) -> str:
    """The resolution's aspect ratio, when it is one of the usual ones; else what
    the source said (29/12/2026: 1280x960 and "5:4" on the same page)."""
    size = re.fullmatch(r"(\d+)\s*[x×]\s*(\d+)", resolution.strip())
    if size and int(size[2]):
        ratio = int(size[1]) / int(size[2])
        for width, height in ((4, 3), (5, 4), (16, 9), (16, 10)):
            if abs(ratio - width / height) < 0.01:
                return f"{width}:{height}"
    return said


def video_rows(settings: dict[str, str], cvars: dict[str, str]) -> list[tuple[str, str]]:
    """(label key, value) of the player's video settings, the most copied first."""
    rows, settings = [], known(settings)
    if settings.get("Resolution"):
        rows.append(("resolution", settings["Resolution"].replace("x", "×")))
    ratio = _aspect(settings.get("Resolution", ""), settings.get("Aspect Ratio", ""))
    aspect = " ".join(v for v in (ratio, settings.get("Scaling Mode")) if v)
    if aspect:
        rows.append(("aspect", aspect))
    for key, label in ADVANCED_VIDEO.items():
        if settings.get(key):
            rows.append((label, settings[key]))
        if key == "Display Mode" and cvars.get("r_player_visibility_mode") in ("0", "1"):
            rows.append(("boost_contrast",
                         "Enabled" if cvars["r_player_visibility_mode"] == "1" else "Disabled"))
    words = {cvar: {value: label for label, value in table.items()}
             for cvar, table in VIDEO_LABELS.values()}
    words["msaa_samples"] = {samples: f"{samples}x" if samples != "0" else "None"
                             for samples, _ in MSAA.values()}
    for cvar, label in VIDEO_KEYS.items():
        value = cvars.get(f"setting.{cvar}")
        if value is None:
            continue
        word = words.get(cvar, {}).get(str(value))
        rows.append((label, _word(word) if word else value))
    return rows


def _page(player: Player, page_slug: str, photos: Callable[[str], tuple[str, str] | None],
          videos: list[Video]) -> PlayerPage:
    found = photos(player.name)
    return PlayerPage(
        slug=page_slug, name=player.name, team=player.team, demand=player.demand,
        photo=str(found[0]) if found else "", photo_credit=found[1] if found else "",
        crosshair_code=player.crosshair,
        crosshair=clean_cvars(player.cvars, CROSSHAIR),
        crosshair_view=preview_cvars(player.cvars),
        mouse={k: tidy(player.settings[k]) for k in MOUSE_KEYS if player.settings.get(k)},
        video=video_rows(player.settings, player.cvars),
        viewmodel=clean_cvars(player.cvars, VIEWMODEL),
        hud=clean_cvars(player.cvars, HUD),
        gear={k: v for k, v in player.gear.items() if v},
        videos=videos[:3], hltv_id=player.hltv_id)
