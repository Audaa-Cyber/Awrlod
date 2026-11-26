"""Platform recognition and integration availability.

Recognition is not permission to retrieve or download media.
No network requests are made by this module.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Platform:
    id: str
    name: str
    hosts: frozenset[str]
    integration_status: str = "unavailable"


PLATFORMS: tuple[Platform, ...] = (
    Platform("youtube", "YouTube", frozenset({
        "youtube.com", "www.youtube.com", "m.youtube.com",
        "music.youtube.com", "youtu.be",
    })),
    Platform("tiktok", "TikTok", frozenset({
        "tiktok.com", "www.tiktok.com", "m.tiktok.com",
        "vm.tiktok.com", "vt.tiktok.com",
    })),
    Platform("instagram", "Instagram", frozenset({
        "instagram.com", "www.instagram.com",
    })),
    Platform("facebook", "Facebook", frozenset({
        "facebook.com", "www.facebook.com", "m.facebook.com", "fb.watch",
    })),
    Platform("x", "X", frozenset({
        "x.com", "www.x.com", "mobile.x.com",
        "twitter.com", "www.twitter.com", "t.co",
    })),
)

_HOST_TO_PLATFORM = {
    host: platform
    for platform in PLATFORMS
    for host in platform.hosts
}


def identify_platform(hostname: str) -> Platform | None:
    """Return a platform only for an explicitly recognized hostname."""
    return _HOST_TO_PLATFORM.get(hostname.lower().rstrip("."))
