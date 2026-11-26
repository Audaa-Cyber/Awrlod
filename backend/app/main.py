"""Awrlod API entry point.

The API validates links and delegates metadata discovery only to explicitly
registered, reviewed platform adapters. No adapter is enabled by default.
"""
import asyncio
import ipaddress
import hashlib
import hmac
import os
import json
import re
import time
from pathlib import Path

from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from fastapi.middleware.cors import CORSMiddleware

from app.platforms import PLATFORMS
from app.jobs import JobConfigurationError, JobStore
from app.download_tokens import DownloadTokenError, issue_download_token, verify_download_token
from app.quotas import QuotaConfigurationError, QuotaService
from app.metrics import MetricsService
from app.paths import backend_data_path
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


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "awrlod-api"}


@app.post("/api/v1/metrics/page-view", status_code=204)
async def record_page_view() -> Response:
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
        raise HTTPException(status_code=422, detail=str(exc)) from exc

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
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    adapter = adapter_registry.get(platform.id)
    if adapter is None:
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        raise HTTPException(status_code=503, detail="This platform does not have an enabled, permitted integration.")

    try:
        quota_service = QuotaService.from_environment()
        peer_ip = resolve_client_ip(http_request)
        browser_token = http_request.headers.get("x-awrlod-client-token")
        quota_result = await asyncio.to_thread(quota_service.consume_search, peer_ip, browser_token)
    except QuotaConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Search quotas are not configured on this server.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid client identity.") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Search quota service is temporarily unavailable.") from exc

    response.headers["X-Quota-Limit"] = str(quota_result.limit)
    response.headers["X-Quota-Remaining"] = str(quota_result.remaining)
    if not quota_result.allowed:
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        raise HTTPException(status_code=429, detail="Daily search limit reached. Try again after the UTC day resets.", headers={"Retry-After": "86400"})

    metadata_task = asyncio.create_task(adapter.get_metadata(canonical_url))
    formats_task = asyncio.create_task(adapter.get_formats(canonical_url))
    try:
        metadata, formats = await asyncio.wait_for(asyncio.gather(metadata_task, formats_task), timeout=15)
    except TimeoutError as exc:
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        raise HTTPException(status_code=504, detail="The platform integration took too long to respond.") from exc
    except Exception as exc:
        metadata_task.cancel()
        formats_task.cancel()
        await asyncio.gather(metadata_task, formats_task, return_exceptions=True)
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        raise HTTPException(status_code=502, detail="The platform integration could not retrieve video details.") from exc

    if metadata.platform.strip().lower() != platform.id:
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        raise HTTPException(status_code=502, detail="The platform integration returned mismatched video metadata.")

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
        return result
    except Exception as exc:
        await asyncio.to_thread(_record_metric, "search_failure", platform.id)
        raise HTTPException(status_code=502, detail="The platform integration returned invalid video details.") from exc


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
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    adapter = adapter_registry.get(platform.id)
    if adapter is None:
        raise HTTPException(status_code=503, detail="This platform has no enabled, permitted download integration.")

    metadata_task = asyncio.create_task(adapter.get_metadata(canonical_url))
    formats_task = asyncio.create_task(adapter.get_formats(canonical_url))
    try:
        metadata, formats = await asyncio.wait_for(asyncio.gather(metadata_task, formats_task), timeout=15)
    except TimeoutError as exc:
        metadata_task.cancel()
        formats_task.cancel()
        await asyncio.gather(metadata_task, formats_task, return_exceptions=True)
        raise HTTPException(status_code=504, detail="The platform integration took too long to respond.") from exc
    except Exception as exc:
        metadata_task.cancel()
        formats_task.cancel()
        await asyncio.gather(metadata_task, formats_task, return_exceptions=True)
        raise HTTPException(status_code=502, detail="The platform integration could not verify this video.") from exc

    if metadata.platform.strip().lower() != platform.id or not metadata.source_id:
        raise HTTPException(status_code=502, detail="The platform integration returned invalid video identity.")
    selected_format = next((item for item in formats if item.format_id == request.format_id), None)
    if selected_format is None:
        raise HTTPException(status_code=422, detail="The selected format is not available for this video.")

    browser_token = http_request.headers.get("x-awrlod-client-token")
    owner_hash = _job_owner_hash(browser_token)
    try:
        quota_service = QuotaService.from_environment()
        reservation = await asyncio.to_thread(
            quota_service.reserve_download,
            resolve_client_ip(http_request),
            _video_quota_key(platform.id, metadata.source_id),
            browser_token,
        )
    except QuotaConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Download quotas are not configured.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid client identity.") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Download quota service is temporarily unavailable.") from exc

    if reservation.status == "limit_reached":
        raise HTTPException(status_code=429, detail="Daily download limit reached.", headers={"Retry-After": "86400"})
    if reservation.status == "already_downloaded":
        raise HTTPException(status_code=409, detail="This video has already been downloaded today.")
    if reservation.status == "in_progress":
        raise HTTPException(status_code=409, detail="A download for this video is already in progress.")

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
        )
    except Exception as exc:
        await asyncio.to_thread(quota_service.release_download, reservation.reservation_id)
        raise HTTPException(status_code=503, detail="Download job storage is not configured or unavailable.") from exc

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
                raise HTTPException(status_code=422, detail="Remove duplicate video links before continuing.")
            if adapter_registry.get(platform.id) is None:
                raise HTTPException(status_code=503, detail="A selected platform has no enabled download integration.")
            prepared.append({"url": canonical_url, "platform": platform.id, "format_id": item.format_id})
    except InvalidVideoURL as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    adapters = [adapter_registry.get(str(entry["platform"])) for entry in prepared]
    validation_tasks = []
    for adapter, entry in zip(adapters, prepared):
        if adapter is None:
            raise HTTPException(status_code=503, detail="A selected platform has no enabled download integration.")
        validation_tasks.append(asyncio.create_task(adapter.get_metadata(str(entry["url"]))))
        validation_tasks.append(asyncio.create_task(adapter.get_formats(str(entry["url"]))))
    try:
        validation_results = await asyncio.wait_for(asyncio.gather(*validation_tasks), timeout=20)
    except TimeoutError as exc:
        for task in validation_tasks:
            task.cancel()
        await asyncio.gather(*validation_tasks, return_exceptions=True)
        raise HTTPException(status_code=504, detail="A platform took too long to verify the selected videos.") from exc
    except Exception as exc:
        for task in validation_tasks:
            task.cancel()
        await asyncio.gather(*validation_tasks, return_exceptions=True)
        raise HTTPException(status_code=502, detail="Could not verify all selected videos and formats.") from exc
    for index, entry in enumerate(prepared):
        metadata = validation_results[index * 2]
        formats = validation_results[index * 2 + 1]
        if metadata.platform.strip().lower() != entry["platform"] or not metadata.source_id:
            raise HTTPException(status_code=502, detail="A platform returned invalid video identity.")
        selected = next((option for option in formats if option.format_id == entry["format_id"]), None)
        if selected is None:
            raise HTTPException(status_code=422, detail="One selected format is no longer available. Search that video again.")
        entry["height"] = selected.height or 0
        quota_video_ids.append(_video_quota_key(str(entry["platform"]), metadata.source_id))
    try:
        quota_service = QuotaService.from_environment()
        store = JobStore.from_environment()
    except (QuotaConfigurationError, JobConfigurationError) as exc:
        raise HTTPException(status_code=503, detail="Bulk download storage or quotas are not configured.") from exc
    browser_token = http_request.headers.get("x-awrlod-client-token")
    owner_hash = _job_owner_hash(browser_token)
    peer_ip = resolve_client_ip(http_request)
    try:
        for video_id in quota_video_ids:
            reservation = await asyncio.to_thread(quota_service.reserve_download, peer_ip, video_id, browser_token)
            if reservation.status != "reserved" or not reservation.reservation_id:
                status_code = 429 if reservation.status == "limit_reached" else 409
                detail = "Daily download limit reached." if status_code == 429 else "One selected video was already downloaded or is processing."
                raise HTTPException(status_code=status_code, detail=detail)
            reservations.append(reservation.reservation_id)
        job_id = await asyncio.to_thread(store.create, owner_hash, "__bulk__", "__bulk__", json.dumps(prepared, separators=(",", ":")), ",".join(reservations), ttl_seconds=7200, now=time.time())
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
        raise HTTPException(status_code=503, detail="Bulk download storage is unavailable.") from exc

@app.get("/api/v1/jobs/{job_id}", response_model=DownloadJobResponse)
async def get_download_job(job_id: str, http_request: Request) -> DownloadJobResponse:
    owner_hash = _job_owner_hash(http_request.headers.get("x-awrlod-client-token"))
    try:
        store = JobStore.from_environment()
    except JobConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Download job storage is unavailable.") from exc
    job = await asyncio.to_thread(store.get_owned, job_id, owner_hash)
    if job is None:
        raise HTTPException(status_code=404, detail="Download job not found.")
    download_url = None
    if job.status == "completed" and job.download_token_expires_at:
        expiry = min(int(job.download_token_expires_at), int(job.expires_at), int(time.time()) + 300)
        try:
            token = issue_download_token(job.id, expiry)
            download_url = f"/api/v1/downloads/{token}"
        except DownloadTokenError as exc:
            raise HTTPException(status_code=503, detail="Download delivery is not configured.") from exc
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
        raise HTTPException(status_code=404, detail="Download link is invalid or expired.") from exc
    item = await asyncio.to_thread(store.get_completed_file, job_id, now=time.time())
    if item is None:
        raise HTTPException(status_code=404, detail="Download link is invalid or expired.")
    raw_path, filename, content_type, _size = item
    root = Path(backend_data_path("AWRLOD_TEMP_STORAGE", ".data/media"))
    unresolved_path = Path(raw_path)
    file_path = unresolved_path.resolve()
    if unresolved_path.is_symlink() or file_path.parent != root or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Download file is no longer available.")
    return FileResponse(
        path=file_path,
        media_type=content_type,
        filename=filename,
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        background=BackgroundTask(_finish_delivery, file_path, _size),
    )
