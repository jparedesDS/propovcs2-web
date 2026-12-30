"""What the generator needs from the laptop's cs2pov package, copied verbatim
(cs2pov.prosettings, cs2pov.config, cs2pov.roster, cs2pov.video.logos as of 14/12/2026),
plus the site's configuration file and a player as the feed gives it."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

# cs2pov.prosettings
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
# cs2pov.prosettings
MSAA = {"none": ("0", "0"), "disabled": ("0", "0"), "cmaa2": ("0", "1"), "cmaa": ("0", "1"),
        "2xmsaa": ("2", "0"), "4xmsaa": ("4", "0"), "8xmsaa": ("8", "0")}  # samples, CMAA


# cs2pov.roster
def norm(name: str) -> str:
    """Comparable form of a nickname: "ZywOo", "zywoo " and "Zyw-Oo" are the same."""
    return re.sub(r"[^0-9a-z]", "", (name or "").casefold())


# cs2pov.video.logos
def logo_file(logos_dir: Path, team: str) -> Path:
    slug = re.sub(r"[^0-9a-z]+", "-", team.casefold()).strip("-") or "team"
    return logos_dir / f"{slug}.png"


# cs2pov.config
@dataclass
class SiteConfig:
    """The website, propovcs2.com (cs2pov.site): built on the laptop from the
    database and pushed to `repo` (owner/name), a GitHub Pages repo. `amazon_tag`:
    the Amazon Associates tag of the gear links (empty: plain search links).
    `comments_url`: the Isso comments server, e.g. https://comments.propovcs2.com/
    (empty: no comments box). HLTV profiles: at most
    `hltv_profiles_per_day`, each again after `profile_days`."""

    enabled: bool = False
    repo: str = ""
    # The website's source repo (owner/name, e.g. jparedesDS/propovcs2-site), which
    # builds propovcs2.com on its own from the feed the laptop pushes (cs2pov.site.feed).
    # Empty: no feed.
    feed_repo: str = ""
    domain: str = "propovcs2.com"
    languages: list[str] = field(
        default_factory=lambda: ["en", "ru", "pt-br", "es", "zh-hans", "zh-hant"])
    amazon_tag: str = ""
    comments_url: str = ""
    # The scores of LADDER MODE (ladder/ in this repo); empty: the page says it is down.
    ladder_url: str = ""
    # Cloudflare Web Analytics' site token (public: it goes in the pages); empty: none.
    analytics_token: str = ""
    # Google Analytics 4's measurement ID (G-…, public); it only runs once the visitor
    # accepts the cookie banner (EU law). Empty: no GA, no banner.
    ga_id: str = ""
    hltv_profiles_per_day: int = 25
    profile_days: float = 7.0



def load_site_config(path: Path) -> tuple[SiteConfig, list[str]]:
    """site.yaml: the SiteConfig fields, and `links` (the channel's networks, as
    youtube.links on the laptop)."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    links = list(raw.pop("links", []) or [])
    known = set(SiteConfig.__dataclass_fields__)
    return SiteConfig(**{k: v for k, v in raw.items() if k in known}), links


@dataclass
class Player:
    """What data._page reads of a player (cs2pov.roster.Player), from the feed."""
    name: str
    team: str = ""
    demand: float = 0.0
    crosshair: str = ""
    settings: dict[str, str] = field(default_factory=dict)
    cvars: dict[str, str] = field(default_factory=dict)
    gear: dict[str, str] = field(default_factory=dict)
    hltv_id: str = ""
