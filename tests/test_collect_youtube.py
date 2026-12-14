"""YouTube views with an API key (optional: without one, the feed's views)."""


class Response:
    def __init__(self, status, data=None):
        self.status_code, self._data = status, data or {}

    def json(self):
        return self._data


def test_fetch_views_batches_by_fifty():
    from propovcs2site.collect.youtube import fetch_views

    calls = []

    def get(url, params=None, timeout=None):
        calls.append(params["id"].split(","))
        return Response(200, {"items": [{"id": i, "statistics": {"viewCount": "17"}}
                                        for i in params["id"].split(",") if i != "gone"]})

    ids = [f"v{i}" for i in range(119)] + ["gone"]
    got = fetch_views(ids, "KEY", get=get)
    assert [len(c) for c in calls] == [50, 50, 20]
    assert got["v0"] == 17 and "gone" not in got and len(got) == 119


def test_fetch_views_on_error_is_empty():
    from propovcs2site.collect.youtube import fetch_views

    assert fetch_views(["v1"], "KEY", get=lambda *a, **k: Response(403)) == {}

    def broken(*a, **k):
        raise OSError("no network")

    assert fetch_views(["v1"], "KEY", get=broken) == {}
    assert fetch_views(["v1"], "", get=broken) == {}  # no key: nothing asked
