import sqlite3
import time

from cryptography.fernet import Fernet

from app.download_tokens import DownloadTokenError, issue_download_token, verify_download_token
from app.jobs import JobStore


def make_store(tmp_path):
    return JobStore(str(tmp_path / "jobs.sqlite3"), Fernet.generate_key().decode())


def create_job(store, now=None):
    return store.create(
        "owner-hash", "youtube", "format-720", "https://youtu.be/example",
        "quota-reservation-1", now=time.time() if now is None else now,
    )


def test_job_payload_is_encrypted_at_rest(tmp_path):
    store = make_store(tmp_path)
    create_job(store, now=1000)
    with sqlite3.connect(tmp_path / "jobs.sqlite3") as db:
        value = db.execute("SELECT encrypted_url FROM download_jobs").fetchone()[0]
    assert b"youtu.be" not in value


def test_worker_claims_queued_job_and_lease_blocks_second_worker(tmp_path):
    store = make_store(tmp_path)
    job_id = create_job(store, now=1000)
    first = store.claim_next("worker-a", now=1001, lease_seconds=60)
    assert first is not None and first.id == job_id
    assert first.canonical_url == "https://youtu.be/example"
    assert store.claim_next("worker-b", now=1010) is None


def test_expired_worker_lease_can_be_recovered(tmp_path):
    store = make_store(tmp_path)
    job_id = create_job(store, now=1000)
    assert store.claim_next("worker-a", now=1001, lease_seconds=10)
    recovered = store.claim_next("worker-b", now=1012, lease_seconds=10)
    assert recovered is not None
    assert recovered.id == job_id
    assert recovered.lease_owner == "worker-b"
    assert recovered.attempts == 2


def test_only_current_lease_owner_can_complete(tmp_path):
    store = make_store(tmp_path)
    job_id = create_job(store, now=1000)
    store.claim_next("worker-a", now=1001, lease_seconds=60)
    assert not store.complete(
        job_id, "worker-b", file_path=str(tmp_path / "x.media"),
        file_name="x.mp4", content_type="video/mp4", file_size_bytes=10, now=1002,
    )
    assert store.complete(
        job_id, "worker-a", file_path=str(tmp_path / "x.media"),
        file_name="x.mp4", content_type="video/mp4", file_size_bytes=10, now=1002,
    )
    job = store.get_owned(job_id, "owner-hash")
    assert job is not None and job.status == "completed"
    assert store.get_completed_file(job_id, now=1003) is not None


def test_job_status_is_scoped_to_owner(tmp_path):
    store = make_store(tmp_path)
    job_id = create_job(store, now=1000)
    assert store.get_owned(job_id, "someone-else") is None
    assert store.get_owned(job_id, "owner-hash") is not None


def test_expired_job_cleanup_returns_file_and_quota_reservation(tmp_path):
    store = make_store(tmp_path)
    job_id = store.create(
        "owner-hash", "youtube", "format-720", "https://youtu.be/example",
        "quota-reservation-2", ttl_seconds=10, now=1000,
    )
    claimed = store.claim_next("worker-a", now=1001)
    assert claimed is not None and claimed.id == job_id
    store.complete(
        job_id, "worker-a", file_path=str(tmp_path / "expired.media"),
        file_name="expired.mp4", content_type="video/mp4", file_size_bytes=10, now=1002,
    )
    expired = store.cleanup_expired(now=1011)
    assert expired == [(str(tmp_path / "expired.media"), "quota-reservation-2")]
    job = store.get_owned(job_id, "owner-hash")
    assert job is not None and job.status == "expired"


def test_download_token_is_signed_and_expires(monkeypatch):
    monkeypatch.setenv("AWRLOD_DOWNLOAD_TOKEN_SECRET", "test-download-token-secret-that-is-long-enough")
    token = issue_download_token("12345678-1234-1234-1234-123456789012", 2000)
    assert verify_download_token(token, now=1999) == "12345678-1234-1234-1234-123456789012"
    try:
        verify_download_token(token + "tampered", now=1999)
        assert False, "tampered token must fail"
    except DownloadTokenError:
        pass
    try:
        verify_download_token(token, now=2000)
        assert False, "expired token must fail"
    except DownloadTokenError:
        pass


def test_failed_jobs_retry_then_become_terminal(tmp_path):
    store = make_store(tmp_path)
    job_id = create_job(store, now=1000)
    for attempt in range(1, 4):
        claimed = store.claim_next(f"worker-{attempt}", now=1000 + attempt * 10, lease_seconds=5)
        assert claimed is not None and claimed.id == job_id
        assert store.fail(job_id, f"worker-{attempt}", "temporary_failure", now=1000 + attempt * 10 + 1)
        expected = "failed" if attempt == 3 else "queued"
        assert store.get_status(job_id) == expected


def test_exhausted_expired_lease_is_reaped(tmp_path):
    store = make_store(tmp_path)
    job_id = store.create(
        "owner-hash", "youtube", "format-720", "https://youtu.be/example",
        "quota-reservation-3", max_attempts=1, now=1000,
    )
    assert store.claim_next("worker-a", now=1001, lease_seconds=5)
    expired = store.cleanup_expired(now=1007)
    assert expired == [(None, "quota-reservation-3")]
    assert store.get_status(job_id) == "failed"



def test_download_progress_is_bounded_and_only_updated_by_active_lease(tmp_path):
    store = make_store(tmp_path)
    job_id = create_job(store, now=1000)
    assert not store.update_progress(job_id, "worker-a", 45, now=1001)
    assert store.claim_next("worker-a", now=1001, lease_seconds=60)
    assert not store.update_progress(job_id, "worker-b", 45, now=1002)
    assert store.update_progress(job_id, "worker-a", 47, now=1002)
    job = store.get_owned(job_id, "owner-hash")
    assert job is not None and job.progress_percent == 47
    assert store.update_progress(job_id, "worker-a", 150, now=1003)
    job = store.get_owned(job_id, "owner-hash")
    assert job is not None and job.progress_percent == 99


def test_bulk_progress_tracks_each_video_and_aggregate(tmp_path):
    store = make_store(tmp_path)
    job_id = create_job(store, now=1000)
    store.claim_next("worker-a", now=1001, lease_seconds=60)
    assert store.update_bulk_progress(job_id, "worker-a", [40, 80, 100], now=1002)
    job = store.get_owned(job_id, "owner-hash")
    assert job is not None
    assert job.progress_items == (40, 80, 100)
    assert job.progress_percent == 0

def test_reclaimed_job_resets_stale_progress(tmp_path):
    store = make_store(tmp_path)
    job_id = create_job(store, now=1000)
    store.claim_next("worker-a", now=1001, lease_seconds=10)
    assert store.update_bulk_progress(job_id, "worker-a", [65, 20], now=1002)
    store.claim_next("worker-b", now=1012, lease_seconds=10)
    job = store.get_owned(job_id, "owner-hash")
    assert job is not None
    assert job.progress_percent == 0
    assert job.progress_items == ()

def test_job_database_file_is_private_on_posix(tmp_path):
    import os
    import stat
    if os.name == "nt":
        return
    make_store(tmp_path)
    mode = stat.S_IMODE((tmp_path / "jobs.sqlite3").stat().st_mode)
    assert mode == 0o600

def test_geographic_metadata_survives_job_claim(tmp_path):
    store = make_store(tmp_path)
    job_id = store.create(
        "owner-hash", "youtube", "format-720", "https://youtu.be/example",
        "quota-reservation-geo", now=1000, country="ET", city="Addis Ababa",
    )
    job = store.get_owned(job_id, "owner-hash")
    assert job is not None
    assert (job.country, job.city) == ("ET", "Addis Ababa")

    claimed = store.claim_next("worker-geo", now=1001)
    assert claimed is not None
    assert (claimed.country, claimed.city) == ("ET", "Addis Ababa")


def test_existing_job_database_migrates_geographic_columns(tmp_path):
    store = make_store(tmp_path)
    database = tmp_path / "jobs.sqlite3"
    with sqlite3.connect(database) as db:
        db.execute("ALTER TABLE download_jobs DROP COLUMN city")
        db.execute("ALTER TABLE download_jobs DROP COLUMN country")

    migrated = JobStore(str(database), Fernet.generate_key().decode())
    with sqlite3.connect(database) as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(download_jobs)")}
    assert {"country", "city"}.issubset(columns)
