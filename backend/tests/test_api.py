import asyncio

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_platform_list_keeps_all_targets_visible():
    from app.adapters.registry import adapter_registry

    response = client.get("/api/v1/platforms")
    assert response.status_code == 200
    platforms = response.json()["platforms"]
    assert {item["id"] for item in platforms} == {
        "youtube", "tiktok", "instagram", "facebook", "x"
    }
    for item in platforms:
        expected = "available" if adapter_registry.is_available(item["id"]) else "unavailable"
        assert item["integration_status"] == expected


def test_inspect_recognizes_youtube_without_fetching():
    from app.adapters.registry import adapter_registry

    response = client.post(
        "/api/v1/inspect",
        json={"url": "https://youtu.be/dQw4w9WgXcQ"},
    )
    assert response.status_code == 200
    assert response.json()["platform"] == "youtube"
    expected = "available" if adapter_registry.is_available("youtube") else "unavailable"
    assert response.json()["integration_status"] == expected


def test_inspect_rejects_http():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "http://youtube.com/watch?v=example"},
    )
    assert response.status_code == 422


def test_inspect_rejects_spoofed_domain():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "https://youtube.com.attacker.example/video"},
    )
    assert response.status_code == 422


def test_inspect_rejects_ip_literal():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "https://127.0.0.1/video"},
    )
    assert response.status_code == 422


def test_inspect_rejects_credentials():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "https://user:pass@youtube.com/watch?v=example"},
    )
    assert response.status_code == 422


def test_inspect_rejects_unknown_fields():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "https://youtube.com/watch?v=example", "extra": "no"},
    )
    assert response.status_code == 422


def test_api_responses_include_defensive_headers():
    response = client.get("/api/v1/health")
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_inspect_rejects_oversized_request_body():
    response = client.post(
        "/api/v1/inspect",
        content=b'{"url":"' + (b"a" * 33000) + b'"}',
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["detail"]["message"] == "Your request is too large."


def test_platform_status_reflects_registered_adapter_state(monkeypatch):
    from app.adapters.registry import adapter_registry

    monkeypatch.setattr(
        adapter_registry,
        "is_available",
        lambda platform_id: platform_id == "youtube",
    )
    response = client.get("/api/v1/platforms")
    assert response.status_code == 200
    statuses = {
        item["id"]: item["integration_status"]
        for item in response.json()["platforms"]
    }
    assert statuses["youtube"] == "available"
    assert statuses["tiktok"] == "unavailable"


def test_search_returns_unavailable_when_no_adapter_is_registered(monkeypatch):
    from app.adapters.registry import adapter_registry

    monkeypatch.setattr(adapter_registry, "get", lambda _platform_id: None)
    response = client.post(
        "/api/v1/search",
        json={"url": "https://youtu.be/dQw4w9WgXcQ"},
    )
    assert response.status_code == 503
    assert "platform" in response.json()["detail"]["message"].lower()


def test_search_returns_metadata_and_only_adapter_formats(monkeypatch, tmp_path):
    from app.adapters.base import MediaFormat, VideoMetadata
    from app.adapters.registry import adapter_registry

    class FakeAdapter:
        platform_id = "youtube"

        async def get_metadata(self, canonical_url):
            assert canonical_url == "https://youtu.be/dQw4w9WgXcQ"
            return VideoMetadata(
                platform="youtube",
                source_id="dQw4w9WgXcQ",
                title="Example video",
                thumbnail_url="https://cdn.example.test/thumb.jpg",
                duration_seconds=90,
                creator_name="Example creator",
            )

        async def get_formats(self, canonical_url):
            return [
                MediaFormat(
                    format_id="video-1080",
                    container="mp4",
                    video_codec="h264",
                    audio_codec="aac",
                    width=1920,
                    height=1080,
                    bitrate_kbps=4000,
                    file_size_bytes=123456,
                    has_video=True,
                    has_audio=True,
                )
            ]

        async def create_download_asset(self, canonical_url, format_id):
            raise AssertionError("Search must not create a download asset")

        async def close(self):
            return None

    monkeypatch.setenv("AWRLOD_QUOTA_HMAC_SECRET", "test-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_QUOTA_DB_PATH", str(tmp_path / "quota.sqlite3"))
    monkeypatch.setattr(adapter_registry, "get", lambda platform_id: FakeAdapter())
    response = client.post(
        "/api/v1/search",
        json={"url": "https://youtu.be/dQw4w9WgXcQ"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["metadata"]["title"] == "Example video"
    assert payload["metadata"]["duration_seconds"] == 90
    assert payload["formats"][0]["height"] == 1080
    assert payload["formats"][0]["format_id"] == "video-1080"


def test_search_rejects_adapter_platform_mismatch(monkeypatch, tmp_path):
    from app.adapters.base import VideoMetadata
    from app.adapters.registry import adapter_registry

    class FakeAdapter:
        async def get_metadata(self, canonical_url):
            return VideoMetadata(
                platform="tiktok",
                source_id="wrong",
                title="Wrong platform",
                thumbnail_url=None,
                duration_seconds=None,
            )

        async def get_formats(self, canonical_url):
            return []

    monkeypatch.setenv("AWRLOD_QUOTA_HMAC_SECRET", "test-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_QUOTA_DB_PATH", str(tmp_path / "quota.sqlite3"))
    monkeypatch.setattr(adapter_registry, "get", lambda platform_id: FakeAdapter())
    response = client.post(
        "/api/v1/search",
        json={"url": "https://youtu.be/dQw4w9WgXcQ"},
    )
    assert response.status_code == 502
    assert "unexpected" in response.json()["detail"]["message"].lower()


def test_search_maps_adapter_timeout_to_gateway_timeout(monkeypatch, tmp_path):
    from app.adapters.registry import adapter_registry

    class SlowAdapter:
        async def get_metadata(self, canonical_url):
            await asyncio.sleep(0.05)

        async def get_formats(self, canonical_url):
            await asyncio.sleep(0.05)

    monkeypatch.setenv("AWRLOD_QUOTA_HMAC_SECRET", "test-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_QUOTA_DB_PATH", str(tmp_path / "quota.sqlite3"))
    monkeypatch.setattr(adapter_registry, "get", lambda platform_id: SlowAdapter())
    monkeypatch.setattr("app.main.asyncio.wait_for", lambda awaitable, timeout: _raise_timeout(awaitable))
    response = client.post(
        "/api/v1/search",
        json={"url": "https://youtu.be/dQw4w9WgXcQ"},
    )
    assert response.status_code == 504


async def _raise_timeout(awaitable):
    awaitable.cancel()
    raise TimeoutError()


def test_search_enforces_daily_quota_before_calling_adapter(monkeypatch):
    from app.adapters.registry import adapter_registry

    class DeniedQuota:
        def consume_search(self, ip_address, browser_token):
            assert ip_address
            assert browser_token == "browser-token-0000001"
            return type("Result", (), {
                "allowed": False, "used": 20, "limit": 20, "remaining": 0
            })()

    class NeverCalledAdapter:
        async def get_metadata(self, canonical_url):
            raise AssertionError("Quota must reject before provider call")

        async def get_formats(self, canonical_url):
            raise AssertionError("Quota must reject before provider call")

    monkeypatch.setattr("app.main.QuotaService.from_environment", lambda: DeniedQuota())
    monkeypatch.setattr(adapter_registry, "get", lambda platform_id: NeverCalledAdapter())
    response = client.post(
        "/api/v1/search",
        json={"url": "https://youtu.be/dQw4w9WgXcQ"},
        headers={"X-Awrlod-Client-Token": "browser-token-0000001"},
    )
    assert response.status_code == 429
    assert response.headers["retry-after"] == "86400"



def test_untrusted_forwarded_ip_header_is_ignored(monkeypatch):
    from types import SimpleNamespace
    from app.main import resolve_client_ip

    monkeypatch.setenv("AWRLOD_TRUSTED_PROXY_IPS", "10.0.0.5")
    request = SimpleNamespace(
        client=SimpleNamespace(host="198.51.100.20"),
        headers={"x-real-ip": "203.0.113.77"},
    )
    assert resolve_client_ip(request) == "198.51.100.20"


def test_trusted_proxy_forwarded_ip_is_used(monkeypatch):
    from types import SimpleNamespace
    from app.main import resolve_client_ip

    monkeypatch.setenv("AWRLOD_TRUSTED_PROXY_IPS", "10.0.0.5")
    request = SimpleNamespace(
        client=SimpleNamespace(host="10.0.0.5"),
        headers={"x-real-ip": "203.0.113.77", "x-forwarded-for": "198.51.100.99"},
    )
    assert resolve_client_ip(request) == "203.0.113.77"


def test_malformed_forwarded_ip_falls_back_to_trusted_peer(monkeypatch):
    from types import SimpleNamespace
    from app.main import resolve_client_ip

    monkeypatch.setenv("AWRLOD_TRUSTED_PROXY_IPS", "10.0.0.5")
    request = SimpleNamespace(
        client=SimpleNamespace(host="10.0.0.5"),
        headers={"x-real-ip": "not-an-ip"},
    )
    assert resolve_client_ip(request) == "10.0.0.5"


def test_download_creation_is_unavailable_without_a_permitted_adapter(monkeypatch):
    from app.adapters.registry import adapter_registry
    monkeypatch.setattr(adapter_registry, "get", lambda _platform: None)
    response = client.post(
        "/api/v1/downloads",
        json={"url": "https://youtu.be/dQw4w9WgXcQ", "format_id": "720p"},
    )
    assert response.status_code == 503
    assert "platform" in response.json()["detail"]["message"].lower()


def test_job_status_requires_browser_session():
    response = client.get("/api/v1/jobs/12345678-1234-1234-1234-123456789012")
    assert response.status_code == 400


def test_signed_download_endpoint_rejects_invalid_token():
    response = client.get("/api/v1/downloads/not-a-valid-token")
    assert response.status_code == 404


def test_download_job_api_queues_tracks_and_delivers_completed_file(monkeypatch, tmp_path):
    import time
    from cryptography.fernet import Fernet

    from app.adapters.base import MediaFormat, VideoMetadata
    from app.adapters.registry import adapter_registry
    from app.jobs import JobStore

    encryption_key = Fernet.generate_key().decode()
    browser_token = "browser-token-for-api-test-0001"
    media_root = tmp_path / "media"
    media_root.mkdir()
    monkeypatch.setenv("AWRLOD_QUOTA_HMAC_SECRET", "test-quota-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_QUOTA_DB_PATH", str(tmp_path / "quotas.sqlite3"))
    monkeypatch.setenv("AWRLOD_JOB_OWNER_SECRET", "test-owner-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_DOWNLOAD_TOKEN_SECRET", "test-download-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_JOB_ENCRYPTION_KEY", encryption_key)
    monkeypatch.setenv("AWRLOD_JOB_DB_PATH", str(tmp_path / "jobs.sqlite3"))
    monkeypatch.setenv("AWRLOD_TEMP_STORAGE", str(media_root))

    class FakeAdapter:
        platform_id = "youtube"

        async def get_metadata(self, canonical_url):
            return VideoMetadata(platform="youtube", source_id="dQw4w9WgXcQ", title="Test video", thumbnail_url=None, duration_seconds=90)

        async def get_formats(self, canonical_url):
            return [MediaFormat(
                format_id="mp4-720", container="mp4", video_codec="h264",
                audio_codec="aac", width=1280, height=720, bitrate_kbps=1800,
                file_size_bytes=12, has_video=True, has_audio=True,
            )]

    monkeypatch.setattr(adapter_registry, "get", lambda platform_id: FakeAdapter())
    response = client.post(
        "/api/v1/downloads",
        json={"url": "https://youtu.be/dQw4w9WgXcQ", "format_id": "mp4-720"},
        headers={"X-Awrlod-Client-Token": browser_token},
    )
    assert response.status_code == 202
    duplicate = client.post(
        "/api/v1/downloads",
        json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "format_id": "mp4-720"},
        headers={"X-Awrlod-Client-Token": browser_token},
    )
    assert duplicate.status_code == 409
    job_id = response.json()["job_id"]
    store = JobStore(str(tmp_path / "jobs.sqlite3"), encryption_key)
    now = time.time()
    claimed = store.claim_next("test-worker", now=now)
    assert claimed is not None and claimed.id == job_id
    assert claimed.selected_height == 720
    file_path = media_root / f"{job_id}.media"
    file_path.write_bytes(b"authorized video bytes")
    assert store.complete(
        job_id, "test-worker", file_path=str(file_path), file_name="clip.mp4",
        content_type="video/mp4", file_size_bytes=file_path.stat().st_size, now=now + 1,
    )

    status = client.get(
        f"/api/v1/jobs/{job_id}",
        headers={"X-Awrlod-Client-Token": browser_token},
    )
    assert status.status_code == 200
    download_url = status.json()["download_url"]
    assert download_url.startswith("/api/v1/downloads/")

    delivered = client.get(download_url)
    assert delivered.status_code == 200
    assert delivered.content == b"authorized video bytes"
    assert "attachment" in delivered.headers["content-disposition"]
    assert not file_path.exists()


def test_bulk_download_queues_one_job_and_reserves_each_video(monkeypatch, tmp_path):
    import json
    import time
    from cryptography.fernet import Fernet
    from app.adapters.base import MediaFormat, VideoMetadata
    from app.adapters.registry import adapter_registry
    from app.jobs import JobStore

    browser_token = "browser-token-for-bulk-test-0001"
    encryption_key = Fernet.generate_key().decode()
    monkeypatch.setenv("AWRLOD_QUOTA_HMAC_SECRET", "test-quota-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_QUOTA_DB_PATH", str(tmp_path / "quotas.sqlite3"))
    monkeypatch.setenv("AWRLOD_JOB_OWNER_SECRET", "test-owner-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_JOB_ENCRYPTION_KEY", encryption_key)
    monkeypatch.setenv("AWRLOD_JOB_DB_PATH", str(tmp_path / "jobs.sqlite3"))

    class FakeAdapter:
        async def get_metadata(self, canonical_url):
            return VideoMetadata(platform="youtube", source_id=canonical_url.rsplit("/", 1)[-1], title="Batch video", thumbnail_url=None, duration_seconds=60)
        async def get_formats(self, canonical_url):
            return [MediaFormat(format_id="mp4-720", container="mp4", video_codec="h264", audio_codec="aac", width=1280, height=720, bitrate_kbps=1000, file_size_bytes=100, has_video=True, has_audio=True)]

    monkeypatch.setattr(adapter_registry, "get", lambda _platform: FakeAdapter())
    response = client.post("/api/v1/bulk-downloads", json={"items": [
        {"url": "https://youtu.be/video000001", "format_id": "mp4-720"},
        {"url": "https://youtu.be/video000002", "format_id": "mp4-720"},
    ]}, headers={"X-Awrlod-Client-Token": browser_token})
    assert response.status_code == 202
    store = JobStore(str(tmp_path / "jobs.sqlite3"), encryption_key)
    claimed = store.claim_next("bulk-test-worker", now=time.time())
    assert claimed is not None
    assert claimed.platform == "__bulk__"
    payload = json.loads(claimed.canonical_url)
    assert len(payload) == 2
    assert payload[0]["height"] == 720
    assert len(claimed.quota_reservation_id.split(",")) == 2


def test_bulk_download_rejects_duplicate_links(monkeypatch):
    from app.adapters.registry import adapter_registry
    monkeypatch.setattr(adapter_registry, "get", lambda _platform: object())
    response = client.post("/api/v1/bulk-downloads", json={"items": [
        {"url": "https://youtu.be/video000001", "format_id": "a"},
        {"url": "https://youtu.be/video000001", "format_id": "a"},
    ]}, headers={"X-Awrlod-Client-Token": "browser-token-for-bulk-test-0001"})
    assert response.status_code == 422
    assert "same link" in response.json()["detail"]["message"].lower()


def test_bulk_quota_reservations_roll_back_when_later_item_hits_limit(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from cryptography.fernet import Fernet
    from app.adapters.base import MediaFormat, VideoMetadata
    from app.adapters.registry import adapter_registry

    monkeypatch.setenv("AWRLOD_JOB_OWNER_SECRET", "test-owner-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_JOB_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("AWRLOD_JOB_DB_PATH", str(tmp_path / "jobs.sqlite3"))
    monkeypatch.setenv("AWRLOD_QUOTA_HMAC_SECRET", "test-quota-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_QUOTA_DB_PATH", str(tmp_path / "quotas.sqlite3"))

    class FakeAdapter:
        async def get_metadata(self, canonical_url):
            return VideoMetadata(platform="youtube", source_id=canonical_url.rsplit("/", 1)[-1], title="Batch video", thumbnail_url=None, duration_seconds=60)
        async def get_formats(self, canonical_url):
            return [MediaFormat(format_id="f1", container="mp4", video_codec="h264", audio_codec="aac", width=1280, height=720, bitrate_kbps=1000, file_size_bytes=100, has_video=True, has_audio=True)]

    class FakeQuota:
        def __init__(self): self.calls = 0; self.released = []
        def reserve_download(self, ip, video_hash, token):
            self.calls += 1
            if self.calls == 1: return SimpleNamespace(status="reserved", reservation_id="reservation-1")
            return SimpleNamespace(status="limit_reached", reservation_id=None)
        def release_download(self, reservation_id): self.released.append(reservation_id); return True

    quota = FakeQuota()
    monkeypatch.setattr(adapter_registry, "get", lambda _platform: FakeAdapter())
    monkeypatch.setattr("app.main.QuotaService.from_environment", lambda: quota)
    response = client.post("/api/v1/bulk-downloads", json={"items": [
        {"url": "https://youtu.be/video000001", "format_id": "f1"},
        {"url": "https://youtu.be/video000002", "format_id": "f1"},
    ]}, headers={"X-Awrlod-Client-Token": "browser-token-for-bulk-test-0001"})
    assert response.status_code == 429
    assert quota.released == ["reservation-1"]

def test_page_view_endpoint_records_only_an_aggregate_counter(monkeypatch):
    calls = []
    monkeypatch.setattr("app.main._record_metric", lambda metric, *args, **kwargs: calls.append(metric))
    response = client.post("/api/v1/metrics/page-view")
    assert response.status_code == 204
    assert calls == ["page_load"]


def test_search_returns_clear_error_when_provider_has_no_downloadable_formats(monkeypatch, tmp_path):
    from app.adapters.base import VideoMetadata
    from app.adapters.registry import adapter_registry

    class MetadataOnlyAdapter:
        async def get_metadata(self, canonical_url):
            return VideoMetadata(
                platform="youtube",
                source_id="dQw4w9WgXcQ",
                title="Metadata-only video",
                thumbnail_url=None,
                duration_seconds=60,
            )

        async def get_formats(self, canonical_url):
            return []

    monkeypatch.setenv("AWRLOD_QUOTA_HMAC_SECRET", "test-secret-that-is-at-least-32-bytes")
    monkeypatch.setenv("AWRLOD_QUOTA_DB_PATH", str(tmp_path / "quota-empty-formats.sqlite3"))
    monkeypatch.setattr(adapter_registry, "get", lambda _platform_id: MetadataOnlyAdapter())

    response = client.post(
        "/api/v1/search",
        json={"url": "https://youtu.be/dQw4w9WgXcQ"},
    )

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert "didn't provide a downloadable format" in detail["message"]
    assert detail["category"] == "platform"



def test_unsupported_photo_or_post_url_is_reported_as_unsupported_content():
    from app.errors import UNSUPPORTED_CONTENT_TYPE, from_exception

    mapped = from_exception(Exception("Unsupported URL: https://www.tiktok.com/@creator/photo/123"))
    assert mapped == UNSUPPORTED_CONTENT_TYPE
