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
