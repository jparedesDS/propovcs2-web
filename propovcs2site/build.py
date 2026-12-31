"""Render the website into a folder: every page in every language, the
sitemap, robots.txt, CNAME and the assets (cs2pov.site; `cs2pov site build`).

The pages are written to a sibling temporary folder and swapped in at the
end, so a failed build never leaves half a site behind."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import statistics
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote_plus

from jinja2 import Environment, FileSystemLoader, select_autoescape

from propovcs2site.compat import norm
from propovcs2site import i18n
from propovcs2site.compat import SiteConfig
from propovcs2site.check import problems
from propovcs2site.crosshair import crosshair_dark, crosshair_style, crosshair_svg, decode
from propovcs2site.mods import AUTHOR_URL, MODS
from propovcs2site.data import PlayerPage, SiteData, console_line, preview_cvars, teams

HERE = Path(__file__).resolve().parent
GEAR_ICONS = {"Mouse": "🖱️", "Keyboard": "⌨️", "Monitor": "🖥️", "Headset": "🎧",
              "Mousepad": "🧽", "Earphones": "🎵", "Chair": "🪑"}
TROPHY_ICONS = {"event": "🏆", "top20": "⭐", "mvp": "🥇"}
# A settings change's key (cs2pov.roster.CHANGED_SETTINGS/CHANGED_GEAR) -> its label key.
CHANGE_LABELS = {"Crosshair": "crosshair", "Zoom Sensitivity": "Zoom Sensitivity", "Resolution": "resolution",
                 "Aspect Ratio": "aspect", "Scaling Mode": "scaling"}
LATEST = 4  # POVs in home's strip
HOME_TOP = 8  # players in "Most searched"
GEAR_KINDS = ["Mouse", "Mousepad", "Monitor", "Keyboard", "Headset"]  # the gear page's order
GEAR_TOP = 10  # products per kind on the gear page
# Colours at the end of a product's name: the same model in another colour
# counts as the same on the gear page ("Superlight 2 Black" and "... White").
COLOURS = {"black", "white", "magenta", "cyan", "pink", "red", "blue", "purple", "green",
           "yellow", "grey", "gray", "orange", "silver", "gold"}


def amazon_link(product: str, tag: str) -> str:
    """An Amazon search for the product, with the Associates tag when set."""
    link = f"https://www.amazon.com/s?k={quote_plus(product)}"
    return f"{link}&tag={quote_plus(tag)}" if tag else link


def _number(text: str) -> float | None:
    try:
        return float(str(text).replace(",", ".").strip())
    except ValueError:
        return None


def _fmt(value: float) -> str:
    return f"{value:.0f}" if abs(value - round(value)) < 1e-9 else f"{value:.2f}".rstrip("0")


CHANNEL = "https://www.youtube.com/@Pro.POV.CS2"
# The networks by their host: (key, name, brand colour). Icons: Simple Icons (CC0).
NETWORKS = [("youtube.com", "youtube", "YouTube", "#FF0000"),
            ("tiktok.com", "tiktok", "TikTok", "#FFFFFF"),
            ("instagram.com", "instagram", "Instagram", "#E4405F"),
            ("x.com", "x", "X", "#FFFFFF"), ("twitter.com", "x", "X", "#FFFFFF"),
            ("twitch.tv", "twitch", "Twitch", "#9146FF"), ("kick.com", "kick", "Kick", "#53FC18")]


def _asset(name: str) -> str:
    """The address of a style or script, new each time it changes: a browser
    never puts an old style on a new page."""
    text = (HERE / "static" / name).read_text(encoding="utf-8")
    return f"/assets/{name}?v={hashlib.sha256(text.encode()).hexdigest()[:8]}"


def _icon(key: str) -> str:
    """A network's icon as inline SVG drawn in the text colour; "" when unknown."""
    path = HERE / "static" / "icons" / f"{key}.svg"
    if not path.is_file():
        return ""
    svg = re.sub(r"<title>.*?</title>", "", path.read_text(encoding="utf-8"))
    return svg.replace("<svg ", '<svg aria-hidden="true" fill="currentColor" ', 1)


def _socials(links: list[str], domain: str = "") -> list[dict]:
    """The channel, then youtube.links' "🎵 TikTok: https://..." lines, as
    buttons with the network's icon; never the site itself (`domain`: its
    line in the descriptions, 13/11/2026)."""
    lines = list(links)
    if not any("youtube.com" in line for line in lines):
        lines.insert(0, f"YouTube: {CHANNEL}")
    found = []
    for line in lines:
        label, _, url = line.partition(": ")
        url = url.strip()
        if not url.startswith("http"):
            continue
        host = re.sub(r"^https?://(www\.)?", "", url).split("/")[0]
        if domain and host == domain:
            continue
        net = next((n for n in NETWORKS if host.endswith(n[0])), None)
        name = net[2] if net else re.sub(r"[^\w\s.]", "", label.replace("(24/7)", "")).strip()
        found.append({"key": net[1] if net else "", "label": name, "url": url,
                      "colour": net[3] if net else "", "always": "24/7" in label,
                      "icon": _icon(net[1]) if net else ""})
    return found


CHANNEL = "https://www.youtube.com/@Pro.POV.CS2"
# Removed pages (14/12/2026) -> the kept page they lead to (same language).
REDIRECTS = {"compare/": "", "teams/": "", "mouse-settings/": "", "video-settings/": "",
             "changes/": "",
             "players/": ""}  # 29/12/2026: it was home again, at a second address


def empty_page(page: PlayerPage) -> bool:
    """Nothing to show yet but the team: a page for later, not for a search engine."""
    return not (page.mouse or page.video or page.crosshair or page.crosshair_code
                or page.viewmodel or page.gear or page.povs)


def page_texts(page: PlayerPage, t, month: str) -> dict[str, str]:
    """The player page's title, first line and description: only what it has (a third
    of the pages promised settings nobody has published, 29/12/2026)."""
    if page.mouse or page.video:
        return {"title": t("player_title", name=page.name, month=month),
                "lead": t("player_lead" if page.povs else "lead_settings", name=page.name),
                "description": t("desc_player", name=page.name)}
    kind = "crosshair" if page.crosshair or page.crosshair_code else "nothing"
    lead = t(f"lead_{kind}", name=page.name) + (" " + t("lead_povs") if page.povs else "")
    return {"title": t(f"title_{kind}", name=page.name, month=month), "lead": lead,
            "description": lead}


def latest_povs(players: list[PlayerPage], shown: str = "", n: int = LATEST) -> list[tuple]:
    """(player, their newest POV) of the last `n` players with one, `shown` (a slug: the
    day's, already on top) aside: one each, not one player's four."""
    newest = [(p, p.povs[0]) for p in players if p.povs and p.slug != shown]
    return sorted(newest, key=lambda pair: -pair[1].published)[:n]


def cm360(page: PlayerPage) -> str:
    """cm per 360° at the player's sensitivity and DPI (0.022 yaw), or ""."""
    sens, dpi = _number(page.mouse.get("Sensitivity", "")), _number(page.mouse.get("DPI", ""))
    if not sens or not dpi:
        return ""
    return f"{360 / (0.022 * sens * dpi) * 2.54:.1f}"


def player_ld(page: PlayerPage, url: str) -> dict:
    """The player page's structured data: the person and their POVs."""
    person = {"@type": "Person", "name": page.name, "url": url}
    if page.team:
        person["memberOf"] = {"@type": "SportsTeam", "name": page.team}
    same = [*page.socials.values(), *([page.steam] if page.steam else [])]
    if same:
        person["sameAs"] = same
    videos = [{"@type": "VideoObject", "name": v.title,
               "thumbnailUrl": f"https://i.ytimg.com/vi/{v.youtube_id}/hqdefault.jpg",
               "uploadDate": datetime.fromtimestamp(v.published, UTC).isoformat(timespec="seconds"),
               "embedUrl": f"https://www.youtube.com/embed/{v.youtube_id}"}
              for v in (page.povs or page.videos)[:6] if v.published]
    graph = [person] + ([{"@type": "ItemList", "itemListElement": videos}] if videos else [])
    return {"@context": "https://schema.org", "@graph": graph}


def countries_name(country: str, lang: str) -> str:
    from propovcs2site.countries import name

    return name(country, lang)


def _owners(players: list[PlayerPage]) -> dict[str, PlayerPage]:
    """youtube_id -> the player whose POV it is."""
    return {v.youtube_id: p for p in players for v in p.povs}


def human_date(when: float, lang: str = "en") -> str:
    """Unix time -> "11 Dec 2026" in the site language ("" for 0)."""
    if not when:
        return ""
    from babel.dates import format_date

    from propovcs2site.countries import LOCALES

    return format_date(datetime.fromtimestamp(when, UTC).date(), format="d MMM y",
                       locale=LOCALES.get(lang, "en"))


def _channel(socials: list[dict], key: str) -> str:
    """The channel name of a network's link ("propovcs2"), or ""."""
    found = next((s for s in socials if s["key"] == key), None)
    return found["url"].rstrip("/").rsplit("/", 1)[-1] if found else ""


def _json_ld(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")


def summaries(players: list[PlayerPage]) -> dict:
    """The index pages' figures: eDPI, DPI, mice, resolutions, crosshair styles."""
    edpis = [v for p in players if (v := _number(p.mouse.get("eDPI", ""))) is not None]
    dpis = Counter(p.mouse["DPI"] for p in players if p.mouse.get("DPI"))
    mice = Counter(p.gear["Mouse"] for p in players if p.gear.get("Mouse"))
    video = [dict(p.video) for p in players if p.video]
    resolutions = Counter(v["resolution"] for v in video if v.get("resolution"))
    aspects = Counter(v["aspect"] for v in video if v.get("aspect"))
    styles = Counter(crosshair_style(p.crosshair_view) for p in players if p.crosshair)

    def shares(counter: Counter, total: int) -> list[tuple[str, int, int]]:
        return [(name, n, round(100 * n / total)) for name, n in counter.most_common(5)]

    return {
        "median_edpi": _fmt(statistics.median(edpis)) if edpis else "",
        "mean_edpi": _fmt(round(statistics.fmean(edpis))) if edpis else "",
        "top_dpi": dpis.most_common(1)[0][0] if dpis else "",
        "top_mice": mice.most_common(3),
        "resolutions": shares(resolutions, len(video)) if video else [],
        "aspects": shares(aspects, len(video)) if video else [],
        "styles": dict(styles),
    }


def gear_model(product: str) -> str:
    """The product without the colour words at its end (COLOURS); the name as
    it is when nothing else would be left."""
    words = product.split()
    while len(words) > 1 and words[-1].casefold() in COLOURS:
        words.pop()
    return " ".join(words)


def gear_summary(players: list[PlayerPage]) -> list[tuple[str, list[dict]]]:
    """(kind, products) for each kind of gear someone lists, in GEAR_KINDS
    order; each product the pros using it, the most used first: {"product",
    "n", "pct" (of the pros listing that kind), "players" (most searched first)}."""
    found = []
    for kind in GEAR_KINDS:
        users: dict[str, list[PlayerPage]] = {}
        for player in players:
            product = gear_model(player.gear.get(kind, "").strip())
            if product:
                users.setdefault(product, []).append(player)
        total = sum(len(same) for same in users.values())
        if not total:
            continue
        ranked = sorted(users.items(), key=lambda item: (-len(item[1]), item[0].casefold()))
        found.append((kind, [{"product": product, "n": len(same),
                              "pct": round(100 * len(same) / total),
                              "players": sorted(same, key=lambda p: (-p.demand, p.name))}
                             for product, same in ranked[:GEAR_TOP]]))
    return found


def compare_data(players: list[PlayerPage], pictures: dict[str, str], t, amazon) -> list[dict]:
    """What the compare page's script shows of each pro, in `t`'s language:
    slug, name, team, picture, crosshair code, (label, value) rows and gear
    (label, product, Amazon link)."""
    return [{"s": p.slug, "n": p.name, "t": p.team, "ph": pictures.get(p.slug, ""),
             "x": p.crosshair_code,
             "rows": [[t(k), v] for k, v in p.mouse.items()] + [[t(k), v] for k, v in p.video],
             "g": [[t(kind), product, amazon(product)] for kind, product in p.gear.items()]}
            for p in players]


class _Site:
    def __init__(self, data: SiteData, cfg: SiteConfig, out: Path, links: list[str]) -> None:
        self.data, self.cfg, self.out = data, cfg, out
        self.base = f"https://{cfg.domain}"
        self.langs = [lang for lang in cfg.languages if lang in i18n.LANGS] or ["en"]
        self.socials = _socials(links, cfg.domain)
        # The 24/7 stream on the home page: Kick's player plays at once, muted;
        # Twitch's (without Kick) waits for a click.
        kick, twitch = _channel(self.socials, "kick"), _channel(self.socials, "twitch")
        self.kick_embed = f"https://player.kick.com/{kick}?autoplay=true&muted=true" if kick else ""
        self.twitch_embed = (f"https://player.twitch.tv/?channel={twitch}&parent={cfg.domain}"
                             f"&parent=www.{cfg.domain}&muted=true" if twitch else "")
        self.written: list[str] = []
        self.env = Environment(loader=FileSystemLoader(HERE / "templates"),
                               autoescape=select_autoescape(["html", "xml"]),
                               trim_blocks=True, lstrip_blocks=True)
        self.env.policies["json.dumps_kwargs"] = {"ensure_ascii": False, "sort_keys": True}
        self.env.globals.update(
            amazon_link=lambda product: amazon_link(product, cfg.amazon_tag),
            console_line=console_line, crosshair_svg=crosshair_svg, crosshair_dark=crosshair_dark,
            code_view=lambda code: preview_cvars(decode(code)),
            crosshair_style=crosshair_style, gear_icons=GEAR_ICONS,
            trophy_icons=TROPHY_ICONS, json_ld=_json_ld, lang_names=i18n.LANG_NAMES,
            html_lang=i18n.HTML_LANG, comments_url=(cfg.comments_url.rstrip("/") + "/") if cfg.comments_url else "",
            isso_lang=i18n.ISSO_LANG,
            analytics_token=cfg.analytics_token, ga_id=cfg.ga_id)
        self.env.globals["dict"] = dict
        from propovcs2site import countries

        self.env.globals.update(flag_path=countries.flag_path, country_name=countries.name,
                                country_iso=countries.iso,
                                channel=next((s["url"] for s in self.socials if s["key"] == "youtube"),
                                             CHANNEL))
        self.env.filters["human"] = human_date
        self.env.globals["icon"] = _icon
        self.env.globals["asset"] = _asset
        self.env.globals["maps_hidden"] = MODS[0].waiting
        self.env.globals["newest_mod"] = next((m for m in MODS if m.url and not m.waiting), None)
        self.env.globals.update(player_ld=player_ld, cm360=cm360, site_base=self.base,
                                change_labels=CHANGE_LABELS)
        self.env.globals["change_labels"] = CHANGE_LABELS
        self.env.filters["day"] = lambda when: (
            datetime.fromtimestamp(when, UTC).date().isoformat() if when else "")
        self.env.filters["isodate"] = lambda when: (
            datetime.fromtimestamp(when, UTC).isoformat(timespec="seconds") if when else "")

    def url(self, lang: str, path: str) -> str:
        return f"{self.base}{i18n.prefix(lang)}/{path}"

    def write(self, rel: str, text: str) -> None:
        target = self.out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        self.written.append(rel)

    def page(self, template: str, lang: str, path: str, rel: str = "",
             only: list[str] | None = None, **context) -> None:
        def t(key: str, **values) -> str:
            return i18n.t(lang, key, **values)

        alternates = [(i18n.HTML_LANG[other], self.url(other, path))
                      for other in (only or self.langs)]  # only the versions there are
        html = self.env.get_template(template).render(
            lang=lang, t=t, val=lambda text: i18n.value(lang, text), prefix=i18n.prefix(lang), path=path, canonical=self.url(lang, path),
            alternates=alternates, default_url=self.url("en", path), langs=only or self.langs,
            socials=self.socials, totals=self.data.totals, twitch_embed=self.twitch_embed, kick_embed=self.kick_embed,
            **context)
        rel = rel or f"{i18n.prefix(lang).lstrip('/')}/{path}index.html".lstrip("/")
        self.write(rel, html)

    def assets(self, fonts_dir: Path) -> dict[str, str]:
        """CSS, JS, fonts, the share image and the players' photos; each
        player's photo path on the site."""
        assets = self.out / "assets"
        (assets / "fonts").mkdir(parents=True, exist_ok=True)
        for name in ("site.css", "site.js", "ladder.js"):
            shutil.copyfile(HERE / "static" / name, assets / name)
            self.written.append(f"assets/{name}")
        fonts = HERE / "static" / "fonts"  # WOFF2 of branding/source/fonts (a third the size)
        for font in sorted(fonts.glob("*.woff2")) + sorted(fonts.glob("OFL*.txt")):
            shutil.copyfile(font, assets / "fonts" / font.name)
            self.written.append(f"assets/fonts/{font.name}")
        for folder in ("mods", "ladder"):
            shutil.copytree(HERE / "static" / folder, assets / folder)
            self.written += [f"assets/{folder}/{f.name}" for f in sorted((assets / folder).iterdir())]
        from propovcs2site.countries import iso

        flags = HERE / "static" / "flags"  # flag-icons (MIT): the players' countries only
        codes = sorted({iso(p.country) for p in self.data.players} - {""})
        if codes:
            (assets / "flags").mkdir(exist_ok=True)
            shutil.copyfile(flags / "LICENSE", assets / "flags" / "LICENSE")
            for code in codes:
                if (flags / f"{code}.svg").is_file():
                    shutil.copyfile(flags / f"{code}.svg", assets / "flags" / f"{code}.svg")
                    self.written.append(f"assets/flags/{code}.svg")
        logo = fonts_dir.parents[1] / "avatar-800.png"
        if logo.is_file():
            self.icons(logo)
        share = fonts_dir.parents[1] / "social-preview-1600x800.png"
        if share.is_file():
            shutil.copyfile(share, assets / "og.png")
            self.written.append("assets/og.png")
        photos = {}
        for player in self.data.players:
            source = Path(player.photo) if player.photo else None
            if source is None or not source.is_file():
                continue
            rel = f"assets/players/{player.slug}{source.suffix.lower() or '.jpg'}"
            (self.out / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, self.out / rel)
            self.written.append(rel)
            photos[player.slug] = "/" + rel
        return photos

    def team_logos(self, players: list[PlayerPage], photos: dict[str, str],
                   folder: Path | None) -> dict[str, str]:
        """Slug -> the team's logo on the site, for each player with no photo
        whose team has one in the laptop's logos folder (cs2pov.video.logos)."""
        from propovcs2site.compat import logo_file

        found: dict[str, str] = {}
        for player in players:
            if player.slug in photos or not player.team.strip() or folder is None:
                continue
            source = logo_file(folder, player.team)
            if not source.is_file():
                continue
            rel = f"assets/teams/{source.name}"
            if not (self.out / rel).is_file():
                (self.out / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, self.out / rel)
                self.written.append(rel)
            found[player.slug] = "/" + rel
        return found

    def feed_logos(self, players: list[PlayerPage], folder: Path | None) -> None:
        """The teams' logos the pages use (the feed's logos/ folder) into assets/teams/."""
        for name in sorted({p.team_logo for p in players if p.team_logo}):
            source = folder / name if folder else None
            if source is None or not source.is_file():
                continue
            (self.out / "assets" / "teams").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, self.out / "assets" / "teams" / name)
            self.written.append(f"assets/teams/{name}")

    def write_cfg(self, player: PlayerPage) -> None:
        """players/<slug>/<slug>.cfg, in English (the game's console is)."""
        from propovcs2site.cfg import cfg_text

        today = datetime.now(UTC).timestamp()
        self.write(f"players/{player.slug}/{player.slug}.cfg",
                   cfg_text(player, self.base, human_date(today),
                            human_date(player.code_source[1]),
                            human_date(player.commands_source[1])))

    def trophies(self, players: list[PlayerPage], folder: Path | None) -> set[str]:
        """The trophy pictures the pages use, copied from the laptop's folder."""
        kept = set()
        wanted = {t.get("file") for p in players for t in p.hltv.get("trophies", [])}
        for name in sorted(w for w in wanted if w):
            source = folder / name if folder else None
            if source is None or not source.is_file():
                continue
            target = self.out / "assets" / "trophies" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            self.written.append(f"assets/trophies/{name}")
            kept.add(name)
        return kept

    def icons(self, logo: Path) -> None:
        """favicon.ico (the yellow disc, round) and the phone icons, from the avatar."""
        from PIL import Image, ImageDraw

        square = Image.open(logo).convert("RGBA")
        mask = Image.new("L", square.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, *square.size), fill=255)
        disc = square.copy()
        disc.putalpha(mask)
        disc.resize((48, 48), Image.LANCZOS).save(self.out / "favicon.ico",
                                                  sizes=[(16, 16), (32, 32), (48, 48)])
        disc.resize((192, 192), Image.LANCZOS).save(self.out / "assets" / "icon-192.png")
        square.convert("RGB").resize((180, 180), Image.LANCZOS).save(
            self.out / "assets" / "apple-touch-icon.png")
        self.written += ["favicon.ico", "assets/icon-192.png", "assets/apple-touch-icon.png"]

    def sitemap(self, paths: list[str], single: list[str] = ()) -> None:
        """Every page in every language, and `single` site paths (one language each)."""
        rows = [f"<url><loc>{self.base}/{path}</loc></url>" for path in single]
        for path in paths:
            links = "".join(f'<xhtml:link rel="alternate" hreflang="{i18n.HTML_LANG[o]}" '
                            f'href="{self.url(o, path)}"/>' for o in self.langs)
            for lang in self.langs:
                rows.append(f"<url><loc>{self.url(lang, path)}</loc>{links}</url>")
        self.write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
                   '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                   'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows)
                   + "\n</urlset>\n")
        self.write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {self.base}/sitemap.xml\n")
        self.write("CNAME", self.cfg.domain + "\n")
        self.write("README.md", README.format(domain=self.cfg.domain))


# The repo's README: written with the site, because publishing replaces every
# file in the Pages repo with the built ones.
README = """# Pro POV CS2: website

Source of [{domain}](https://{domain}/), the website of the
[Pro POV CS2](https://www.youtube.com/@Pro.POV.CS2) channel: crosshair codes,
sensitivity, video settings and gear of CS2 pros, ready to copy, and their POVs.

Every file here is generated by GitHub Actions from the repo jparedesDS/propovcs2-web.

## ❤️ Support

If the site is useful to you, you can support my work on Ko-fi or Buy Me a Coffee ☕

<a href="https://ko-fi.com/jparedesds" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=6" alt="Support me on Ko-fi" width="222"/></a> <a href="https://buymeacoffee.com/jparedesds" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" width="200"/></a>

---

<div align="center">
  <sub>Built and maintained by <a href="https://jparedesds.com/">jparedesDS.com</a> · <a href="https://huggingface.co/jparedesDS">Hugging Face</a> · <a href="https://github.com/jparedesDS">GitHub</a></sub>
</div>
"""


# What static/ladder.js says; the errors have the names the service gives them.
LADDER_SAYS = ("empty", "table_down", "sending", "done", "not_best", "review", "pro", "bad_code",
               "used", "impossible", "bad_name", "slow", "down")


def build(data: SiteData, cfg: SiteConfig, out: Path, fonts_dir: Path,
          links: list[str] | tuple[str, ...] = (), trophies_dir: Path | None = None,
          logos_dir: Path | None = None) -> list[str]:
    """Write the whole site into `out` (replaced as a whole); the site-relative
    paths written. `links`: youtube.links, the networks' buttons."""
    out = Path(out)
    work = out.with_name(out.name + ".building")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    site = _Site(data, cfg, work, list(links))
    site.assets(fonts_dir)
    site.feed_logos(data.players, logos_dir)
    players = data.players
    figures = summaries(players)
    daily = next((p for p in players if p.slug == data.daily), None) if data.daily else None
    gear = gear_summary(players)
    # Home's changes: each player's newest one, not one player's four times.
    news = list({norm(c.name): c for c in reversed(data.changes)}.values())
    news.sort(key=lambda c: -c.at)
    for lang in site.langs:
        common = {"players": players, "changes": data.changes, "news": news}
        site.page("home.html", lang, "", nav="players", teams=data.teams, daily=daily,
                  daily_pov=data.daily_pov, show_live=True,
                  latest=latest_povs(players, data.daily if data.daily_pov else ""),
                  countries=sorted({p.country for p in players if p.country},
                                   key=lambda c: countries_name(c, lang)), **common)
        site.page("crosshairs.html", lang, "crosshairs/", nav="crosshairs", figures=figures,
                  shown=[p for p in players if p.crosshair_code or p.crosshair], **common)
        site.page("gear.html", lang, "gear/", nav="gear", gear=gear,
                  with_gear=sum(bool(p.gear) for p in players), **common)
        site.page("videos.html", lang, "videos/", nav="videos",
                  povs=sorted((v for p in players for v in p.povs), key=lambda v: -v.published)[:24],
                  by_steam=_owners(players), **common)
        site.page("mods.html", lang, "mods/", nav="mods", mods=MODS, mods_author=AUTHOR_URL, **common)
        site.page("ladder.html", lang, "ladder/", nav="ladder", lab=MODS[0],
                  ladder_url=cfg.ladder_url.rstrip("/"),
                  ladder_texts={key: i18n.t(lang, "ladder_say_" + key) for key in LADDER_SAYS}, **common)
        for player in players:
            updated = max(player.code_source[1], player.commands_source[1], player.last_pov)
            site.page("player.html", lang, f"players/{player.slug}/", nav="players", p=player,
                      updated=updated, empty=empty_page(player),
                      texts=page_texts(player, lambda key, **values: i18n.t(lang, key, **values),
                                       human_date(updated, lang)), **common)
        for path, target in REDIRECTS.items():
            site.page("redirect.html", lang, path, target=f"{i18n.prefix(lang)}/{target}")
        for team in data.teams:
            if team.slug:
                site.page("redirect.html", lang, f"teams/{team.slug}/",
                          target=f"{i18n.prefix(lang)}/?team={quote_plus(team.name)}")
    for player in players:
        site.write_cfg(player)
    paths = ["", "crosshairs/", "gear/", "videos/"] + ([] if MODS[0].waiting else ["mods/", "ladder/"])
    paths += [f"players/{p.slug}/" for p in players if not empty_page(p)]
    site.page("404.html", "en", "", rel="404.html", players=players)
    privacy = ["privacy/"] + (["es/privacy/"] if "es" in site.langs else [])
    for path in privacy:  # English, and Spanish (the owner's): other languages link to English
        site.page("privacy.html", "es" if path.startswith("es/") else "en", "privacy/",
                  rel=path + "index.html", only=[p[:2] if p != "privacy/" else "en"
                                                  for p in privacy], players=players)
    site.sitemap(paths, single=privacy)
    # The laptop's index of the players' pages (cs2pov.site.index): its links, and the
    # date it checks to warn when the website stops updating.
    site.write("players.json", json.dumps(
        {"generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
         "players": {p.name: f"/players/{p.slug}/" for p in players},
         "problems": problems(data)},
        ensure_ascii=False, sort_keys=True))
    shutil.rmtree(out, ignore_errors=True)
    try:
        work.replace(out)
    except OSError:  # Windows: the folder is open somewhere (a local server): copy
        shutil.copytree(work, out, dirs_exist_ok=True)
        shutil.rmtree(work, ignore_errors=True)
    return site.written
