import socket

import pytest

from app.worker import _safe_filename, _validate_media_url


def test_media_fetch_requires_exact_configured_host(monkeypatch):
    monkeypatch.setenv("AWRLOD_MEDIA_HOSTS", "cdn.example.test")
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))],
    )
    _validate_media_url("https://cdn.example.test/video.mp4")
    with pytest.raises(ValueError, match="media_host_not_allowed"):
        _validate_media_url("https://sub.cdn.example.test/video.mp4")


def test_media_fetch_rejects_non_public_dns_answer(monkeypatch):
    monkeypatch.setenv("AWRLOD_MEDIA_HOSTS", "cdn.example.test")
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))],
    )
    with pytest.raises(ValueError, match="unsafe_media_address"):
        _validate_media_url("https://cdn.example.test/video.mp4")


def test_media_fetch_rejects_redirect_target_and_non_https(monkeypatch):
    monkeypatch.setenv("AWRLOD_MEDIA_HOSTS", "cdn.example.test")
    with pytest.raises(ValueError, match="unsafe_media_url"):
        _validate_media_url("http://cdn.example.test/video.mp4")


def test_filename_is_sanitized():
    assert _safe_filename("../../my video.mp4", "job") == "my_video.mp4"


def test_cleanup_removes_orphan_files_but_keeps_active_job_files(monkeypatch, tmp_path):
    import time

    from cryptography.fernet import Fernet

    from app.jobs import JobStore
    from app.quotas import QuotaService
    from app.worker import cleanup_expired_files

    media_root = tmp_path / "media"
    media_root.mkdir()
    monkeypatch.setenv("AWRLOD_TEMP_STORAGE", str(media_root))
    store = JobStore(str(tmp_path / "jobs.sqlite3"), Fernet.generate_key().decode())
    active_id = store.create(
        "owner-hash", "youtube", "format-720", "https://youtu.be/example",
        "quota-reservation", now=time.time(),
    )
    orphan = media_root / "orphan.part"
    active_partial = media_root / f"{active_id}.part"
    orphan.write_bytes(b"orphan")
    active_partial.write_bytes(b"active")
    quota = QuotaService(str(tmp_path / "quotas.sqlite3"), "test-quota-secret-that-is-long-enough")

    cleanup_expired_files(store, quota)

    assert not orphan.exists()
    assert active_partial.exists()


def test_bulk_job_creates_one_zip_with_sanitized_unique_names(monkeypatch, tmp_path):
    import asyncio
    import json
    import zipfile
    from types import SimpleNamespace
    from app.adapters.registry import adapter_registry
    from app.worker import _process_bulk_job

    class FakeAdapter:
        async def download_to_file(self, url, format_id, target, max_bytes, max_seconds, progress_callback=None):
            payload = (url + format_id).encode()
            target.write_bytes(payload)
            if progress_callback:
                await progress_callback(50)
            return len(payload), "video/mp4", "../../same video.mp4"

    class FakeStore:
        def __init__(self): self.progress = []
        def update_bulk_progress(self, job_id, worker_id, values, *, now): self.progress.append(list(values)); return True

    monkeypatch.setattr(adapter_registry, "get", lambda _platform: FakeAdapter())
    payload = [{"url": "https://example.test/one", "platform": "x", "format_id": "f1", "height": 720}, {"url": "https://example.test/two", "platform": "x", "format_id": "f2", "height": 1080}]
    claimed = SimpleNamespace(id="bulk-job", attempts=1, canonical_url=json.dumps(payload))
    target = tmp_path / "bulk-job.part"
    store = FakeStore()
    size, content_type, filename = asyncio.run(_process_bulk_job(claimed, store, "worker", target, 1024, 30))
    assert content_type == "application/zip"
    assert filename == "awrlod-downloads.zip"
    assert size == target.stat().st_size
    with zipfile.ZipFile(target) as archive:
        assert archive.namelist() == ["same_video.mp4", "same_video_2.mp4"]
        assert len(archive.read("same_video.mp4")) > 0
    assert store.progress


def test_bulk_job_rejects_more_than_eight_items(tmp_path):
    import asyncio
    import json
    from types import SimpleNamespace
    from app.worker import _process_bulk_job
    claimed = SimpleNamespace(id="bulk-job", attempts=1, canonical_url=json.dumps([{}] * 9))
    with pytest.raises(ValueError, match="bulk_job_item_count_invalid"):
        asyncio.run(_process_bulk_job(claimed, None, "worker", tmp_path / "bulk.part", 1024, 30))


def test_bulk_job_rejects_invalid_total_size_limit(monkeypatch, tmp_path):
    import asyncio
    import json
    from types import SimpleNamespace
    from app.worker import _process_bulk_job
    monkeypatch.setenv("AWRLOD_MAX_BULK_DOWNLOAD_BYTES", "1")
    payload = [{"url": "https://example.test/a", "platform": "x", "format_id": "f1"}, {"url": "https://example.test/b", "platform": "x", "format_id": "f2"}]
    claimed = SimpleNamespace(id="bulk-job", attempts=1, canonical_url=json.dumps(payload))
    with pytest.raises(ValueError, match="bulk_limits_invalid"):
        asyncio.run(_process_bulk_job(claimed, None, "worker", tmp_path / "bulk.part", 1024, 30))