"""python -m propovcs2site build --feed feed/feed.json --out _site [--data data/collected.json]
python -m propovcs2site collect --feed feed/feed.json --data data/collected.json"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def collect(args) -> int:
    """One collector run; always exits 0 (a failing source must not stop the build)."""
    import logging

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    from propovcs2site.collect import cybershoke, prosettings, youtube
    from propovcs2site.collect.run import collect as run
    from propovcs2site.collect.store import load_store, save_store

    feed = json.loads(Path(args.feed).read_text(encoding="utf-8"))
    data = load_store(Path(args.data))
    before = {k: dict(v.get("tried", {})) for k, v in data["players"].items()}
    client = prosettings.Client(render=prosettings.render_with_chrome)
    key = os.environ.get("YOUTUBE_API_KEY", "")
    changes = len(data["changes"])

    def page(url, name):
        html = client.page(url)
        return prosettings.parse_page(html, name) if html else None

    try:
        run(feed, data, time.time(), prosettings_page=page,
            cybershoke_config=lambda name, ids: cybershoke.fetch_config(
                name, ids, prosettings.render_with_chrome),
            views=lambda ids: youtube.fetch_views(ids, key), modified=client.modified,
            missing=youtube.missing,
            max_prosettings=args.max_prosettings, max_cybershoke=args.max_cybershoke)
    except Exception:  # never stop the build: what was read so far is kept
        logging.getLogger(__name__).exception("Collector run stopped early")
    finally:
        try:
            prosettings.close_chrome()
        except Exception:
            pass
    tried = {s: sum(1 for k, v in data["players"].items()
                    if v.get("tried", {}).get(s) != before.get(k, {}).get(s))
             for s in ("prosettings", "cybershoke")}
    saved = save_store(Path(args.data), data)
    print(f"prosettings {tried['prosettings']}, cybershoke {tried['cybershoke']}, "
          f"views {len(data['views'])}, gone videos {len(data.get('gone') or [])}, changes {len(data['changes']) - min(changes, len(data['changes']))}, "
          f"saved {'yes' if saved else 'no'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="propovcs2site", description="Build propovcs2.com")
    parser.add_argument("action", choices=["build", "collect"])
    parser.add_argument("--feed", default="feed/feed.json", help="the laptop's feed")
    parser.add_argument("--out", default="_site", help="build: folder to write the site to")
    parser.add_argument("--data", default="", help="the collector's store (data/collected.json)")
    parser.add_argument("--config", default=str(ROOT / "site.yaml"), help="the site's settings")
    parser.add_argument("--max-prosettings", type=int, default=12)
    parser.add_argument("--max-cybershoke", type=int, default=20)
    args = parser.parse_args(argv)
    if args.action == "collect":
        args.data = args.data or "data/collected.json"
        return collect(args)

    from propovcs2site.build import build
    from propovcs2site.collect.store import load_store
    from propovcs2site.compat import load_site_config
    from propovcs2site.feed_data import load

    feed_path = Path(args.feed)
    cfg, links = load_site_config(Path(args.config))
    collected = load_store(Path(args.data)) if args.data else None
    feed = json.loads(feed_path.read_text(encoding="utf-8"))
    data = load(feed, collected)
    written = build(data, cfg, Path(args.out), ROOT / "branding" / "source" / "fonts",
                    links=links, logos_dir=feed_path.parent / "logos")
    print(f"Site built in {args.out}: {len(written)} files, {len(data.players)} players")
    return 0


if __name__ == "__main__":
    sys.exit(main())
