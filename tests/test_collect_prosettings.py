"""prosettings.net on GitHub Actions: the page, the socials, the Chrome fallback."""
from pathlib import Path

FIXTURE = (Path(__file__).parent / "fixtures" / "prosettings_donk.html").read_text(encoding="utf-8")
URL = "https://prosettings.net/players/donk/"


class Response:
    def __init__(self, status, text=""):
        self.status_code, self.text = status, text


def robots(allow=True):
    return "User-agent: *\n" + ("Allow: /\n" if allow else "Disallow: /players/\n")


def fake_get(status, allow=True, calls=None):
    def get(url, **kwargs):
        if calls is not None:
            calls.append(url)
        if url.endswith("/robots.txt"):
            return Response(200, robots(allow))
        return Response(status, FIXTURE if status == 200 else "")
    return get


def test_parse_page_reads_settings_cvars_and_gear():
    from propovcs2site.collect.prosettings import parse_page

    page = parse_page(FIXTURE, "donk")
    assert page["cvars"]["cl_crosshair_length"] == "2"
    assert page["settings"]["DPI"] == "800"
    assert "ZOWIE" in page["gear"]["Mouse"]
    assert parse_page(FIXTURE, "ZywOo") is None  # not his page


def test_socials_only_from_the_bio():
    from propovcs2site.collect.prosettings import parse_page

    assert parse_page(FIXTURE, "donk")["socials"] == {
        "x": "https://twitter.com/donk1337", "twitch": "https://www.twitch.tv/donk1437",
        "instagram": "https://www.instagram.com/donk1221",
        "steam": "https://steamcommunity.com/id/donkgojo/"}


def test_client_reads_a_page():
    from propovcs2site.collect.prosettings import Client

    assert Client(get=fake_get(200), sleep=lambda s: None).page(URL) == FIXTURE


def test_client_falls_back_to_chrome_on_403():
    from propovcs2site.collect.prosettings import Client

    rendered = []
    client = Client(get=fake_get(403), sleep=lambda s: None,
                    render=lambda url: rendered.append(url) or FIXTURE)
    assert client.page(URL) == FIXTURE and rendered == [URL]


def test_client_returns_none_when_both_fail():
    from propovcs2site.collect.prosettings import Client

    def broken(url):
        raise RuntimeError("no chrome")

    assert Client(get=fake_get(429), sleep=lambda s: None, render=broken).page(URL) is None


def test_client_respects_robots():
    from propovcs2site.collect.prosettings import Client

    calls, rendered = [], []
    client = Client(get=fake_get(200, allow=False, calls=calls), sleep=lambda s: None,
                    render=lambda url: rendered.append(url) or FIXTURE)
    assert client.page(URL) is None
    assert URL not in calls and rendered == []


def test_client_waits_between_pages():
    from propovcs2site.collect.prosettings import Client

    waits = []
    client = Client(get=fake_get(200), sleep=waits.append, clock=iter([0.0, 0.0, 3.0, 3.0]).__next__)
    client.page(URL)
    client.page(URL)
    assert waits == [7.0]  # 10 s between pages, 3 already gone


def test_parse_page_reads_the_advanced_video_settings():
    from propovcs2site.collect.prosettings import parse_page

    s = parse_page(FIXTURE, "donk")["settings"]
    assert s["Brightness"] == "93%"
    assert s["Display Mode"] == "Fullscreen"
    assert s["V-Sync"] == "Disabled"
    assert s["NVIDIA Reflex"] == "Disabled"
    assert s["NVIDIA G-Sync"] == "Disabled"
    assert s["Max FPS"] == "600"
