from starlette.requests import Request

from app.main import geo_from_request
from app.metrics import MetricsService


def make_request(headers: dict[str, str]) -> Request:
    raw_headers = [(key.lower().encode("latin-1"), value.encode("latin-1")) for key, value in headers.items()]
    return Request({
        "type": "http",
        "http_version": "1.1",
        "method": "POST",
        "scheme": "https",
        "path": "/",
        "raw_path": b"/",
        "query_string": b"",
        "headers": raw_headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 443),
    })


def test_geo_requires_authenticated_next_proxy(monkeypatch):
    monkeypatch.setenv("AWRLOD_GEO_PROXY_SECRET", "geo-proxy-secret-that-is-at-least-32-bytes")
    request = make_request({"cf-ipcountry": "ET", "cf-ipcity": "Addis Ababa"})
    assert geo_from_request(request) is None

    request = make_request({
        "x-awrlod-geo-proxy-token": "incorrect-secret",
        "cf-ipcountry": "ET",
        "cf-ipcity": "Addis Ababa",
    })
    assert geo_from_request(request) is None


def test_geo_accepts_only_authenticated_cloudflare_headers(monkeypatch):
    secret = "geo-proxy-secret-that-is-at-least-32-bytes"
    monkeypatch.setenv("AWRLOD_GEO_PROXY_SECRET", secret)
    request = make_request({
        "x-awrlod-geo-proxy-token": secret,
        "cf-ipcountry": "et",
        "cf-ipcity": "Addis%20Ababa",
        "x-geo-country": "US",
        "x-city": "New York",
    })
    assert geo_from_request(request) == ("ET", "Addis Ababa")


def test_geo_ignores_unknown_country_and_untrusted_geo_headers(monkeypatch):
    secret = "geo-proxy-secret-that-is-at-least-32-bytes"
    monkeypatch.setenv("AWRLOD_GEO_PROXY_SECRET", secret)
    request = make_request({
        "x-awrlod-geo-proxy-token": secret,
        "x-geo-country": "ET",
        "x-geo-city": "Addis Ababa",
    })
    assert geo_from_request(request) is None

    request = make_request({
        "x-awrlod-geo-proxy-token": secret,
        "cf-ipcountry": "XX",
        "cf-ipcity": "Unknown",
    })
    assert geo_from_request(request) is None


def test_geographic_breakdowns_report_visits_not_unique_people(tmp_path):
    metrics = MetricsService(str(tmp_path / "metrics.sqlite3"))
    moment = 1_800_000_000
    metrics.record("geo_country", "visit", "ET", value=1, now_epoch=moment)
    metrics.record("geo_city", "visit", "ET|Addis Ababa", value=1, now_epoch=moment)
    metrics.record("geo_country", "search", "ET", value=1, now_epoch=moment)
    metrics.record("geo_city", "search", "ET|Addis Ababa", value=1, now_epoch=moment)
    metrics.record("geo_country", "download", "ET", value=2, now_epoch=moment)
    metrics.record("geo_city", "download", "ET|Addis Ababa", value=2, now_epoch=moment)

    country = metrics.geo_country_breakdown(days=1, now_epoch=moment)[0]
    city = metrics.geo_city_breakdown(days=1, now_epoch=moment)[0]
    assert country == {"code": "ET", "visits": 1, "searches": 1, "downloads": 2}
    assert city == {"country": "ET", "city": "Addis Ababa", "visits": 1, "searches": 1, "downloads": 2}
