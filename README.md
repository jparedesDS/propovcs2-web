# propovcs2-web

Source of [propovcs2.com](https://propovcs2.com), the pros' CS2 settings and crosshairs, with
their POVs on the [Pro POV CS2](https://www.youtube.com/@Pro.POV.CS2) channel.

- `feed/`: written by the Pro POV CS2 laptop only (players, teams, POVs, the crosshair of the day).
- `propovcs2site/`: the generator (Python and Jinja) and its templates, in six languages.
- `.github/workflows/build.yml`: GitHub Actions builds the site from the feed every 3 hours and
  whenever the feed or the generator changes, and publishes it to GitHub Pages.
- `propovcs2site/collect/`: each build first reads the prosettings.net pages edited since their
  last read (its sitemap says which) and cybershoke.net's configs (daily for who has one), and
  keeps what changed. The crosshair shown is the newest one, from a match demo or cybershoke.net.

Build it locally: `pip install -r requirements.txt`, then
`python -m propovcs2site build --feed feed/feed.json --out _site`.
