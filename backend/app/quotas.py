"""Privacy-preserving daily quotas and download reservations.

Only HMAC-derived identifiers are persisted. Raw IP addresses, browser tokens,
provider video IDs, and submitted URLs are never written to this database.
SQLite is a single-node implementation; use a shared transactional datastore
before running multiple API replicas.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from app.paths import backend_data_path
from typing import Literal

_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{16,128}$")


@dataclass(frozen=True, slots=True)
class SearchQuotaResult:
    allowed: bool
    used: int
    limit: int
    remaining: int


@dataclass(frozen=True, slots=True)
class DownloadReservation:
    status: Literal["reserved", "already_downloaded", "in_progress", "limit_reached"]
    reservation_id: str | None
    used: int
    limit: int


class QuotaConfigurationError(RuntimeError):
    """Raised when quota identity hashing is not securely configured."""


class QuotaService:
    SEARCH_LIMIT = 20
    IP_SEARCH_AGGREGATE_LIMIT = 100
    UNIQUE_DOWNLOAD_LIMIT = 10
    IP_UNIQUE_DOWNLOAD_AGGREGATE_LIMIT = 50
    RESERVATION_TTL_SECONDS = 7200

    def __init__(self, database_path: str, hmac_secret: str) -> None:
        if len(hmac_secret.encode("utf-8")) < 32:
            raise QuotaConfigurationError(
                "AWRLOD_QUOTA_HMAC_SECRET must contain at least 32 bytes."
            )
        self.database_path = database_path
        self._secret = hmac_secret.encode("utf-8")
        if database_path != ":memory:":
            Path(database_path).expanduser().resolve().parent.mkdir(
                parents=True, exist_ok=True
            )
        self._initialize()
        if os.name != "nt" and database_path != ":memory:":
            os.chmod(Path(database_path).expanduser().resolve(), 0o600)

    @classmethod
    def from_environment(cls) -> "QuotaService":
        return cls(
            backend_data_path("AWRLOD_QUOTA_DB_PATH", ".data/quotas.sqlite3"),
            os.getenv("AWRLOD_QUOTA_HMAC_SECRET", ""),
        )

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database_path, timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 5000")
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def _initialize(self) -> None:
        with closing(self._connect()) as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS search_usage (
                    identity_hash TEXT NOT NULL,
                    quota_day TEXT NOT NULL,
                    used INTEGER NOT NULL CHECK (used >= 0),
                    PRIMARY KEY (identity_hash, quota_day)
                );
                CREATE TABLE IF NOT EXISTS download_usage (
                    identity_hash TEXT NOT NULL,
                    quota_day TEXT NOT NULL,
                    video_hash TEXT NOT NULL,
                    reservation_id TEXT NOT NULL UNIQUE,
                    state TEXT NOT NULL CHECK (state IN ('reserved', 'completed')),
                    expires_at REAL,
                    PRIMARY KEY (identity_hash, quota_day, video_hash)
                );
                CREATE TABLE IF NOT EXISTS network_search_usage (
                    network_hash TEXT NOT NULL,
                    quota_day TEXT NOT NULL,
                    used INTEGER NOT NULL CHECK (used >= 0),
                    PRIMARY KEY (network_hash, quota_day)
                );
                CREATE TABLE IF NOT EXISTS network_download_usage (
                    network_hash TEXT NOT NULL,
                    quota_day TEXT NOT NULL,
                    video_hash TEXT NOT NULL,
                    reservation_id TEXT NOT NULL UNIQUE,
                    state TEXT NOT NULL CHECK (state IN ('reserved', 'completed')),
                    expires_at REAL,
                    PRIMARY KEY (network_hash, quota_day, video_hash)
                );
                """
            )

    @staticmethod
    def _today() -> str:
        return datetime.now(timezone.utc).date().isoformat()

    def _digest(self, purpose: str, value: str) -> str:
        message = f"{purpose}\\0{value}".encode("utf-8")
        return hmac.new(self._secret, message, hashlib.sha256).hexdigest()

    def _identity_hash(self, ip_address: str, browser_token: str | None) -> str:
        if not ip_address or len(ip_address) > 128:
            raise ValueError("A valid client IP address is required.")
        if browser_token is not None and not _TOKEN_PATTERN.fullmatch(browser_token):
            raise ValueError("Invalid browser token.")
        return self._digest(
            "quota-identity-v1", f"{ip_address}\\0{browser_token or ''}"
        )

    def _network_hash(self, ip_address: str) -> str:
        if not ip_address or len(ip_address) > 128:
            raise ValueError("A valid client IP address is required.")
        return self._digest("network-identity-v1", ip_address)

    @staticmethod
    def _purge_old_days(db: sqlite3.Connection, day: str) -> None:
        # Table names are fixed constants, not user input.
        for table in (
            "search_usage",
            "download_usage",
            "network_search_usage",
            "network_download_usage",
        ):
            db.execute(
                f"DELETE FROM {table} WHERE quota_day < date(?, '-7 day')",
                (day,),
            )

    def consume_search(
        self,
        ip_address: str,
        browser_token: str | None = None,
        *,
        quota_day: str | None = None,
    ) -> SearchQuotaResult:
        identity = self._identity_hash(ip_address, browser_token)
        network = self._network_hash(ip_address)
        day = quota_day or self._today()

        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            self._purge_old_days(db, day)

            identity_row = db.execute(
                "SELECT used FROM search_usage WHERE identity_hash=? AND quota_day=?",
                (identity, day),
            ).fetchone()
            network_row = db.execute(
                "SELECT used FROM network_search_usage WHERE network_hash=? AND quota_day=?",
                (network, day),
            ).fetchone()
            identity_used = int(identity_row["used"]) if identity_row else 0
            network_used = int(network_row["used"]) if network_row else 0

            if (
                identity_used >= self.SEARCH_LIMIT
                or network_used >= self.IP_SEARCH_AGGREGATE_LIMIT
            ):
                db.commit()
                return SearchQuotaResult(
                    False, identity_used, self.SEARCH_LIMIT, 0
                )

            db.execute(
                """
                INSERT INTO search_usage(identity_hash, quota_day, used)
                VALUES (?, ?, 1)
                ON CONFLICT(identity_hash, quota_day)
                DO UPDATE SET used = used + 1
                """,
                (identity, day),
            )
            db.execute(
                """
                INSERT INTO network_search_usage(network_hash, quota_day, used)
                VALUES (?, ?, 1)
                ON CONFLICT(network_hash, quota_day)
                DO UPDATE SET used = used + 1
                """,
                (network, day),
            )
            db.commit()
            identity_used += 1
            return SearchQuotaResult(
                True,
                identity_used,
                self.SEARCH_LIMIT,
                self.SEARCH_LIMIT - identity_used,
            )

    @staticmethod
    def _download_count(
        db: sqlite3.Connection,
        key_hash: str,
        day: str,
        now: float,
        *,
        network_scope: bool = False,
    ) -> int:
        table = "network_download_usage" if network_scope else "download_usage"
        key_column = "network_hash" if network_scope else "identity_hash"
        row = db.execute(
            f"""
            SELECT COUNT(*) AS used FROM {table}
            WHERE {key_column}=? AND quota_day=?
              AND (state='completed' OR (state='reserved' AND expires_at > ?))
            """,
            (key_hash, day, now),
        ).fetchone()
        return int(row["used"])

    def reserve_download(
        self,
        ip_address: str,
        video_id: str,
        browser_token: str | None = None,
        *,
        quota_day: str | None = None,
        now_epoch: float | None = None,
    ) -> DownloadReservation:
        if not video_id or len(video_id) > 256:
            raise ValueError("A valid provider video ID is required.")

        identity = self._identity_hash(ip_address, browser_token)
        network = self._network_hash(ip_address)
        video_hash = self._digest("video-id-v1", video_id)
        day = quota_day or self._today()
        now = (
            now_epoch
            if now_epoch is not None
            else datetime.now(timezone.utc).timestamp()
        )
        reservation_id = str(uuid.uuid4())
        expires_at = now + self.RESERVATION_TTL_SECONDS

        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            self._purge_old_days(db, day)

            identity_existing = db.execute(
                """
                SELECT state, expires_at FROM download_usage
                WHERE identity_hash=? AND quota_day=? AND video_hash=?
                """,
                (identity, day, video_hash),
            ).fetchone()
            network_existing = db.execute(
                """
                SELECT state, expires_at FROM network_download_usage
                WHERE network_hash=? AND quota_day=? AND video_hash=?
                """,
                (network, day, video_hash),
            ).fetchone()

            existing_rows = (identity_existing, network_existing)
            if any(row and row["state"] == "completed" for row in existing_rows):
                used = self._download_count(db, identity, day, now)
                db.commit()
                return DownloadReservation(
                    "already_downloaded", None, used, self.UNIQUE_DOWNLOAD_LIMIT
                )

            if any(
                row
                and row["state"] == "reserved"
                and row["expires_at"]
                and row["expires_at"] > now
                for row in existing_rows
            ):
                used = self._download_count(db, identity, day, now)
                db.commit()
                return DownloadReservation(
                    "in_progress", None, used, self.UNIQUE_DOWNLOAD_LIMIT
                )

            db.execute(
                "DELETE FROM download_usage WHERE identity_hash=? AND quota_day=? AND video_hash=?",
                (identity, day, video_hash),
            )
            db.execute(
                "DELETE FROM network_download_usage WHERE network_hash=? AND quota_day=? AND video_hash=?",
                (network, day, video_hash),
            )

            identity_used = self._download_count(db, identity, day, now)
            network_used = self._download_count(
                db, network, day, now, network_scope=True
            )
            if (
                identity_used >= self.UNIQUE_DOWNLOAD_LIMIT
                or network_used >= self.IP_UNIQUE_DOWNLOAD_AGGREGATE_LIMIT
            ):
                db.commit()
                return DownloadReservation(
                    "limit_reached",
                    None,
                    identity_used,
                    self.UNIQUE_DOWNLOAD_LIMIT,
                )

            db.execute(
                """
                INSERT INTO download_usage(
                    identity_hash, quota_day, video_hash,
                    reservation_id, state, expires_at
                ) VALUES (?, ?, ?, ?, 'reserved', ?)
                """,
                (identity, day, video_hash, reservation_id, expires_at),
            )
            db.execute(
                """
                INSERT INTO network_download_usage(
                    network_hash, quota_day, video_hash,
                    reservation_id, state, expires_at
                ) VALUES (?, ?, ?, ?, 'reserved', ?)
                """,
                (network, day, video_hash, reservation_id, expires_at),
            )
            db.commit()
            return DownloadReservation(
                "reserved",
                reservation_id,
                identity_used + 1,
                self.UNIQUE_DOWNLOAD_LIMIT,
            )

    def complete_download(self, reservation_id: str) -> bool:
        now = datetime.now(timezone.utc).timestamp()
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.execute(
                """
                UPDATE download_usage
                SET state='completed', expires_at=NULL
                WHERE reservation_id=? AND state='reserved' AND expires_at > ?
                """,
                (reservation_id, now),
            )
            if cursor.rowcount == 1:
                db.execute(
                    """
                    UPDATE network_download_usage
                    SET state='completed', expires_at=NULL
                    WHERE reservation_id=? AND state='reserved'
                    """,
                    (reservation_id,),
                )
            db.commit()
            return cursor.rowcount == 1

    def release_download(self, reservation_id: str) -> bool:
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.execute(
                "DELETE FROM download_usage WHERE reservation_id=? AND state='reserved'",
                (reservation_id,),
            )
            if cursor.rowcount == 1:
                db.execute(
                    "DELETE FROM network_download_usage WHERE reservation_id=? AND state='reserved'",
                    (reservation_id,),
                )
            db.commit()
            return cursor.rowcount == 1
