"""Awrlod API entry point.

The API validates links and delegates metadata discovery only to explicitly
registered, reviewed platform adapters. No adapter is enabled by default.
"""
import asyncio
import ipaddress
import os

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.platforms import PLATFORMS
from app.quotas import QuotaConfigurationError, QuotaService
from app.adapters.registry import adapter_registry
from app.security import ApiHardeningMiddleware
from app.schemas import (
    InspectRequest,
    InspectResponse,
    PlatformResponse,
    PlatformsResponse,
    SearchResponse,
)
from app.url_validation import InvalidVideoURL, validate_video_url

app = FastAPI(
    title="Awrlod API",
    version="0.2.0",
    description="Privacy-conscious video link validation and authorized metadata discovery API.",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)

_default_origins = "http://localhost:3000,http://127.0.0.1:3000"
_allowed_origins = [
    origin.strip()
    for origin in os.getenv("AWRLOD_CORS_ORIGINS", _default_origins).split(",")
    if origin.strip()
]
app.add_middleware(ApiHardeningMiddleware, max_body_bytes=16_384)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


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

    forwarded = request.headers.get("x-forwarded-for", "")
    first_hop = forwarded.split(",", 1)[0].strip()
    try:
        return str(ipaddress.ip_address(first_hop))
    except ValueError:
        return str(peer_ip)


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "awrlod-api"}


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
                "This platform is recognized, but its permitted integration "
                "is not enabled. Awrlod has not fetched or stored this URL."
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
        raise HTTPException(
            status_code=503,
            detail="This platform does not have an enabled, permitted integration.",
        )

    try:
        quota_service = QuotaService.from_environment()
        peer_ip = resolve_client_ip(http_request)
        browser_token = http_request.headers.get("x-awrlod-client-token")
        quota_result = await asyncio.to_thread(
            quota_service.consume_search, peer_ip, browser_token
        )
    except QuotaConfigurationError as exc:
        raise HTTPException(
            status_code=503,
            detail="Search quotas are not configured on this server.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid client identity.") from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Search quota service is temporarily unavailable.",
        ) from exc

    response.headers["X-Quota-Limit"] = str(quota_result.limit)
    response.headers["X-Quota-Remaining"] = str(quota_result.remaining)
    if not quota_result.allowed:
        raise HTTPException(
            status_code=429,
            detail="Daily search limit reached. Try again after the UTC day resets.",
            headers={"Retry-After": "86400"},
        )

    metadata_task = asyncio.create_task(adapter.get_metadata(canonical_url))
    formats_task = asyncio.create_task(adapter.get_formats(canonical_url))
    try:
        metadata, formats = await asyncio.wait_for(
            asyncio.gather(metadata_task, formats_task),
            timeout=15,
        )
    except TimeoutError as exc:
        # wait_for cancels the gather and its child tasks on timeout.
        raise HTTPException(
            status_code=504,
            detail="The platform integration took too long to respond.",
        ) from exc
    except Exception as exc:
        # Stop the sibling operation if either provider call fails.
        metadata_task.cancel()
        formats_task.cancel()
        await asyncio.gather(
            metadata_task,
            formats_task,
            return_exceptions=True,
        )
        # Do not return provider errors or submitted URLs to the client.
        raise HTTPException(
            status_code=502,
            detail="The platform integration could not retrieve video details.",
        ) from exc

    if metadata.platform.strip().lower() != platform.id:
        raise HTTPException(
            status_code=502,
            detail="The platform integration returned mismatched video metadata.",
        )

    try:
        return SearchResponse(
            metadata={
                "platform": metadata.platform,
                "source_id": metadata.source_id,
                "title": metadata.title,
                "thumbnail_url": metadata.thumbnail_url,
                "duration_seconds": metadata.duration_seconds,
                "creator_name": metadata.creator_name,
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
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="The platform integration returned invalid video details.",
        ) from exc
