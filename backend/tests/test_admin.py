import asyncio
import time

import pytest
from starlette.requests import Request

from app.admin import _session_token, _session_username, admin_analytics
from app.metrics import MetricsService


def _request_with_cookie(token: str) -> Request:
    return Request({
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": "/api/admin/analytics",
        "raw_path": b"/api/admin/analytics",
        "query_string": b"",
        "headers": [(b"cookie", f"awrlod_admin_session={token}".encode())],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    })


def test_admin_session_requires_valid_signature_and_expiry(monkeypatch):
    monkeypatch.setenv("AWRLOD_ADMIN_USERNAME", "owner")
    monkeypatch.setenv("AWRLOD_ADMIN_SESSION_SECRET", "s" * 48)
    valid = _session_token("owner", int(time.time()) + 300)
    assert _session_username(_request_with_cookie(valid)) == "owner"

    with pytest.raises(Exception):
        _session_username(_request_with_cookie(valid + "tampered"))

    expired = _session_token("owner", int(time.time()) - 1)
    with pytest.raises(Exception):
        _session_username(_request_with_cookie(expired))


def test_admin_analytics_returns_aggregates_only(monkeypatch, tmp_path):
    monkeypatch.setenv("AWRLOD_ADMIN_USERNAME", "owner")
    monkeypatch.setenv("AWRLOD_ADMIN_SESSION_SECRET", "s" * 48)
    monkeypatch.setenv("AWRLOD_METRICS_DB_PATH", str(tmp_path / "metrics.sqlite3"))
    monkeypatch.setenv("AWRLOD_JOB_DB_PATH", str(tmp_path / "jobs.sqlite3"))
    monkeypatch.setenv("AWRLOD_TEMP_STORAGE", str(tmp_path / "media"))

    metrics = MetricsService.from_environment()
    metrics.record("page_load")
    metrics.record("search_success", "youtube")
    metrics.record("download_success", "youtube", "1080p")
    metrics.record("download_format", "youtube", "mp4")
    metrics.record("download_bytes", "all", "delivered", value=123456)

    token = _session_token("owner", int(time.time()) + 300)
    payload = asyncio.run(admin_analytics(_request_with_cookie(token), days=7))

    assert payload["summary"]["page_views"] == 1
    assert payload["summary"]["searches"] == 1
    assert payload["summary"]["downloads"] == 1
    assert payload["summary"]["delivered_bytes"] == 123456
    assert payload["summary"]["delivered_files"] == 1
    assert payload["quality"] == [{"name": "1080p", "downloads": 1}]
    assert payload["formats"] == [{"name": "MP4", "downloads": 1}]
    assert payload["privacy"]["mode"] == "aggregate_only"
    assert payload["privacy"]["event_level_records"] is False
    assert "jobs" not in payload["privacy"]
