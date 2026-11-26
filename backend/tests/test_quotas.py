from concurrent.futures import ThreadPoolExecutor

import pytest

from app.quotas import QuotaConfigurationError, QuotaService


def make_service(tmp_path):
    return QuotaService(str(tmp_path / "quotas.sqlite3"), "test-secret-that-is-at-least-32-bytes")


def test_requires_strong_hmac_secret(tmp_path):
    with pytest.raises(QuotaConfigurationError):
        QuotaService(str(tmp_path / "quota.sqlite3"), "too-short")


def test_search_limit_is_twenty_per_identity_per_utc_day(tmp_path):
    service = make_service(tmp_path)
    results = [
        service.consume_search("203.0.113.10", "browser-token-0000001", quota_day="2026-11-26")
        for _ in range(21)
    ]
    assert sum(item.allowed for item in results) == 20
    assert results[-1].remaining == 0


def test_different_browser_tokens_separate_shared_ip_users(tmp_path):
    service = make_service(tmp_path)
    first = service.consume_search("203.0.113.10", "browser-token-0000001")
    second = service.consume_search("203.0.113.10", "browser-token-0000002")
    assert first.used == second.used == 1


def test_download_duplicate_does_not_consume_another_slot(tmp_path):
    service = make_service(tmp_path)
    first = service.reserve_download("203.0.113.10", "provider-video-1")
    assert first.status == "reserved"
    assert service.complete_download(first.reservation_id)
    duplicate = service.reserve_download("203.0.113.10", "provider-video-1")
    assert duplicate.status == "already_downloaded"
    assert duplicate.used == 1


def test_failed_download_releases_quota_reservation(tmp_path):
    service = make_service(tmp_path)
    first = service.reserve_download("203.0.113.10", "provider-video-1")
    assert service.release_download(first.reservation_id)
    retry = service.reserve_download("203.0.113.10", "provider-video-1")
    assert retry.status == "reserved"


def test_concurrent_reservations_cannot_exceed_daily_limit(tmp_path):
    service = make_service(tmp_path)

    def reserve(index):
        return service.reserve_download("203.0.113.10", f"provider-video-{index}")

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(reserve, range(20)))
    assert sum(item.status == "reserved" for item in results) == 10
    assert sum(item.status == "limit_reached" for item in results) == 10


def test_active_duplicate_reservation_is_not_counted_twice(tmp_path):
    service = make_service(tmp_path)
    first = service.reserve_download("203.0.113.10", "same-video")
    second = service.reserve_download("203.0.113.10", "same-video")
    assert first.status == "reserved"
    assert second.status == "in_progress"
    assert first.used == second.used == 1


def test_expired_reservation_can_be_retried(tmp_path):
    service = make_service(tmp_path)
    first = service.reserve_download(
        "203.0.113.10", "video-expired", quota_day="2026-11-26", now_epoch=1000
    )
    retry = service.reserve_download(
        "203.0.113.10", "video-expired", quota_day="2026-11-26", now_epoch=2801
    )
    assert first.status == retry.status == "reserved"
    assert first.reservation_id != retry.reservation_id


def test_raw_ip_and_video_id_are_not_stored(tmp_path):
    service = make_service(tmp_path)
    service.consume_search("203.0.113.10")
    service.reserve_download("203.0.113.10", "secret-provider-video-id")
    raw = (tmp_path / "quotas.sqlite3").read_bytes()
    assert b"203.0.113.10" not in raw
    assert b"secret-provider-video-id" not in raw


def test_ip_aggregate_search_ceiling_cannot_be_bypassed_with_new_tokens(tmp_path):
    service = make_service(tmp_path)
    allowed = 0
    for token_index in range(5):
        token = f"browser-token-{token_index:04d}"
        for _ in range(20):
            allowed += service.consume_search("203.0.113.55", token).allowed
    blocked = service.consume_search("203.0.113.55", "browser-token-9999")
    assert allowed == 100
    assert blocked.allowed is False


def test_ip_unique_download_ceiling_applies_across_browser_tokens(tmp_path):
    service = make_service(tmp_path)
    reservations = []
    for token_index in range(5):
        token = f"browser-token-{token_index:04d}"
        for video_index in range(10):
            result = service.reserve_download(
                "203.0.113.56",
                f"provider-video-{token_index}-{video_index}",
                token,
            )
            assert result.status == "reserved"
            reservations.append(result.reservation_id)
    blocked = service.reserve_download(
        "203.0.113.56", "one-more-video", "browser-token-9999"
    )
    assert blocked.status == "limit_reached"


def test_completed_video_is_deduplicated_across_browser_tokens(tmp_path):
    service = make_service(tmp_path)
    first = service.reserve_download(
        "203.0.113.57", "same-provider-video", "browser-token-0001"
    )
    assert service.complete_download(first.reservation_id)
    second = service.reserve_download(
        "203.0.113.57", "same-provider-video", "browser-token-0002"
    )
    assert second.status == "already_downloaded"
