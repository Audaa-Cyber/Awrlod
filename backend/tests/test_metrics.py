from app.metrics import MetricsService


def test_metrics_store_only_daily_aggregates(tmp_path):
    metrics = MetricsService(str(tmp_path / "metrics.sqlite3"))
    metrics.record("page_load", now_epoch=1_800_000_000)
    metrics.record("search_success", "youtube", now_epoch=1_800_000_000)
    metrics.record("download_success", "youtube", "1080p", now_epoch=1_800_000_000)
    metrics.record("download_processing_ms", "all", "single", value=2500, now_epoch=1_800_000_000)
    rows = metrics.snapshot(days=1, now_epoch=1_800_000_000)
    assert len(rows) == 4
    page_load = next(row for row in rows if row["metric"] == "page_load")
    assert page_load["count"] == 1
    resolution = next(row for row in rows if row["metric"] == "download_success")
    assert resolution["dimension"] == "1080p"
    duration = next(row for row in rows if row["metric"] == "download_processing_ms")
    assert duration["count"] == 1
    assert duration["total_value"] == 2500


def test_metrics_reject_user_identifiers_and_raw_values(tmp_path):
    import pytest

    metrics = MetricsService(str(tmp_path / "metrics.sqlite3"))
    with pytest.raises(ValueError, match="invalid_metric_dimension"):
        metrics.record("search_success", "youtube", "203.0.113.10")
    with pytest.raises(ValueError, match="unsupported_metric"):
        metrics.record("raw_url", "youtube")


def test_worker_heartbeat_is_short_lived_and_does_not_expose_worker_id(tmp_path):
    metrics = MetricsService(str(tmp_path / "metrics.sqlite3"))
    metrics.heartbeat("worker-secret-name", now_epoch=1_800_000_000)
    assert metrics.active_services(max_age_seconds=60, now_epoch=1_800_000_030) == 1
    assert metrics.active_services(max_age_seconds=60, now_epoch=1_800_000_061) == 0
    metrics.heartbeat("worker-secret-name", now_epoch=1_800_000_100)
    assert metrics.active_services(max_age_seconds=60, now_epoch=1_800_000_110) == 1
