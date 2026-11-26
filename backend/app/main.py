"""Awrlod API entry point.

This first backend milestone validates URLs and reports platform availability.
It intentionally does not fetch metadata or media.
"""
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.platforms import PLATFORMS
from app.adapters.registry import adapter_registry
from app.security import ApiHardeningMiddleware
from app.schemas import (
    InspectRequest,
    InspectResponse,
    PlatformResponse,
    PlatformsResponse,
)
from app.url_validation import InvalidVideoURL, validate_video_url

app = FastAPI(
    title="Awrlod API",
    version="0.1.0",
    description="Privacy-conscious video link validation and platform availability API.",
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
                integration_status=("available" if adapter_registry.is_available(platform.id) else "unavailable"),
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

    return InspectResponse(
        platform=platform.id,
        platform_name=platform.name,
        integration_status=("available" if adapter_registry.is_available(platform.id) else "unavailable"),
        message=(
            "This platform is recognized, but its permitted integration "
            "is not enabled. Awrlod has not fetched or stored this URL."
        ),
    )
