"""python -m propovcs2site build --feed feed/feed.json --out _site [--config site.yaml]"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="propovcs2site", description="Build propovcs2.com")
    parser.add_argument("action", choices=["build"])
    parser.add_argument("--feed", default="feed/feed.json", help="the laptop's feed")
    parser.add_argument("--out", default="_site", help="folder to write the site to")
    parser.add_argument("--config", default=str(ROOT / "site.yaml"), help="the site's settings")
    args = parser.parse_args(argv)

    from propovcs2site.build import build
    from propovcs2site.compat import load_site_config
    from propovcs2site.feed_data import load

    feed_path = Path(args.feed)
    cfg, links = load_site_config(Path(args.config))
    data = load(json.loads(feed_path.read_text(encoding="utf-8")))
    written = build(data, cfg, Path(args.out), ROOT / "branding" / "source" / "fonts",
                    links=links, logos_dir=feed_path.parent / "logos")
    print(f"Site built in {args.out}: {len(written)} files, {len(data.players)} players")
    return 0


if __name__ == "__main__":
    sys.exit(main())
