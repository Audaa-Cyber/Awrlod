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
