"""prosettings.net: a player's settings, gear and socials, read on GitHub Actions.

The parser (from `log = ...` to `steam_link`) is copied verbatim from the laptop's
cs2pov.prosettings as of 14/12/2026; the socials, the client and the Chrome
fallback are this repo's own."""

from __future__ import annotations

import logging
import re
import time
import urllib.robotparser
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

import requests
from bs4 import BeautifulSoup, Tag

from propovcs2site.compat import norm

log = logging.getLogger(__name__)

BASE_URL = "https://prosettings.net"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) cs2pov "
              "(+https://www.youtube.com/@Pro.POV.CS2)")

# Label on the page (normalised) -> label in the description, in description order.
SETTINGS = {
    "dpi": "DPI",
    "sensitivity": "Sensitivity",
    "edpi": "eDPI",
    "zoomsensitivity": "Zoom Sensitivity",
    "hz": "Hz",
    "pollingrate": "Hz",
    "windowssensitivity": "Windows Sensitivity",
    "resolution": "Resolution",
    "aspectratio": "Aspect Ratio",
    "scalingmode": "Scaling Mode",
    # Advanced video (14/12/2026)
    "brightness": "Brightness",
    "displaymode": "Display Mode",
    "vsync": "V-Sync",
    "nvidiareflexlowlatency": "NVIDIA Reflex",
    "nvidiagsync": "NVIDIA G-Sync",
    "maximumfpsingame": "Max FPS",
}
GEAR = {
    "mouse": "Mouse",
    "mousepad": "Mousepad",
    "keyboard": "Keyboard",
    "headset": "Headset",
    "headphones": "Headset",
    "earphones": "Earphones",
    "monitor": "Monitor",
}
HEADINGS = ["h2", "h3", "h4", "h5", "h6"]
# Parts of the page that are not the player's settings.
SKIP_PARENTS = ["nav", "header", "footer", "aside", "dialog"]
# Shop buttons that sit next to product names.
JUNK = re.compile(r"\s*(check price|buy now|buy|view on amazon|amazon|see more)\s*$", re.IGNORECASE)
MAX_VALUE = 80

# Console variables worth applying when recording a POV: what the player sees.
CVAR_RE = re.compile(r"^(cl_crosshair\w*|cl_fixedcrosshairgap|viewmodel_(fov|offset_[xyz]|presetpos|recoil)"
                     r"|cl_bob(_lower_amt|amt_lat|amt_vert|cycle)|hud_scaling|cl_radar_\w+"
                     r"|cl_hud_\w+|cl_ironsight_\w+|cl_prefer_lefthanded|cl_righthand"
                     r"|r_player_visibility_mode)$")
# Settings by their label, for rows without a data-field. "Sniper Width" is the
# AWP/scout scope lines; the scope dot is the AUG/SG 553 one. None of the scope
# settings is in the crosshair code of the demo.
LABEL_CVARS = {
    "boostplayercontrast": "r_player_visibility_mode",
    "hudscale": "hud_scaling",
    "hudcolor": "cl_hud_color",
    "sniperwidth": "cl_crosshair_sniper_width",
    "usecrosshaircolorforscopedot": "cl_ironsight_usecrosshaircolor",
    "scopedotscale": "cl_ironsight_dot_scale",
}
# Words the site shows instead of numbers.
CVAR_CHOICES = {
    "cl_crosshairstyle": {"default": "0", "defaultstatic": "1", "classic": "2",
                          "classicdynamic": "3", "classicstatic": "4"},
    "cl_crosshaircolor": {"red": "0", "green": "1", "yellow": "2", "blue": "3", "cyan": "4",
                          "custom": "5"},
    # CS2's HUD colours, by the names the site uses ("Pink" -> 11).
    "cl_hud_color": {"teamcolor": "0", "default": "0", "team": "0", "white": "1",
                     "brightwhite": "2", "lightblue": "3", "blue": "4", "purple": "5",
                     "red": "6", "orange": "7", "yellow": "8", "green": "9", "aqua": "10",
                     "pink": "11", "teammatecolor": "12", "teammate": "12"},
    "cl_hud_healthammo_style": {"default": "0", "simple": "1"},
    "cl_hud_playercount_pos": {"top": "0", "bottom": "1"},
    "viewmodel_presetpos": {"desktop": "1", "couch": "2", "classic": "3"},
    # The weapon hand ("Right"/"Left" on the site).
    "cl_prefer_lefthanded": {"left": "1", "right": "0"},
    "cl_righthand": {"right": "1", "left": "0"},
}
# CS2's video settings as the site shows them -> cs2_video.txt's key ("setting.<key>")
# and value, kept with the cvars and written to the recording's own config
# (cs2pov.recording.view.video_settings): the picture as the player has it.
VIDEO_LABELS = {
    "globalshadowquality": ("videocfg_shadow_quality",
                            {"low": "0", "medium": "1", "high": "2", "veryhigh": "3"}),
    "dynamicshadows": ("videocfg_dynamic_shadows", {"sunonly": "0", "all": "1"}),
    "modeltexturedetail": ("videocfg_texture_detail", {"low": "0", "medium": "1", "high": "2"}),
    "texturefilteringmode": ("r_texturefilteringquality",
                             {"bilinear": "0", "trilinear": "1", "anisotropic2x": "2",
                              "anisotropic4x": "3", "anisotropic8x": "4", "anisotropic16x": "5"}),
    "shaderdetail": ("shaderquality", {"low": "0", "high": "1"}),
    "particledetail": ("videocfg_particle_detail",
                       {"low": "0", "medium": "1", "high": "2", "veryhigh": "3"}),
    "ambientocclusion": ("videocfg_ao_detail", {"disabled": "0", "medium": "1", "high": "2"}),
    "highdynamicrange": ("videocfg_hdr_detail", {"performance": "3", "quality": "-1"}),
    "fidelityfxsuperresolution": ("videocfg_fsr_detail",
                                  {"disabledhighestquality": "0", "disabled": "0",
                                   "ultraquality": "1", "quality": "2", "balanced": "3",
                                   "performance": "4"}),
}
MSAA = {"none": ("0", "0"), "disabled": ("0", "0"), "cmaa2": ("0", "1"), "cmaa": ("0", "1"),
        "2xmsaa": ("2", "0"), "4xmsaa": ("4", "0"), "8xmsaa": ("8", "0")}  # samples, CMAA


def video_values(label: str, value: str) -> dict[str, str]:
    """cs2_video.txt's settings for one of the site's video rows, or {}."""
    key, shown = norm(label), norm(value)
    if key == "multisamplingantialiasingmode" and shown in MSAA:
        samples, cmaa = MSAA[shown]
        return {"setting.msaa_samples": samples, "setting.r_csgo_cmaa_enable": cmaa}
    if key in VIDEO_LABELS and shown in VIDEO_LABELS[key][1]:
        name, values = VIDEO_LABELS[key]
        return {f"setting.{name}": values[shown]}
    return {}


BOOLEANS = {"yes": "1", "no": "0", "true": "1", "false": "0", "on": "1", "off": "0",
            "enabled": "1", "disabled": "0"}
NUMBER = re.compile(r"^-?\d+(\.\d+)?$")


# Older or misspelt names some pages use, as CS2 knows them.
CVAR_ALIASES = {"cl_radar_hud_scale": "cl_hud_radar_scale"}


def cvar_value(name: str, value: str) -> str | None:
    """The console value of a setting as shown on the site, or None if unknown.
    Only plain numbers come out, so nothing else can reach the game console."""
    key = norm(value)
    value = CVAR_CHOICES.get(name, {}).get(key) or BOOLEANS.get(key) or value.strip()
    return value if NUMBER.match(value) else None


@dataclass
class PlayerSettings:
    settings: dict[str, str] = field(default_factory=dict)
    gear: dict[str, str] = field(default_factory=dict)
    cvars: dict[str, str] = field(default_factory=dict)
    # The player's Steam profile link, when the page gives it (steam_id64()).
    steam: str = ""

    def __bool__(self) -> bool:
        return bool(self.settings or self.gear or self.cvars)


def player_url(name: str) -> str:
    slug = re.sub(r"[^0-9a-z]+", "-", name.casefold()).strip("-")
    return f"{BASE_URL}/players/{slug}/"


def _text(tag: Tag | None) -> str:
    return re.sub(r"\s+", " ", tag.get_text(" ", strip=True)).strip() if tag else ""


def _pairs(soup: BeautifulSoup):
    """(label, value) candidates: structured ones (table rows, definitions,
    cards) in page order, then the looser "label + next element" ones."""
    loose = []
    for row in soup.find_all("tr"):
        cells = row.find_all(["th", "td"], recursive=False)
        if len(cells) == 2 and row.find_parent(SKIP_PARENTS) is None:
            yield _text(cells[0]), _text(cells[1])
    for term in soup.find_all("dt"):
        if term.find_parent(SKIP_PARENTS) is None:
            yield _text(term), _text(term.find_next_sibling("dd"))
    known = set(SETTINGS) | set(GEAR)
    for tag in soup.find_all(["span", "div", "p", *HEADINGS, "strong", "b", "label"]):
        if tag.find(["div", "table", "ul"]) is not None:
            continue  # a container, not a label
        if tag.find_parent(SKIP_PARENTS) is not None:
            continue  # menus ("Mouse" -> the site's mice reviews), spec pop-ups
        label = _text(tag)
        if norm(label) not in known or len(label) > 24:
            continue
        # A card: category tag + the product's name as the card's heading.
        heading = next((h for h in tag.parent.find_all(HEADINGS, recursive=False)
                        if h is not tag), None) if tag.parent else None
        if heading is not None:
            yield label, _text(heading)
        else:
            loose.append((label, _text(tag.find_next_sibling())))
    yield from loose


def parse_player_page(html: str, name: str) -> PlayerSettings | None:
    """Settings and gear of `name`, or None when the page is not theirs
    (a search page, another player, or an error page)."""
    soup = BeautifulSoup(html, "html.parser")
    heading = " ".join(_text(t) for t in (soup.find("h1"), soup.title) if t)
    if not norm(name) or norm(name) not in norm(heading):
        return None
    result = PlayerSettings()
    for row in soup.find_all("tr", attrs={"data-field": CVAR_RE}):
        cell = row.find("td")
        if cell is not None and row.find_parent(SKIP_PARENTS) is None:
            name = CVAR_ALIASES.get(row["data-field"], row["data-field"])
            value = cvar_value(name, _text(cell))
            if value is not None:
                result.cvars.setdefault(name, value)
    for label, value in _pairs(soup):
        key = norm(label)
        value = JUNK.sub("", value).strip(" :|-")
        if key == "history":  # the viewmodel's commands in full (long): "viewmodel_fov 68; ..."
            for name, setting in re.findall(r"\b([a-z_]+)\s+(-?\d+(?:\.\d+)?)\b", value):
                if CVAR_RE.match(name):
                    result.cvars.setdefault(name, setting)
            continue
        if not value or norm(value) == key or len(value) > MAX_VALUE:
            continue
        if key in LABEL_CVARS:
            cvar = cvar_value(LABEL_CVARS[key], value)
            if cvar is not None:
                result.cvars.setdefault(LABEL_CVARS[key], cvar)
        elif video := video_values(label, value):
            for name, setting in video.items():
                result.cvars.setdefault(name, setting)

        elif key in SETTINGS:
            result.settings.setdefault(SETTINGS[key], value)
        elif key in GEAR:
            result.gear.setdefault(GEAR[key], value)
    result.steam = steam_link(soup)
    order = list(dict.fromkeys(SETTINGS.values()))
    result.settings = dict(sorted(result.settings.items(), key=lambda kv: order.index(kv[0])))
    gear_order = list(GEAR.values())
    result.gear = dict(sorted(result.gear.items(), key=lambda kv: gear_order.index(kv[0])))
    return result


STEAM_PROFILE_RE = re.compile(
    r"^https?://(?:www\.)?steamcommunity\.com/(profiles/\d{17}|id/[\w.-]+)/?(?:[?#].*)?$")
STEAMID64_RE = re.compile(r"<steamID64>\s*(\d{17})\s*</steamID64>")


def steam_link(soup: BeautifulSoup) -> str:
    """The player's Steam profile among the page's links; "" when there is
    none, or several different ones (then it is not clear which is theirs)."""
    found = set()
    for link in soup.find_all("a", href=True):
        if link.find_parent(SKIP_PARENTS) is not None:
            continue
        match = STEAM_PROFILE_RE.match(link["href"].strip())
        if match:
            found.add(f"https://steamcommunity.com/{match.group(1)}")
    return found.pop() if len(found) == 1 else ""


# --- this repo's own ---------------------------------------------------------

DELAY_SECONDS = 10.0
SITEMAP_DELAY = 1.0  # between sitemap files: small, and made for programs
SITEMAP_RE = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>\s*<lastmod>\s*([^<\s]+)\s*</lastmod>")
REFUSED = {403, 429, 503}
NETWORKS = {"twitter": "x", "x": "x", "instagram": "instagram", "twitch": "twitch",
            "youtube": "youtube", "kick": "kick", "tiktok": "tiktok", "steam": "steam"}


def socials(soup: BeautifulSoup) -> dict[str, str]:
    """The player's own networks: the bio's social block only (the page also
    links prosettings.net's accounts, clips and videos in comments)."""
    found: dict[str, str] = {}
    for item in soup.select("#bio .social li"):
        link = item.find("a", href=True)
        network = next((NETWORKS[c] for c in item.get("class", []) if c in NETWORKS), "")
        if link is not None and network:
            found.setdefault(network, link["href"].strip())
    return found


def parse_page(html: str, name: str) -> dict | None:
    """{"settings", "cvars", "gear", "socials"} of `name`'s page, or None when
    the page is not theirs or has no settings at all."""
    found = parse_player_page(html, name)
    if found is None or not (found.settings or found.cvars or found.gear):
        return None
    return {"settings": dict(found.settings), "cvars": dict(found.cvars),
            "gear": dict(found.gear), "socials": socials(BeautifulSoup(html, "html.parser"))}


class Client:
    """prosettings.net, politely: robots.txt, USER_AGENT, `delay` seconds between
    pages; a refused or failed page is tried once more with `render` (Chrome)."""

    def __init__(self, delay: float = DELAY_SECONDS, render: Callable[[str], str] | None = None,
                 get=requests.get, sleep=time.sleep, clock=time.monotonic) -> None:
        self.delay, self.render, self.get, self.sleep, self.clock = delay, render, get, sleep, clock
        self._last: float | None = None
        self._robots: urllib.robotparser.RobotFileParser | None = None

    def _wait(self) -> None:
        now = self.clock()
        if self._last is not None and now - self._last < self.delay:
            self.sleep(self.delay - (now - self._last))
        self._last = self.clock()

    def allowed(self, url: str) -> bool:
        if self._robots is None:
            self._robots = urllib.robotparser.RobotFileParser()
            try:
                got = self.get(f"{BASE_URL}/robots.txt", headers={"User-Agent": USER_AGENT},
                               timeout=20)
                self._robots.parse(got.text.splitlines() if got.status_code == 200 else [])
            except Exception:  # no robots.txt: nothing is disallowed
                self._robots.parse([])
        return self._robots.can_fetch(USER_AGENT, url)

    def _sitemap(self, url: str) -> dict[str, float] | None:
        """The addresses of a sitemap file with their last edit; None: not read."""
        self.sleep(SITEMAP_DELAY)
        try:
            got = self.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
            if got.status_code != 200:
                return None
            return {loc.rstrip("/"): datetime.fromisoformat(when).timestamp()
                    for loc, when in SITEMAP_RE.findall(got.text)}
        except (requests.RequestException, OSError, ValueError):
            return None

    def modified(self, since: float) -> tuple[dict[str, float], float]:
        """The players' pages edited after `since` (address without the last "/" ->
        when), from the sitemap's files changed after it, and the `since` of the
        next time: the same one when a file could not be read."""
        index = self._sitemap(f"{BASE_URL}/sitemap_index.xml")
        if not index:
            log.warning("prosettings.net: no sitemap, pages read by age")
            return {}, since
        files = {url: when for url, when in index.items()
                 if re.search(r"/player-sitemap\d*\.xml$", url) and when > since}
        found, whole = {}, True
        for url in files:
            pages = self._sitemap(url)
            if pages is None:
                whole = False
                continue
            found |= {page: when for page, when in pages.items() if when > since}
        return found, max(files.values(), default=since) if whole else since

    def page(self, url: str) -> str | None:
        if not self.allowed(url):
            return None
        self._wait()
        try:
            got = self.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
            if got.status_code == 200:
                return got.text
            refused = got.status_code in REFUSED
        except requests.RequestException:
            refused = True
        if not refused or self.render is None:
            return None
        try:
            return self.render(url)
        except Exception as exc:  # Chrome failed too: the old data stays
            log.info("prosettings.net refused %s, Chrome too: %s", url, exc)
            return None


_browser = None
_playwright = None


def render_with_chrome(url: str, wait_for: str | None = None) -> str:
    """The page as headless Chromium shows it (Playwright): after 3 s, or once
    the regular expression `wait_for` matches the page's text (20 s at most)."""
    global _browser, _playwright
    if _browser is None:
        from playwright.sync_api import sync_playwright

        _playwright = sync_playwright().start()
        _browser = _playwright.chromium.launch(headless=True)
    page = _browser.new_page(user_agent=USER_AGENT)
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        if wait_for:
            try:
                page.wait_for_function("re => new RegExp(re).test(document.body.innerText)",
                                       arg=wait_for, timeout=20000)
            except Exception:  # not there in time: the page as it is
                pass
        else:
            page.wait_for_timeout(3000)
        return page.content()
    finally:
        page.close()


def close_chrome() -> None:
    global _browser, _playwright
    if _browser is not None:
        _browser.close()
        _playwright.stop()
    _browser = _playwright = None
