"""Strict contracts for explicitly authorized platform integrations.

Concrete adapters must use documented provider APIs and must not bypass
authentication, DRM, paywalls, access controls, or platform rate limits.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class VideoMetadata:
    platform: str
    source_id: str
    title: str
    thumbnail_url: str | None
    duration_seconds: int | None
    creator_name: str | None = None
    thumbnail_width: int | None = None
    thumbnail_height: int | None = None


@dataclass(frozen=True, slots=True)
class MediaFormat:
    format_id: str
    container: str
    video_codec: str | None
    audio_codec: str | None
    width: int | None
    height: int | None
    bitrate_kbps: int | None
    file_size_bytes: int | None
    has_video: bool
    has_audio: bool


@dataclass(frozen=True, slots=True)
class DownloadAsset:
    """A provider-authorized media source, never a user-controlled URL."""
    source_url: str
    content_type: str | None
    expected_size_bytes: int | None
    filename: str
    expires_at_epoch: int | None = None


class PlatformAdapter(ABC):
    """Implement only after the provider's written scope is reviewed."""

    platform_id: str
    display_name: str

    @abstractmethod
    async def get_metadata(self, canonical_url: str) -> VideoMetadata:
        """Return metadata for a resource the caller is authorized to access."""
        raise NotImplementedError

    @abstractmethod
    async def get_formats(self, canonical_url: str) -> list[MediaFormat]:
        """Return only formats the provider explicitly makes available."""
        raise NotImplementedError

    @abstractmethod
    async def create_download_asset(
        self, canonical_url: str, format_id: str
    ) -> DownloadAsset:
        """Create a short-lived authorized asset reference for a chosen format."""
        raise NotImplementedError

    @abstractmethod
    async def close(self) -> None:
        """Release HTTP sessions and provider resources."""
        raise NotImplementedError
