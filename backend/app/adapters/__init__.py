"""Platform integration contracts and registry."""

from app.adapters.base import (
    DownloadAsset,
    MediaFormat,
    PlatformAdapter,
    VideoMetadata,
)
from app.adapters.registry import AdapterRegistry, adapter_registry

__all__ = [
    "AdapterRegistry",
    "DownloadAsset",
    "MediaFormat",
    "PlatformAdapter",
    "VideoMetadata",
    "adapter_registry",
]
