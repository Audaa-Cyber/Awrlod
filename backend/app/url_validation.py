"""Strict, network-free validation for submitted video URLs."""
import ipaddress
from urllib.parse import urlsplit

from app.platforms import Platform, identify_platform


class InvalidVideoURL(ValueError):
    """Raised when a submitted URL is not safe or supported."""


def validate_video_url(raw_url: str) -> tuple[str, Platform]:
    if not isinstance(raw_url, str):
        raise InvalidVideoURL("Enter a valid video URL.")

    candidate = raw_url.strip()
    if not candidate or len(candidate) > 2048:
        raise InvalidVideoURL("Enter a valid video URL.")
    if any(ord(char) < 32 or ord(char) == 127 for char in candidate):
        raise InvalidVideoURL("The URL contains invalid control characters.")

    try:
        parsed = urlsplit(candidate)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise InvalidVideoURL("The URL is malformed.") from exc

    if parsed.scheme.lower() != "https":
        raise InvalidVideoURL("Only HTTPS video links are accepted.")
    if not parsed.netloc or not hostname:
        raise InvalidVideoURL("The URL must include a hostname.")
    if parsed.username is not None or parsed.password is not None:
        raise InvalidVideoURL("URLs containing credentials are not accepted.")
    if port not in (None, 443):
        raise InvalidVideoURL("Custom ports are not accepted.")

    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        raise InvalidVideoURL("IP-address URLs are not accepted.")

    if not hostname.isascii():
        raise InvalidVideoURL("Internationalized hostnames are not accepted.")

    normalized_host = hostname.lower().rstrip(".")
    if normalized_host == "localhost" or normalized_host.endswith((".localhost", ".local")):
        raise InvalidVideoURL("Local network addresses are not accepted.")

    platform = identify_platform(normalized_host)
    if platform is None:
        raise InvalidVideoURL("This video platform is not supported.")

    # The URL is returned for immediate in-memory use only. Callers must not
    # persist or log it. This function performs no DNS lookup or HTTP request.
    return candidate, platform
