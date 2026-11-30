"""Private administrator endpoints for Awrlod.

Admin authentication is separate from public downloader sessions. Analytics responses
contain aggregate counters only; operational queries return grouped counts, never job rows.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import os
import sqlite3
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.errors import (
    ADMIN_NOT_CONFIGURED,
    ADMIN_INVALID_CREDENTIALS,
    ADMIN_SESSION_EXPIRED,
    ADMIN_RATE_LIMITED,
    ADMIN_CROSS_ORIGIN,
    ADMIN_INVALID_WINDOW,
    http_detail,
)
from app.metrics import MetricsService

router = APIRouter(prefix="/api/admin", tags=["admin"])
_COOKIE = "awrlod_admin_session"
_SESSION_TTL = 8 * 60 * 60
_attempts: dict[str, list[float]] = defaultdict(list)
_attempts_lock = Lock()


class LoginBody(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)


def _secret(name: str, minimum: int = 32) -> bytes:
    value = os.getenv(name, "").encode("utf-8")
    if len(value) < minimum:
        user_error = ADMIN_NOT_CONFIGURED
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
    return value


def _session_token(username: str, expires: int) -> str:
    secret = _secret("AWRLOD_ADMIN_SESSION_SECRET")
    payload = base64.urlsafe_b64encode(
        json.dumps({"sub": username, "exp": expires}, separators=(",", ":")).encode()
    ).rstrip(b"=")
    signature = hmac.new(secret, payload, hashlib.sha256).digest()
    return payload.decode("ascii") + "." + base64.urlsafe_b64encode(signature).rstrip(b"=").decode("ascii")


def _session_username(request: Request) -> str:
    token = request.cookies.get(_COOKIE, "")
    try:
        payload_part, signature_part = token.split(".", 1)
        secret = _secret("AWRLOD_ADMIN_SESSION_SECRET")
        expected = hmac.new(secret, payload_part.encode("ascii"), hashlib.sha256).digest()
        supplied = base64.urlsafe_b64decode(signature_part + "=" * (-len(signature_part) % 4))
        if not hmac.compare_digest(expected, supplied):
            raise ValueError("bad signature")
        payload = base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4))
        data = json.loads(payload)
        username = data["sub"]
        if not isinstance(username, str) or int(data["exp"]) <= int(time.time()):
            raise ValueError("expired")
        configured = os.getenv("AWRLOD_ADMIN_USERNAME", "")
        if not configured or not hmac.compare_digest(username, configured):
            raise ValueError("unknown admin")
        return username
    except HTTPException:
        raise
    except Exception as exc:
        user_error = ADMIN_SESSION_EXPIRED
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc


def _require_admin(request: Request) -> str:
    if request.method not in {"GET", "HEAD"}:
        origin = request.headers.get("origin")
        host = request.headers.get("host")
        if origin and host:
            from urllib.parse import urlsplit
            if urlsplit(origin).netloc != host:
                user_error = ADMIN_CROSS_ORIGIN
                raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
    return _session_username(request)


def _check_login_rate(request: Request) -> str:
    secret = _secret("AWRLOD_ADMIN_SESSION_SECRET")
    peer = request.client.host if request.client else "unknown"
    key = hmac.new(secret, peer.encode("utf-8"), hashlib.sha256).hexdigest()
    now = time.time()
    with _attempts_lock:
        recent = [stamp for stamp in _attempts[key] if now - stamp < 900]
        _attempts[key] = recent
        if len(_attempts) > 2048:
            for stale_key in list(_attempts)[:512]:
                live_attempts = [stamp for stamp in _attempts[stale_key] if now - stamp < 900]
                if live_attempts:
                    _attempts[stale_key] = live_attempts
                else:
                    _attempts.pop(stale_key, None)
        if len(_attempts) > 4096:
            for stale_key in list(_attempts)[:512]:
                _attempts.pop(stale_key, None)
        if len(recent) >= 8:
            user_error = ADMIN_RATE_LIMITED
            raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
        _attempts[key].append(now)
    return key


@router.post("/login")
async def admin_login(body: LoginBody, request: Request, response: Response) -> dict[str, str]:
    key = _check_login_rate(request)
    username = os.getenv("AWRLOD_ADMIN_USERNAME", "")
    password = os.getenv("AWRLOD_ADMIN_PASSWORD", "")
    if len(password) < 16 or not username:
        user_error = ADMIN_NOT_CONFIGURED
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
    valid = hmac.compare_digest(body.username, username) and hmac.compare_digest(body.password, password)
    if not valid:
        user_error = ADMIN_INVALID_CREDENTIALS
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
    with _attempts_lock:
        _attempts.pop(key, None)
    expires = int(time.time()) + _SESSION_TTL
    response.set_cookie(
        _COOKIE, _session_token(username, expires), max_age=_SESSION_TTL,
        httponly=True, secure=request.url.scheme == "https", samesite="strict",
        path="/api/admin",
    )
    response.headers["Cache-Control"] = "no-store"
    return {"authenticated": "true", "expires_at": str(expires)}


@router.post("/logout")
async def admin_logout(request: Request, response: Response) -> dict[str, bool]:
    _require_admin(request)
    response.delete_cookie(_COOKIE, path="/api/admin", httponly=True,
                           secure=request.url.scheme == "https", samesite="strict")
    response.headers["Cache-Control"] = "no-store"
    return {"success": True}


@router.get("/session")
async def admin_session(request: Request) -> dict[str, str]:
    username = _require_admin(request)
    return {"authenticated": "true", "username": username}


def _operational_snapshot() -> dict[str, Any]:
    jobs_path = os.getenv("AWRLOD_JOB_DB_PATH", "backend/.data/jobs.sqlite3")
    grouped: dict[str, int] = {}
    try:
        with sqlite3.connect(f"file:{Path(jobs_path).resolve()}?mode=ro", uri=True, timeout=2) as db:
            rows = db.execute("SELECT status, COUNT(*) FROM download_jobs GROUP BY status").fetchall()
            grouped = {str(status): int(count) for status, count in rows}
    except (sqlite3.Error, OSError):
        grouped = {}
    storage_path = Path(os.getenv("AWRLOD_TEMP_STORAGE", "backend/.data/media"))
    storage_bytes = 0
    storage_files = 0
    if storage_path.exists():
        for item in storage_path.rglob("*"):
            try:
                if item.is_file() and not item.is_symlink():
                    storage_bytes += item.stat().st_size
                    storage_files += 1
            except OSError:
                continue
    try:
        workers_online = MetricsService.from_environment().active_services(max_age_seconds=60)
    except Exception:
        workers_online = 0
    return {
        "jobs": {
            "queued": grouped.get("queued", 0),
            "processing": grouped.get("processing", 0),
            "completed": grouped.get("completed", 0),
            "failed": grouped.get("failed", 0),
            "expired": grouped.get("expired", 0),
        },
        "workers_online": workers_online,
        "temporary_storage_bytes": storage_bytes,
        "temporary_storage_files": storage_files,
        "storage_path_configured": bool(os.getenv("AWRLOD_TEMP_STORAGE")),
        "job_database_configured": bool(os.getenv("AWRLOD_JOB_DB_PATH")),
    }


@router.get("/analytics")
async def admin_analytics(request: Request, days: int = 30) -> dict[str, Any]:
    _require_admin(request)
    if days not in {7, 30, 90}:
        user_error = ADMIN_INVALID_WINDOW
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
    metrics = await asyncio.to_thread(MetricsService.from_environment)
    rows = await asyncio.to_thread(metrics.snapshot, days=days)
    operations = await asyncio.to_thread(_operational_snapshot)
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=days - 1)
    daily: dict[str, dict[str, int]] = {}
    for offset in range(days):
        day = (start + timedelta(days=offset)).isoformat()
        daily[day] = {"visits": 0, "searches": 0, "downloads": 0, "failures": 0}
    platform: dict[str, int] = {}
    quality: dict[str, int] = {}
    formats: dict[str, int] = {}
    searches = search_failures = downloads = failures = visits = processed_successes = 0
    processing_total = processing_count = 0
    delivered_bytes = delivered_files = 0
    for row in rows:
        day, metric = row["day"], row["metric"]
        count = int(row["count"])
        if metric == "page_load":
            visits += count
            daily[day]["visits"] += count
        elif metric == "search_success":
            searches += count
            daily[day]["searches"] += count
            platform[row["platform"]] = platform.get(row["platform"], 0) + count
        elif metric == "search_failure":
            search_failures += count
            daily[day]["failures"] += count
            platform[row["platform"]] = platform.get(row["platform"], 0) + count
        elif metric == "download_success":
            processed_successes += count
            dimension = row["dimension"] or "Unknown"
            quality[dimension] = quality.get(dimension, 0) + count
            platform[row["platform"]] = platform.get(row["platform"], 0) + count
        elif metric == "download_failure":
            failures += count
            daily[day]["failures"] += count
            platform[row["platform"]] = platform.get(row["platform"], 0) + count
        elif metric == "download_format":
            name = row["dimension"] or "unknown"
            formats[name] = formats.get(name, 0) + count
        elif metric == "download_bytes":
            downloads += count
            daily[day]["downloads"] += count
            delivered_files += count
            delivered_bytes += int(row["total_value"])
        elif metric == "download_processing_ms":
            processing_total += int(row["total_value"])
            processing_count += count
    total_attempts = processed_successes + failures

    # Geographic breakdowns (aggregate only — no raw IPs or individual tracking)
    country_rows = await asyncio.to_thread(metrics.geo_country_breakdown, days=days)
    city_rows = await asyncio.to_thread(metrics.geo_city_breakdown, days=days)

    # KPI cards for geographic section
    countries_reached = len(country_rows)
    cities_reached = len(city_rows)
    total_visitors = sum(c["visitors"] for c in country_rows)
    top_country = country_rows[0] if country_rows else {"code": "--", "visitors": 0, "downloads": 0, "searches": 0}
    top_city = city_rows[0] if city_rows else {"city": "--", "country": "--", "visitors": 0, "downloads": 0, "searches": 0}

    return {
        "window_days": days,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "page_views": visits,
            "searches": searches + search_failures,
            "downloads": downloads,
            "download_failures": failures,
            "success_rate": round(processed_successes / total_attempts * 100, 1) if total_attempts else 0,
            "processing_successes": processed_successes,
            "average_processing_seconds": round(processing_total / processing_count / 1000, 1) if processing_count else 0,
            "delivered_bytes": delivered_bytes,
            "delivered_files": delivered_files,
        },
        "daily": [{"date": day, **values} for day, values in daily.items()],
        "platforms": [{"name": name, "downloads_and_searches": count} for name, count in sorted(platform.items(), key=lambda item: item[1], reverse=True)],
        "quality": [{"name": name, "downloads": count} for name, count in sorted(quality.items(), key=lambda item: item[1], reverse=True)],
        "formats": [{"name": name.upper(), "downloads": count} for name, count in sorted(formats.items(), key=lambda item: item[1], reverse=True)],
        "operations": operations,
        "geography": {
            "countries_reached": countries_reached,
            "cities_reached": cities_reached,
            "total_visitors": total_visitors,
            "top_country": top_country,
            "top_city": top_city,
            "countries": country_rows,
            "cities": city_rows,
        },
        "privacy": {"mode": "aggregate_only", "event_level_records": False, "raw_urls_stored_in_analytics": False, "ip_addresses_stored_in_analytics": False},
    }
