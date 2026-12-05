"""Awrlod API entry point.

The API validates links and delegates metadata discovery only to explicitly
registered, reviewed platform adapters. No adapter is enabled by default.
"""
import asyncio
import ipaddress
import logging
import hashlib
import hmac
import os
import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.parse import unquote

from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from fastapi.middleware.cors import CORSMiddleware

from app.errors import (
    UserError,
    from_exception,
    from_internal,
    http_detail,
    MISSING_BROWSER_SESSION,
    DUPLICATE_LINKS,
    PLATFORM_NOT_ENABLED,
    PLATFORM_TOO_SLOW,
    PLATFORM_EXTRACTION_FAILED,
    NO_FORMATS_AVAILABLE,
    PLATFORM_MISMATCH,
    PLAYLIST_NOT_SUPPORTED,
    METADATA_INCOMPLETE,
    FORMAT_NO_LONGER_AVAILABLE,
    QUOTA_NOT_CONFIGURED,
    QUOTA_UNAVAILABLE,
    SEARCH_LIMIT_REACHED,
    DOWNLOAD_LIMIT_REACHED,
    VIDEO_ALREADY_DOWNLOADED,
    VIDEO_IN_PROGRESS,
    JOB_STORAGE_UNAVAILABLE,
    JOB_NOT_FOUND,
    DOWNLOAD_DELIVERY_NOT_CONFIGURED,
    DOWNLOAD_LINK_INVALID,
    DOWNLOAD_LINK_USED,
    DOWNLOAD_FILE_GONE,
    UNEXPECTED_ERROR,
)
from app.platforms import PLATFORMS
from app.jobs import JobConfigurationError, JobStore, backend_data_path
from app.download_tokens import DownloadTokenError, issue_download_token, verify_download_token
from app.quotas import QuotaConfigurationError, QuotaService
from app.metrics import MetricsService
from app.admin import router as admin_router
from app.adapters.registry import adapter_registry
from app.adapters.ytdlp import register_enabled_ytdlp_adapters
from app.security import ApiHardeningMiddleware
from app.schemas import (
    DownloadJobResponse,
    DownloadRequest,
    BulkDownloadRequest,
    InspectRequest,
    InspectResponse,
    PlatformResponse,
    PlatformsResponse,
    SearchResponse,
)
from app.url_validation import InvalidVideoURL, validate_video_url

logger = logging.getLogger(__name__)

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
register_enabled_ytdlp_adapters()

app = FastAPI(
    title="Awrlod API",
    version="0.2.0",
    description="Privacy-conscious video link validation and authorized metadata discovery API.",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)
app.include_router(admin_router)

_default_origins = "http://localhost:3000,http://127.0.0.1:3000"
_allowed_origins = [
    origin.strip()
    for origin in os.getenv("AWRLOD_CORS_ORIGINS", _default_origins).split(",")
    if origin.strip()
]
app.add_middleware(ApiHardeningMiddleware, max_body_bytes=32_768)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def _record_metric(metric: str, platform: str = "all", dimension: str = "", value: int = 0) -> None:
    """Best-effort aggregate metric write; analytics must never block user work."""
    try:
        MetricsService.from_environment().record(metric, platform, dimension, value=value)
    except Exception:
        return
def _finish_delivery(path: Path, size_bytes: int) -> None:
    """Count delivered bytes after the response finishes, then delete the temporary file."""
    try:
        _record_metric("download_bytes", "all", "delivered", value=size_bytes)
    finally:
        path.unlink(missing_ok=True)


def resolve_client_ip(request: Request) -> str:
    """Use forwarded client IP only when the direct peer is explicitly trusted."""
    peer = request.client.host if request.client else ""
    try:
        peer_ip = ipaddress.ip_address(peer)
    except ValueError:
        return peer

    trusted_proxies: set[str] = set()
    for value in os.getenv("AWRLOD_TRUSTED_PROXY_IPS", "").split(","):
        candidate = value.strip()
        if not candidate:
            continue
        try:
            trusted_proxies.add(str(ipaddress.ip_address(candidate)))
        except ValueError:
            continue

    if str(peer_ip) not in trusted_proxies:
        return str(peer_ip)

    # The trusted ingress must overwrite X-Real-IP; never trust a client-supplied value.
    forwarded = request.headers.get("x-real-ip", "").strip()
    try:
        return str(ipaddress.ip_address(forwarded))
    except ValueError:
        return str(peer_ip)


_GEO_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
_GEO_UNKNOWN_COUNTRIES = {"XX", "T1"}


def geo_from_request(request: Request) -> tuple[str, str] | None:
    """Read coarse Cloudflare geolocation only from the authenticated web proxy.

    The Next.js proxy adds a shared server-to-server token and forwards only
    Cloudflare's edge geolocation headers. Arbitrary x-geo-* and browser-
    supplied location headers are deliberately ignored. No IP address is
    stored in analytics; if trusted geo metadata is unavailable, no geo event
    is recorded.
    """
    expected_secret = os.getenv("AWRLOD_GEO_PROXY_SECRET", "").strip()
    supplied_secret = request.headers.get("x-awrlod-geo-proxy-token", "")
    if len(expected_secret) < 32 or not hmac.compare_digest(expected_secret, supplied_secret):
        return None

    country = (request.headers.get("cf-ipcountry") or "").strip().upper()
    if not _GEO_COUNTRY_RE.fullmatch(country) or country in _GEO_UNKNOWN_COUNTRIES:
        return None

    city = (request.headers.get("cf-ipcity") or "").strip()
    if city:
        city = unquote(city[:128])
        city = unicodedata.normalize("NFKD", city).encode("ascii", "ignore").decode("ascii")
        city = re.sub(r"[^A-Za-z0-9 _-]+", " ", city)
        city = re.sub(r"\s+", " ", city).strip()
    return country, city[:48]

def _record_geo(country: str, city: str, kind: str) -> None:
    """Record one aggregate geo event; never called with an IP address."""
    _record_metric("geo_country", kind, country, value=1)
    if city:
        _record_metric("geo_city", kind, f"{country}|{city}", value=1)


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "awrlod-api"}


@app.post("/api/v1/metrics/page-view", status_code=204)
async def record_page_view(request: Request) -> Response:
    geo = geo_from_request(request)
    if geo:
        await asyncio.to_thread(_record_geo, geo[0], geo[1], "visit")
    await asyncio.to_thread(_record_metric, "page_load")
    return Response(status_code=204)

@app.get("/api/v1/platforms", response_model=PlatformsResponse)
async def list_platforms() -> PlatformsResponse:
    return PlatformsResponse(
        platforms=[
            PlatformResponse(
                id=platform.id,
                name=platform.name,
                integration_status=(
                    "available"
                    if adapter_registry.is_available(platform.id)
                    else "unavailable"
                ),
            )
            for platform in PLATFORMS
        ]
    )


@app.post("/api/v1/inspect", response_model=InspectResponse)
async def inspect_video(request: InspectRequest) -> InspectResponse:
    try:
        _, platform = validate_video_url(request.url)
    except InvalidVideoURL as exc:
        user_error = from_internal(str(exc))
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc

    available = adapter_registry.is_available(platform.id)
    return InspectResponse(
        platform=platform.id,
        platform_name=platform.name,
        integration_status="available" if available else "unavailable",
        message=(
            "This platform is recognized and has an enabled integration."
            if available
            else (
                (
                    "YouTube downloads are disabled. Awrlod can recognize this link, "
                    "but it will not retrieve video details unless prior written approval "
                    "for this service has been obtained and the YouTube integration is "
                    "explicitly enabled by the operator."
                )
                if platform.id == "youtube"
                else (
                    f"{platform.name} is recognized, but its permitted integration "
                    "is not enabled on this server. Awrlod has not fetched or stored this URL."
                )
            )
        ),
    )


@app.post("/api/v1/search", response_model=SearchResponse)
async def search_video(request: InspectRequest, http_request: Request, response: Response) -> SearchResponse:
    """Return provider-supplied metadata and formats without storing the URL."""
    try:
        canonical_url, platform = validate_video_url(request.url)
    except InvalidVideoURL as exc:
        user_error = from_internal(str(exc))
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc

    adapter = adapter_registry.get(platform.id)
    if adapter is None:
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        user_error = PLATFORM_NOT_ENABLED
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))

    try:
        quota_service = QuotaService.from_environment()
        peer_ip = resolve_client_ip(http_request)
        browser_token = http_request.headers.get("x-awrlod-client-token")
        quota_result = await asyncio.to_thread(quota_service.consume_search, peer_ip, browser_token)
    except QuotaConfigurationError as exc:
        raise HTTPException(status_code=QUOTA_NOT_CONFIGURED.status_code, detail=http_detail(QUOTA_NOT_CONFIGURED)) from exc
    except ValueError as exc:
        user_error = MISSING_BROWSER_SESSION
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    except Exception as exc:
        user_error = QUOTA_UNAVAILABLE
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc

    response.headers["X-Quota-Limit"] = str(quota_result.limit)
    response.headers["X-Quota-Remaining"] = str(quota_result.remaining)
    if not quota_result.allowed:
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        user_error = SEARCH_LIMIT_REACHED
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error), headers={"Retry-After": "86400"})

    metadata_task = asyncio.create_task(adapter.get_metadata(canonical_url))
    formats_task = asyncio.create_task(adapter.get_formats(canonical_url))
    try:
        metadata, formats = await asyncio.wait_for(asyncio.gather(metadata_task, formats_task), timeout=15)
    except TimeoutError as exc:
        metadata_task.cancel()
        formats_task.cancel()
        await asyncio.gather(metadata_task, formats_task, return_exceptions=True)
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        user_error = PLATFORM_TOO_SLOW
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    except Exception as exc:
        metadata_task.cancel()
        formats_task.cancel()
        await asyncio.gather(metadata_task, formats_task, return_exceptions=True)
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        user_error = from_exception(exc)
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc

    if metadata.platform.strip().lower() != platform.id:
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        user_error = PLATFORM_MISMATCH
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))

    # Metadata alone is not enough to offer a download. Fail clearly rather
    # than returning a successful result with an empty format selector.
    if not formats:
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        user_error = NO_FORMATS_AVAILABLE
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))

    try:
        result = SearchResponse(
            metadata={
                "platform": metadata.platform,
                "source_id": metadata.source_id,
                "title": metadata.title,
                "thumbnail_url": metadata.thumbnail_url,
                "duration_seconds": metadata.duration_seconds,
                "creator_name": metadata.creator_name,
                "thumbnail_width": metadata.thumbnail_width,
                "thumbnail_height": metadata.thumbnail_height,
            },
            formats=[
                {
                    "format_id": item.format_id,
                    "container": item.container,
                    "video_codec": item.video_codec,
                    "audio_codec": item.audio_codec,
                    "width": item.width,
                    "height": item.height,
                    "bitrate_kbps": item.bitrate_kbps,
                    "file_size_bytes": item.file_size_bytes,
                    "has_video": item.has_video,
                    "has_audio": item.has_audio,
                }
                for item in formats
            ],
        )
        await asyncio.to_thread(_record_metric, "search_success", platform.id)
        geo = geo_from_request(http_request)
        if geo:
            await asyncio.to_thread(_record_geo, geo[0], geo[1], "search")
        return result
    except Exception as exc:
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        user_error = PLATFORM_EXTRACTION_FAILED
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc


def _video_quota_key(platform_id: str, source_id: str) -> str:
    return hashlib.sha256((platform_id + ":" + source_id).encode("utf-8")).hexdigest()


def _job_owner_hash(browser_token: str | None) -> str:
    if not browser_token or not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", browser_token):
        raise HTTPException(status_code=400, detail="A valid browser session is required.")
    secret = os.getenv("AWRLOD_JOB_OWNER_SECRET", "").encode("utf-8")
    if len(secret) < 32:
        raise HTTPException(status_code=503, detail="Download job ownership is not configured.")
    return hmac.new(secret, browser_token.encode("ascii"), hashlib.sha256).hexdigest()


@app.post("/api/v1/downloads", response_model=DownloadJobResponse, status_code=202)
async def create_download(request: DownloadRequest, http_request: Request) -> DownloadJobResponse:
    """Queue a permitted format for background processing."""
    try:
        canonical_url, platform = validate_video_url(request.url)
    except InvalidVideoURL as exc:
        user_error = from_internal(str(exc))
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc

    adapter = adapter_registry.get(platform.id)
    if adapter is None:
        user_error = PLATFORM_NOT_ENABLED
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))

    metadata_task = asyncio.create_task(adapter.get_metadata(canonical_url))
    formats_task = asyncio.create_task(adapter.get_formats(canonical_url))
    try:
        metadata, formats = await asyncio.wait_for(asyncio.gather(metadata_task, formats_task), timeout=15)
    except TimeoutError as exc:
        metadata_task.cancel()
        formats_task.cancel()
        await asyncio.gather(metadata_task, formats_task, return_exceptions=True)
        user_error = PLATFORM_TOO_SLOW
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    except Exception as exc:
        metadata_task.cancel()
        formats_task.cancel()
        await asyncio.gather(metadata_task, formats_task, return_exceptions=True)
        user_error = from_exception(exc)
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc

    if metadata.platform.strip().lower() != platform.id or not metadata.source_id:
        user_error = PLATFORM_MISMATCH
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
    selected_format = next((item for item in formats if item.format_id == request.format_id), None)
    if selected_format is None:
        user_error = FORMAT_NO_LONGER_AVAILABLE
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))

    browser_token = http_request.headers.get("x-awrlod-client-token")
    owner_hash = _job_owner_hash(browser_token)
    geo = geo_from_request(http_request)
    try:
        quota_service = QuotaService.from_environment()
        reservation = await asyncio.to_thread(
            quota_service.reserve_download,
            resolve_client_ip(http_request),
            _video_quota_key(platform.id, metadata.source_id),
            browser_token,
        )
    except QuotaConfigurationError as exc:
        raise HTTPException(status_code=QUOTA_NOT_CONFIGURED.status_code, detail=http_detail(QUOTA_NOT_CONFIGURED)) from exc
    except ValueError as exc:
        user_error = MISSING_BROWSER_SESSION
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    except Exception as exc:
        user_error = QUOTA_UNAVAILABLE
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc

    if reservation.status == "limit_reached":
        user_error = DOWNLOAD_LIMIT_REACHED
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error), headers={"Retry-After": "86400"})
    if reservation.status == "already_downloaded":
        user_error = VIDEO_ALREADY_DOWNLOADED
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
    if reservation.status == "in_progress":
        user_error = VIDEO_IN_PROGRESS
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))

    try:
        store = JobStore.from_environment()
        job_id = await asyncio.to_thread(
            store.create,
            owner_hash,
            platform.id,
            request.format_id,
            canonical_url,
            reservation.reservation_id,
            selected_height=selected_format.height,
            now=time.time(),
            country=geo[0] if geo else None,
            city=(geo[1] or None) if geo else None,
        )
    except Exception as exc:
        await asyncio.to_thread(quota_service.release_download, reservation.reservation_id)
        user_error = JOB_STORAGE_UNAVAILABLE
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc

    job = await asyncio.to_thread(store.get_owned, job_id, owner_hash)
    assert job is not None
    return DownloadJobResponse(
        job_id=job.id, status=job.status, created_at=job.created_at,
        expires_at=job.expires_at, attempts=job.attempts,
        progress_percent=job.progress_percent, progress_items=list(job.progress_items),
    )


@app.post("/api/v1/bulk-downloads", response_model=DownloadJobResponse, status_code=202)
async def create_bulk_download(request: BulkDownloadRequest, http_request: Request) -> DownloadJobResponse:
    """Queue up to eight independently selected videos as one ZIP download."""
    prepared: list[dict[str, str | int]] = []
    reservations: list[str] = []
    quota_video_ids: list[str] = []
    try:
        for item in request.items:
            canonical_url, platform = validate_video_url(item.url)
            if any(entry["url"] == canonical_url for entry in prepared):
                user_error = DUPLICATE_LINKS
                raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
            if adapter_registry.get(platform.id) is None:
                user_error = PLATFORM_NOT_ENABLED
                raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
            prepared.append({"url": canonical_url, "platform": platform.id, "format_id": item.format_id})
    except InvalidVideoURL as exc:
        user_error = from_internal(str(exc))
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    adapters = [adapter_registry.get(str(entry["platform"])) for entry in prepared]
    validation_tasks = []
    for adapter, entry in zip(adapters, prepared):
        if adapter is None:
            user_error = PLATFORM_NOT_ENABLED
            raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
        validation_tasks.append(asyncio.create_task(adapter.get_metadata(str(entry["url"]))))
        validation_tasks.append(asyncio.create_task(adapter.get_formats(str(entry["url"]))))
    try:
        validation_results = await asyncio.wait_for(asyncio.gather(*validation_tasks), timeout=20)
    except TimeoutError as exc:
        for task in validation_tasks:
            task.cancel()
        await asyncio.gather(*validation_tasks, return_exceptions=True)
        user_error = PLATFORM_TOO_SLOW
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    except Exception as exc:
        for task in validation_tasks:
            task.cancel()
        await asyncio.gather(*validation_tasks, return_exceptions=True)
        logger.exception("bulk_extraction_failed")
        user_error = PLATFORM_EXTRACTION_FAILED
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    for index, entry in enumerate(prepared):
        metadata = validation_results[index * 2]
        formats = validation_results[index * 2 + 1]
        if metadata.platform.strip().lower() != entry["platform"] or not metadata.source_id:
            user_error = PLATFORM_MISMATCH
            raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
        selected = next((option for option in formats if option.format_id == entry["format_id"]), None)
        if selected is None:
            user_error = FORMAT_NO_LONGER_AVAILABLE
            raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
        entry["height"] = selected.height or 0
        quota_video_ids.append(_video_quota_key(str(entry["platform"]), metadata.source_id))
    try:
        quota_service = QuotaService.from_environment()
        store = JobStore.from_environment()
    except (QuotaConfigurationError, JobConfigurationError) as exc:
        user_error = JOB_STORAGE_UNAVAILABLE
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    browser_token = http_request.headers.get("x-awrlod-client-token")
    owner_hash = _job_owner_hash(browser_token)
    geo = geo_from_request(http_request)
    peer_ip = resolve_client_ip(http_request)
    try:
        for video_id in quota_video_ids:
            reservation = await asyncio.to_thread(quota_service.reserve_download, peer_ip, video_id, browser_token)
            if reservation.status != "reserved" or not reservation.reservation_id:
                if reservation.status == "limit_reached":
                    user_error = DOWNLOAD_LIMIT_REACHED
                    raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
                if reservation.status == "already_downloaded":
                    user_error = VIDEO_ALREADY_DOWNLOADED
                    raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
                if reservation.status == "in_progress":
                    user_error = VIDEO_IN_PROGRESS
                    raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
                user_error = UNEXPECTED_ERROR
                raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
            reservations.append(reservation.reservation_id)
        job_id = await asyncio.to_thread(store.create, owner_hash, "__bulk__", "__bulk__", json.dumps(prepared, separators=(",", ":")), ",".join(reservations), ttl_seconds=7200, now=time.time(), country=geo[0] if geo else None, city=(geo[1] or None) if geo else None)
        job = await asyncio.to_thread(store.get_owned, job_id, owner_hash)
        assert job is not None
        return DownloadJobResponse(job_id=job.id, status=job.status, created_at=job.created_at, expires_at=job.expires_at, attempts=job.attempts, progress_percent=job.progress_percent, progress_items=list(job.progress_items))
    except HTTPException:
        for reservation_id in reservations:
            await asyncio.to_thread(quota_service.release_download, reservation_id)
        raise
    except Exception as exc:
        for reservation_id in reservations:
            await asyncio.to_thread(quota_service.release_download, reservation_id)
        user_error = JOB_STORAGE_UNAVAILABLE
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc

@app.get("/api/v1/jobs/{job_id}", response_model=DownloadJobResponse)
async def get_download_job(job_id: str, http_request: Request) -> DownloadJobResponse:
    owner_hash = _job_owner_hash(http_request.headers.get("x-awrlod-client-token"))
    try:
        store = JobStore.from_environment()
    except JobConfigurationError as exc:
        user_error = JOB_STORAGE_UNAVAILABLE
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    job = await asyncio.to_thread(store.get_owned, job_id, owner_hash)
    if job is None:
        user_error = JOB_NOT_FOUND
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
    download_url = None
    if job.status == "completed" and job.download_token_expires_at:
        expiry = min(int(job.download_token_expires_at), int(job.expires_at), int(time.time()) + 300)
        try:
            token = issue_download_token(job.id, expiry)
            download_url = f"/api/v1/downloads/{token}"
        except DownloadTokenError as exc:
            user_error = DOWNLOAD_DELIVERY_NOT_CONFIGURED
            raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    return DownloadJobResponse(
        job_id=job.id, status=job.status, created_at=job.created_at,
        expires_at=job.expires_at, attempts=job.attempts,
        download_url=download_url, file_name=job.file_name,
        file_size_bytes=job.file_size_bytes, error_code=job.error_code,
        progress_percent=job.progress_percent, progress_items=list(job.progress_items),
    )


@app.get("/api/v1/downloads/{token}")
async def deliver_download(token: str) -> FileResponse:
    try:
        job_id = verify_download_token(token)
        store = JobStore.from_environment()
    except (DownloadTokenError, JobConfigurationError) as exc:
        user_error = DOWNLOAD_LINK_INVALID
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error)) from exc
    item = await asyncio.to_thread(store.get_completed_file, job_id, now=time.time())
    if item is None:
        user_error = DOWNLOAD_LINK_INVALID
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
    raw_path, filename, content_type, _size = item
    root = Path(backend_data_path("AWRLOD_TEMP_STORAGE", ".data/media"))
    unresolved_path = Path(raw_path)
    file_path = unresolved_path.resolve()
    if unresolved_path.is_symlink() or file_path.parent != root or not file_path.is_file():
        user_error = DOWNLOAD_FILE_GONE
        raise HTTPException(status_code=user_error.status_code, detail=http_detail(user_error))
    return FileResponse(
        path=file_path,
        media_type=content_type,
        filename=filename,
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        background=BackgroundTask(_finish_delivery, file_path, _size),
    )
