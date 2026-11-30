"""Durable download job state, leases, encrypted source references, and cleanup."""
from __future__ import annotations

import os
import json
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


from cryptography.fernet import Fernet, InvalidToken

JobStatus = Literal["queued", "processing", "completed", "failed", "expired"]


def backend_data_path(environment_name: str, default_relative: str) -> str:
    """Resolve relative data paths from the backend directory, not the shell cwd."""
    backend_root = Path(__file__).resolve().parents[1]
    configured = os.getenv(environment_name, "").strip()
    if not configured:
        return str((backend_root / default_relative).resolve())
    path = Path(configured).expanduser()
    if path.is_absolute():
        return str(path.resolve())
    if path.parts and path.parts[0].lower() == "backend":
        return str((backend_root.parent / path).resolve())
    return str((backend_root / path).resolve())


class JobConfigurationError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class DownloadJob:
    id: str
    status: JobStatus
    platform: str
    format_id: str
    created_at: float
    updated_at: float
    expires_at: float
    attempts: int
    file_name: str | None = None
    file_size_bytes: int | None = None
    content_type: str | None = None
    error_code: str | None = None
    download_token_expires_at: float | None = None
    progress_percent: int = 0
    progress_items: tuple[int, ...] = ()
    selected_height: int | None = None
    country: str | None = None
    city: str | None = None


@dataclass(frozen=True, slots=True)
class ClaimedJob:
    id: str
    platform: str
    format_id: str
    canonical_url: str
    lease_owner: str
    attempts: int
    quota_reservation_id: str
    selected_height: int | None
    country: str | None = None
    city: str | None = None


class JobStore:
    """SQLite-backed single-node job store. Use PostgreSQL for multi-replica workers."""

    def __init__(self, database_path: str, encryption_key: str) -> None:
        try:
            self._cipher = Fernet(encryption_key.encode("ascii"))
        except (ValueError, TypeError) as exc:
            raise JobConfigurationError("A valid AWRLOD_JOB_ENCRYPTION_KEY is required.") from exc
        self.database_path = database_path
        if database_path != ":memory:":
            Path(database_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()
        if os.name != "nt" and database_path != ":memory:":
            os.chmod(Path(database_path).expanduser().resolve(), 0o600)

    @classmethod
    def from_environment(cls) -> "JobStore":
        return cls(
            backend_data_path("AWRLOD_JOB_DB_PATH", ".data/jobs.sqlite3"),
            os.getenv("AWRLOD_JOB_ENCRYPTION_KEY", ""),
        )

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database_path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 10000")
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def _initialize(self) -> None:
        with closing(self._connect()) as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS download_jobs (
                    id TEXT PRIMARY KEY, owner_hash TEXT NOT NULL, platform TEXT NOT NULL,
                    format_id TEXT NOT NULL, encrypted_url BLOB NOT NULL,
                    quota_reservation_id TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('queued','processing','completed','failed','expired')),
                    attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL DEFAULT 3,
                    lease_owner TEXT, lease_expires_at REAL, heartbeat_at REAL,
                    file_path TEXT, file_name TEXT, content_type TEXT, file_size_bytes INTEGER,
                    error_code TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL,
                    expires_at REAL NOT NULL, download_token_expires_at REAL,
                    progress_percent INTEGER NOT NULL DEFAULT 0,
                    progress_items TEXT NOT NULL DEFAULT '[]',
                    selected_height INTEGER,
                    country TEXT,
                    city TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_download_jobs_queue
                    ON download_jobs(status, lease_expires_at, created_at);
                CREATE INDEX IF NOT EXISTS idx_download_jobs_expiry ON download_jobs(expires_at);
            """)
            columns = {row[1] for row in db.execute("PRAGMA table_info(download_jobs)")}
            if "progress_percent" not in columns:
                db.execute("ALTER TABLE download_jobs ADD COLUMN progress_percent INTEGER NOT NULL DEFAULT 0")
            if "progress_items" not in columns:
                db.execute("ALTER TABLE download_jobs ADD COLUMN progress_items TEXT NOT NULL DEFAULT '[]'")
            if "selected_height" not in columns:
                db.execute("ALTER TABLE download_jobs ADD COLUMN selected_height INTEGER")
            if "country" not in columns:
                db.execute("ALTER TABLE download_jobs ADD COLUMN country TEXT")
            if "city" not in columns:
                db.execute("ALTER TABLE download_jobs ADD COLUMN city TEXT")

    def _encrypt(self, value: str) -> bytes:
        return self._cipher.encrypt(value.encode("utf-8"))

    def _decrypt(self, value: bytes) -> str:
        try:
            return self._cipher.decrypt(value).decode("utf-8")
        except (InvalidToken, UnicodeDecodeError) as exc:
            raise JobConfigurationError("Stored job payload cannot be decrypted.") from exc

    def create(self, owner_hash: str, platform: str, format_id: str, canonical_url: str,
               quota_reservation_id: str, *, ttl_seconds: int = 3600,
               max_attempts: int = 3, selected_height: int | None = None, now: float,
               country: str | None = None, city: str | None = None) -> str:
        job_id = str(uuid.uuid4())
        with closing(self._connect()) as db:
            db.execute(
                """INSERT INTO download_jobs
                (id, owner_hash, platform, format_id, encrypted_url, quota_reservation_id,
                 status, max_attempts, created_at, updated_at, expires_at, selected_height, country, city)
                VALUES (?, ?, ?, ?, ?, ?, 'queued', ?, ?, ?, ?, ?, ?, ?)""",
                (job_id, owner_hash, platform, format_id, self._encrypt(canonical_url),
                 quota_reservation_id, max_attempts, now, now, now + ttl_seconds, selected_height,
                 country, city),
            )
        return job_id

    @staticmethod
    def _to_job(row: sqlite3.Row) -> DownloadJob:
        return DownloadJob(
            id=row["id"], status=row["status"], platform=row["platform"],
            format_id=row["format_id"], created_at=row["created_at"],
            updated_at=row["updated_at"], expires_at=row["expires_at"],
            attempts=row["attempts"], file_name=row["file_name"],
            file_size_bytes=row["file_size_bytes"], content_type=row["content_type"],
            error_code=row["error_code"],
            download_token_expires_at=row["download_token_expires_at"],
            progress_percent=int(row["progress_percent"] or 0),
            progress_items=tuple(int(value) for value in json.loads(row["progress_items"] or "[]")),
            selected_height=row["selected_height"],
            country=row["country"],
            city=row["city"],
        )

    def get_owned(self, job_id: str, owner_hash: str) -> DownloadJob | None:
        with closing(self._connect()) as db:
            row = db.execute("SELECT * FROM download_jobs WHERE id=? AND owner_hash=?",
                             (job_id, owner_hash)).fetchone()
        return self._to_job(row) if row else None

    def claim_next(self, worker_id: str, *, now: float, lease_seconds: int = 90) -> ClaimedJob | None:
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                """SELECT * FROM download_jobs WHERE expires_at > ? AND attempts < max_attempts
                AND (status='queued' OR (status='processing' AND lease_expires_at <= ?))
                ORDER BY created_at LIMIT 1""", (now, now)
            ).fetchone()
            if row is None:
                db.commit()
                return None
            cursor = db.execute(
                """UPDATE download_jobs SET status='processing', attempts=attempts+1,
                progress_percent=0, progress_items='[]', lease_owner=?, lease_expires_at=?, heartbeat_at=?, updated_at=?
                WHERE id=? AND (status='queued' OR lease_expires_at <= ?)""",
                (worker_id, now + lease_seconds, now, now, row["id"], now),
            )
            if cursor.rowcount != 1:
                db.rollback()
                return None
            db.commit()
            return ClaimedJob(
                id=row["id"], platform=row["platform"], format_id=row["format_id"],
                canonical_url=self._decrypt(row["encrypted_url"]), lease_owner=worker_id,
                attempts=int(row["attempts"]) + 1,
                quota_reservation_id=row["quota_reservation_id"],
                selected_height=row["selected_height"],
                country=row["country"],
                city=row["city"],
            )

    def update_progress(self, job_id: str, worker_id: str, percent: int, *, now: float) -> bool:
        """Persist verified downloader progress while the worker owns the lease."""
        percent = max(0, min(99, int(percent)))
        with closing(self._connect()) as db:
            cursor = db.execute(
                "UPDATE download_jobs SET progress_percent=?, updated_at=? "
                "WHERE id=? AND status='processing' AND lease_owner=? AND lease_expires_at > ?",
                (percent, now, job_id, worker_id, now),
            )
            return cursor.rowcount == 1

    def update_bulk_progress(self, job_id: str, worker_id: str, values: list[int], *, now: float) -> bool:
        """Persist each video percentage under the active worker lease."""
        bounded = [max(0, min(100, int(value))) for value in values[:8]]
        with closing(self._connect()) as db:
            cursor = db.execute(
                "UPDATE download_jobs SET progress_percent=0, progress_items=?, updated_at=? "
                "WHERE id=? AND status='processing' AND lease_owner=? AND lease_expires_at > ?",
                (json.dumps(bounded, separators=(",", ":")), now, job_id, worker_id, now),
            )
            return cursor.rowcount == 1
    def heartbeat(self, job_id: str, worker_id: str, *, now: float, lease_seconds: int = 90) -> bool:
        with closing(self._connect()) as db:
            cursor = db.execute(
                """UPDATE download_jobs SET lease_expires_at=?, heartbeat_at=?, updated_at=?
                WHERE id=? AND status='processing' AND lease_owner=? AND lease_expires_at > ?""",
                (now + lease_seconds, now, now, job_id, worker_id, now),
            )
            return cursor.rowcount == 1

    def complete(self, job_id: str, worker_id: str, *, file_path: str, file_name: str,
                 content_type: str, file_size_bytes: int, now: float,
                 token_ttl_seconds: int = 3600) -> bool:
        with closing(self._connect()) as db:
            cursor = db.execute(
                """UPDATE download_jobs SET status='completed', file_path=?, file_name=?,
                content_type=?, file_size_bytes=?, lease_owner=NULL, lease_expires_at=NULL,
                download_token_expires_at=?, updated_at=?
                WHERE id=? AND status='processing' AND lease_owner=? AND lease_expires_at > ?""",
                (file_path, file_name, content_type, file_size_bytes, now + token_ttl_seconds,
                 now, job_id, worker_id, now),
            )
            return cursor.rowcount == 1

    def fail(self, job_id: str, worker_id: str, error_code: str, *, now: float) -> bool:
        with closing(self._connect()) as db:
            cursor = db.execute(
                """UPDATE download_jobs SET
                status=CASE WHEN attempts < max_attempts AND expires_at > ? THEN 'queued' ELSE 'failed' END,
                error_code=?, lease_owner=NULL, lease_expires_at=NULL, updated_at=?
                WHERE id=? AND status='processing' AND lease_owner=?""",
                (now, error_code[:64], now, job_id, worker_id),
            )
            return cursor.rowcount == 1

    def get_status(self, job_id: str) -> str | None:
        with closing(self._connect()) as db:
            row = db.execute("SELECT status FROM download_jobs WHERE id=?", (job_id,)).fetchone()
        return row["status"] if row else None

    def get_completed_file(self, job_id: str, *, now: float) -> tuple[str, str, str, int] | None:
        with closing(self._connect()) as db:
            row = db.execute(
                """SELECT file_path, file_name, content_type, file_size_bytes FROM download_jobs
                WHERE id=? AND status='completed' AND expires_at > ? AND download_token_expires_at > ?""",
                (job_id, now, now),
            ).fetchone()
        if not row:
            return None
        return row["file_path"], row["file_name"], row["content_type"], row["file_size_bytes"]

    def active_job_ids(self, *, now: float) -> set[str]:
        with closing(self._connect()) as db:
            rows = db.execute(
                """SELECT id FROM download_jobs
                WHERE expires_at > ? AND status IN ('queued', 'processing', 'completed')""",
                (now,),
            ).fetchall()
        return {row["id"] for row in rows}

    def cleanup_expired(self, *, now: float) -> list[tuple[str | None, str]]:
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute(
                """SELECT file_path, quota_reservation_id FROM download_jobs
                WHERE expires_at <= ? OR
                  (status='processing' AND lease_expires_at <= ? AND attempts >= max_attempts)""",
                (now, now),
            ).fetchall()
            db.execute(
                """UPDATE download_jobs SET
                status=CASE WHEN expires_at <= ? THEN 'expired' ELSE 'failed' END,
                encrypted_url=X'', file_path=NULL, lease_owner=NULL,
                lease_expires_at=NULL, updated_at=?
                WHERE expires_at <= ? OR
                  (status='processing' AND lease_expires_at <= ? AND attempts >= max_attempts)""",
                (now, now, now, now),
            )
            db.execute(
                "DELETE FROM download_jobs WHERE status IN ('expired', 'failed') AND expires_at < ?",
                (now - 86400,),
            )
            db.commit()
        return [(row["file_path"], row["quota_reservation_id"]) for row in rows]
