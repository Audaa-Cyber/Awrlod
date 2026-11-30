"""Anonymous aggregate product and operational metrics.

No event-level rows, URLs, IP addresses, browser tokens, job IDs, or provider
video IDs are stored. Each write increments a daily counter only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from typing import Any

_METRICS = {
    "page_load",
    "search_success",
    "search_failure",
    "download_success",
    "download_failure",
    "download_processing_ms",
    "download_format",
    "download_bytes",
    "geo_country",
    "geo_city",
}
_PLATFORMS = {"all", "youtube", "tiktok", "instagram", "facebook", "x"}
# Geographic aggregates reuse the platform column to record the event kind.
_GEO_KINDS = {"visit", "search", "download"}
_DIMENSION = re.compile(r"^[A-Za-z0-9_| -]{0,64}$")


class MetricsService:
    """SQLite-backed daily aggregates with no per-user or per-event records."""

    def __init__(self, database_path: str) -> None:
        self.database_path = database_path
        if database_path != ":memory:":
            Path(database_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()
        if os.name != "nt" and database_path != ":memory:":
            os.chmod(Path(database_path).expanduser().resolve(), 0o600)

    @classmethod
    def from_environment(cls) -> "MetricsService":
        return cls(os.getenv("AWRLOD_METRICS_DB_PATH", "backend/.data/metrics.sqlite3"))

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database_path, timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 5000")
        return db

    def _initialize(self) -> None:
        with closing(self._connect()) as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS service_heartbeats (
                    service_key TEXT PRIMARY KEY,
                    last_seen REAL NOT NULL
                )
                """
            )
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS daily_aggregates (
                    day TEXT NOT NULL,
                    metric TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    dimension TEXT NOT NULL DEFAULT '',
                    count INTEGER NOT NULL DEFAULT 0 CHECK (count >= 0),
                    total_value INTEGER NOT NULL DEFAULT 0 CHECK (total_value >= 0),
                    PRIMARY KEY (day, metric, platform, dimension)
                )
                """
            )

    def record(
        self,
        metric: str,
        platform: str = "all",
        dimension: str = "",
        *,
        value: int = 0,
        now_epoch: float | None = None,
    ) -> None:
        if metric not in _METRICS or (
            platform not in _PLATFORMS
            and not (metric in {"geo_country", "geo_city"} and platform in _GEO_KINDS)
        ):
            raise ValueError("unsupported_metric")
        if not isinstance(dimension, str) or not _DIMENSION.fullmatch(dimension):
            raise ValueError("invalid_metric_dimension")
        if type(value) is not int or not 0 <= value <= 2_147_483_648:
            raise ValueError("invalid_metric_value")
        moment = datetime.fromtimestamp(
            now_epoch if now_epoch is not None else datetime.now(timezone.utc).timestamp(),
            timezone.utc,
        )
        day = moment.date().isoformat()
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                """
                INSERT INTO daily_aggregates(day, metric, platform, dimension, count, total_value)
                VALUES (?, ?, ?, ?, 1, ?)
                ON CONFLICT(day, metric, platform, dimension)
                DO UPDATE SET count=count+1, total_value=total_value+excluded.total_value
                """,
                (day, metric, platform, dimension, value),
            )
            retention_floor = (moment.date() - timedelta(days=90)).isoformat()
            db.execute("DELETE FROM daily_aggregates WHERE day < ?", (retention_floor,))
            db.commit()

    def heartbeat(self, service_id: str, *, now_epoch: float | None = None) -> None:
        """Store a short-lived heartbeat without retaining the raw worker identifier."""
        if not isinstance(service_id, str) or not service_id or len(service_id) > 128:
            raise ValueError("invalid_service_id")
        service_key = hashlib.sha256(service_id.encode("utf-8")).hexdigest()[:24]
        now = now_epoch if now_epoch is not None else datetime.now(timezone.utc).timestamp()
        with closing(self._connect()) as db:
            db.execute(
                """INSERT INTO service_heartbeats(service_key, last_seen) VALUES (?, ?)
                ON CONFLICT(service_key) DO UPDATE SET last_seen=excluded.last_seen""",
                (service_key, now),
            )
            db.execute("DELETE FROM service_heartbeats WHERE last_seen < ?", (now - 172800,))

    def active_services(self, *, max_age_seconds: int = 60, now_epoch: float | None = None) -> int:
        if type(max_age_seconds) is not int or not 1 <= max_age_seconds <= 3600:
            raise ValueError("invalid_heartbeat_window")
        now = now_epoch if now_epoch is not None else datetime.now(timezone.utc).timestamp()
        with closing(self._connect()) as db:
            db.execute("DELETE FROM service_heartbeats WHERE last_seen < ?", (now - 172800,))
            row = db.execute(
                "SELECT COUNT(*) AS active FROM service_heartbeats WHERE last_seen >= ?",
                (now - max_age_seconds,),
            ).fetchone()
        return int(row["active"])

    def snapshot(self, *, days: int = 30, now_epoch: float | None = None) -> list[dict[str, Any]]:
        if type(days) is not int or not 1 <= days <= 365:
            raise ValueError("invalid_metrics_window")
        moment = datetime.fromtimestamp(
            now_epoch if now_epoch is not None else datetime.now(timezone.utc).timestamp(),
            timezone.utc,
        )
        start = (moment.date() - timedelta(days=days - 1)).isoformat()
        with closing(self._connect()) as db:
            rows = db.execute(
                """
                SELECT day, metric, platform, dimension, count, total_value
                FROM daily_aggregates WHERE day >= ?
                ORDER BY day, metric, platform, dimension
                """,
                (start,),
            ).fetchall()
        return [dict(row) for row in rows]

    def geo_country_breakdown(self, *, days: int = 30, now_epoch: float | None = None) -> list[dict[str, Any]]:
        """Return visitor/download activity aggregated by country code."""
        rows = self.snapshot(days=days, now_epoch=now_epoch)
        countries: dict[str, dict[str, int]] = {}
        for row in rows:
            if row["metric"] != "geo_country":
                continue
            code = row["dimension"].upper() if row["dimension"] else "UNKNOWN"
            count = int(row["count"])
            total_value = int(row["total_value"])
            if code not in countries:
                countries[code] = {"code": code, "visitors": 0, "downloads": 0, "searches": 0}
            # total_value holds the event count; the platform field records the kind.
            kind = (row["platform"] or "").lower()
            if kind == "search":
                countries[code]["searches"] += total_value
            elif kind == "download":
                countries[code]["downloads"] += total_value
            else:
                countries[code]["visitors"] += total_value
        result = list(countries.values())
        result.sort(key=lambda x: x["visitors"], reverse=True)
        return result

    def geo_city_breakdown(self, *, days: int = 30, now_epoch: float | None = None) -> list[dict[str, Any]]:
        """Return visitor/download activity aggregated by city (within a country)."""
        rows = self.snapshot(days=days, now_epoch=now_epoch)
        cities: dict[str, dict[str, Any]] = {}
        for row in rows:
            if row["metric"] != "geo_city":
                continue
            dimension = row["dimension"] or ""
            parts = dimension.split("|", 1)
            country = parts[0] if len(parts) > 0 else "UNKNOWN"
            city = parts[1] if len(parts) > 1 else "UNKNOWN"
            key = f"{country}|{city}"
            count = int(row["count"])
            total_value = int(row["total_value"])
            if key not in cities:
                cities[key] = {"country": country, "city": city, "visitors": 0, "downloads": 0, "searches": 0}
            kind = (row["platform"] or "").lower()
            if kind == "search":
                cities[key]["searches"] += total_value
            elif kind == "download":
                cities[key]["downloads"] += total_value
            else:
                cities[key]["visitors"] += total_value
        result = list(cities.values())
        result.sort(key=lambda x: x["visitors"], reverse=True)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export anonymous aggregate Awrlod metrics.")
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args()
    print(json.dumps(MetricsService.from_environment().snapshot(days=args.days), indent=2))
