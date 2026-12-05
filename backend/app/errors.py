"""User-facing error mapping for Awrlod.

Maps internal exceptions and worker error codes to safe, actionable messages
that can be shown to users without exposing implementation details.

Categories:
  validation  - The user's input needs to change (bad URL, missing selection).
  connection  - Network or temporary service problem (retryable).
  platform    - Platform-specific restriction or unsupported content.
  quota       - Daily search or download limit reached.
  expired     - Session or download link has expired.
  unexpected  - Something went wrong that we cannot classify (retryable).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class UserError:
    """A safe error to show a user.

    message: what happened, in plain language.
    action:  what the user should do next.
    category: UI styling bucket (validation, connection, platform, quota, expired, unexpected).
    status_code: HTTP status code to return.
    """
    message: str
    action: str
    category: str
    status_code: int


# ---------------------------------------------------------------------------
# Validation errors (user input needs to change)
# ---------------------------------------------------------------------------

VALID_URL = UserError(
    message="Please enter a valid video link.",
    action="Paste the full link and try again.",
    category="validation",
    status_code=422,
)

URL_CONTROL_CHARS = UserError(
    message="The link contains characters that aren't allowed.",
    action="Paste a clean link without hidden characters and try again.",
    category="validation",
    status_code=422,
)

URL_MALFORMED = UserError(
    message="That link doesn't look like a valid web address.",
    action="Check the link and paste it again.",
    category="validation",
    status_code=422,
)

URL_HTTPS_ONLY = UserError(
    message="Only secure HTTPS links are supported.",
    action="Use an HTTPS link (starting with https://).",
    category="validation",
    status_code=422,
)

URL_HOSTNAME_REQUIRED = UserError(
    message="The link is missing a website address.",
    action="Paste a complete link, including the domain.",
    category="validation",
    status_code=422,
)

URL_CREDENTIALS = UserError(
    message="Links containing usernames or passwords aren't accepted.",
    action="Use a public link without login credentials.",
    category="validation",
    status_code=422,
)

URL_CUSTOM_PORT = UserError(
    message="Non-standard ports aren't allowed in links.",
    action="Use a standard https:// link without a port number.",
    category="validation",
    status_code=422,
)

URL_IP_ADDRESS = UserError(
    message="Links to raw IP addresses aren't accepted.",
    action="Use a domain name (for example, youtube.com) instead.",
    category="validation",
    status_code=422,
)

URL_INTERNATIONALIZED = UserError(
    message="Links with non-ASCII domain names aren't accepted.",
    action="Use a standard domain name.",
    category="validation",
    status_code=422,
)

URL_LOCAL = UserError(
    message="Local network addresses aren't accepted.",
    action="Use a public internet link.",
    category="validation",
    status_code=422,
)

URL_PLATFORM_NOT_SUPPORTED = UserError(
    message="This video platform isn't supported yet.",
    action="Try a link from YouTube, TikTok, Instagram, Facebook, or X.",
    category="validation",
    status_code=422,
)

BODY_TOO_LARGE = UserError(
    message="Your request is too large.",
    action="Try again with a shorter message or fewer links.",
    category="validation",
    status_code=413,
)

INVALID_JSON = UserError(
    message="The request couldn't be understood.",
    action="Try again, or refresh the page if it keeps happening.",
    category="validation",
    status_code=400,
)

MISSING_BROWSER_SESSION = UserError(
    message="Your session has expired.",
    action="Refresh the page and try again.",
    category="expired",
    status_code=400,
)

MISSING_FORMAT = UserError(
    message="Please choose a quality before downloading.",
    action="Select one of the available formats and try again.",
    category="validation",
    status_code=422,
)

FORMAT_NOT_AVAILABLE = UserError(
    message="That quality is no longer available for this video.",
    action="Search for the video again to see current options.",
    category="platform",
    status_code=422,
)

DUPLICATE_LINKS = UserError(
    message="You've included the same link more than once.",
    action="Remove the duplicate links and try again.",
    category="validation",
    status_code=422,
)

BULK_ITEM_COUNT = UserError(
    message="Please add between 1 and 8 video links.",
    action="Keep your list to eight links or fewer, one per line.",
    category="validation",
    status_code=422,
)

BULK_INVALID_ITEM = UserError(
    message="One of the links or formats isn't valid.",
    action="Check each link and selected quality, then try again.",
    category="validation",
    status_code=422,
)

# ---------------------------------------------------------------------------
# Connection errors (temporary, retryable)
# ---------------------------------------------------------------------------

SERVICE_UNREACHABLE = UserError(
    message="We're having trouble connecting to the download service.",
    action="Check your internet connection and try again.",
    category="connection",
    status_code=503,
)

API_INVALID_RESPONSE = UserError(
    message="The service returned an unexpected response.",
    action="Try again in a moment.",
    category="connection",
    status_code=502,
)

PLATFORM_TOO_SLOW = UserError(
    message="The platform took too long to respond.",
    action="Try again in a moment.",
    category="connection",
    status_code=504,
)

DOWNLOAD_TOO_SLOW = UserError(
    message="The download took too long and was stopped.",
    action="Try again. If the video is very long, it may not be supported.",
    category="connection",
    status_code=504,
)

WORKER_UNAVAILABLE = UserError(
    message="The download service is temporarily unavailable.",
    action="Try again shortly.",
    category="connection",
    status_code=503,
)

WORKER_LOST = UserError(
    message="Your download was interrupted while processing.",
    action="Please try again.",
    category="connection",
    status_code=503,
)

WORKER_SHUTDOWN = UserError(
    message="The download service restarted while your job was running.",
    action="Please try again.",
    category="connection",
    status_code=503,
)

# ---------------------------------------------------------------------------
# Platform errors (content or integration restrictions)
# ---------------------------------------------------------------------------

PLATFORM_NOT_ENABLED = UserError(
    message="Downloads from this platform aren't available right now.",
    action="Try a different platform or check back later.",
    category="platform",
    status_code=503,
)

NO_FORMATS_AVAILABLE = UserError(
    message="We found the video, but the platform didn't provide a downloadable format.",
    action="Try another public video or check back later. Some platforms restrict media access.",
    category="platform",
    status_code=422,
)

PLATFORM_EXTRACTION_FAILED = UserError(
    message="We couldn't get this video's details from the platform.",
    action="Try again in a moment. If it keeps happening, the video may not be supported.",
    category="platform",
    status_code=502,
)

PLATFORM_MISMATCH = UserError(
    message="The platform returned unexpected information for this link.",
    action="Try a different link, or search again.",
    category="platform",
    status_code=502,
)

PLAYLIST_NOT_SUPPORTED = UserError(
    message="This link points to a playlist or multiple videos.",
    action="Use a link to a single video instead.",
    category="platform",
    status_code=502,
)

METADATA_INCOMPLETE = UserError(
    message="The platform didn't return enough information about this video.",
    action="Try a different link, or try again later.",
    category="platform",
    status_code=502,
)

UNSUPPORTED_CONTENT_TYPE = UserError(
    message="This type of content isn't supported on that platform.",
    action="Try a video link instead of a photo, story, or album post.",
    category="platform",
    status_code=502,
)

MEDIA_FILE_TOO_LARGE = UserError(
    message="This file is larger than the allowed download size.",
    action="Choose a lower quality, or try a shorter video.",
    category="platform",
    status_code=502,
)

BULK_FILE_TOO_LARGE = UserError(
    message="The selected videos are larger than the allowed bulk size.",
    action="Choose fewer videos or lower qualities, then try again.",
    category="platform",
    status_code=502,
)

FFMPEG_FAILED = UserError(
    message="The video and audio streams couldn't be combined.",
    action="Try choosing a different quality, or try again later.",
    category="platform",
    status_code=502,
)

EMPTY_MEDIA_FILE = UserError(
    message="The downloaded file was empty or incomplete.",
    action="Try again, or choose a different quality.",
    category="platform",
    status_code=502,
)

DOWNLOAD_OUTPUT_INVALID = UserError(
    message="The download didn't produce a usable file.",
    action="Try again, or choose a different quality.",
    category="platform",
    status_code=502,
)

PROVIDER_DOWNLOAD_FAILED = UserError(
    message="The platform didn't allow the download to finish.",
    action="Try again. If it keeps happening, this video may not be downloadable.",
    category="platform",
    status_code=502,
)

FORMAT_NO_LONGER_AVAILABLE = UserError(
    message="That quality is no longer available for this video.",
    action="Search for the video again to see current options.",
    category="platform",
    status_code=422,
)

# ---------------------------------------------------------------------------
# Quota errors (daily limits)
# ---------------------------------------------------------------------------

SEARCH_LIMIT_REACHED = UserError(
    message="You've reached today's search limit.",
    action="Come back after midnight UTC to search again.",
    category="quota",
    status_code=429,
)

DOWNLOAD_LIMIT_REACHED = UserError(
    message="You've reached today's download limit.",
    action="Come back after midnight UTC to download again.",
    category="quota",
    status_code=429,
)

VIDEO_ALREADY_DOWNLOADED = UserError(
    message="You've already downloaded this video today.",
    action="Come back after midnight UTC to download it again.",
    category="quota",
    status_code=409,
)

VIDEO_IN_PROGRESS = UserError(
    message="A download for this video is already in progress.",
    action="Wait for it to finish, or check your existing downloads.",
    category="quota",
    status_code=409,
)

QUOTA_NOT_CONFIGURED = UserError(
    message="Search and download limits aren't configured on this server.",
    action="Please contact the site operator.",
    category="quota",
    status_code=503,
)

QUOTA_UNAVAILABLE = UserError(
    message="The download limit service is temporarily unavailable.",
    action="Try again shortly.",
    category="quota",
    status_code=503,
)

# ---------------------------------------------------------------------------
# Expired errors (session, download link, job)
# ---------------------------------------------------------------------------

JOB_NOT_FOUND = UserError(
    message="This download job is no longer available.",
    action="Search again to create a new download.",
    category="expired",
    status_code=404,
)

DOWNLOAD_LINK_INVALID = UserError(
    message="This download link is invalid or has expired.",
    action="Search again to create a new download.",
    category="expired",
    status_code=404,
)

DOWNLOAD_LINK_USED = UserError(
    message="This download link has already been used or has expired.",
    action="Search again to create a new download.",
    category="expired",
    status_code=404,
)

DOWNLOAD_FILE_GONE = UserError(
    message="The downloaded file is no longer available.",
    action="Search again to create a new download.",
    category="expired",
    status_code=404,
)

JOB_STORAGE_UNAVAILABLE = UserError(
    message="Download records can't be saved right now.",
    action="Try again shortly.",
    category="connection",
    status_code=503,
)

DOWNLOAD_DELIVERY_NOT_CONFIGURED = UserError(
    message="File delivery isn't configured on this server.",
    action="Please contact the site operator.",
    category="unexpected",
    status_code=503,
)

JOB_EXPIRED_BEFORE_COMPLETE = UserError(
    message="This download job expired before it finished.",
    action="Search again to create a new download.",
    category="expired",
    status_code=404,
)

# ---------------------------------------------------------------------------
# Admin errors
# ---------------------------------------------------------------------------

ADMIN_NOT_CONFIGURED = UserError(
    message="Administrator access isn't configured on this server.",
    action="Please contact the site operator.",
    category="unexpected",
    status_code=503,
)

ADMIN_INVALID_CREDENTIALS = UserError(
    message="Invalid administrator credentials.",
    action="Check your username and password and try again.",
    category="validation",
    status_code=401,
)

ADMIN_SESSION_EXPIRED = UserError(
    message="Your administrator session has expired.",
    action="Sign in again.",
    category="expired",
    status_code=401,
)

ADMIN_RATE_LIMITED = UserError(
    message="Too many sign-in attempts.",
    action="Try again in 15 minutes.",
    category="quota",
    status_code=429,
)

ADMIN_CROSS_ORIGIN = UserError(
    message="That request wasn't allowed.",
    action="Try signing in from the admin page directly.",
    category="validation",
    status_code=403,
)

ADMIN_INVALID_WINDOW = UserError(
    message="Please choose a 7, 30, or 90 day reporting window.",
    action="Select one of the available time periods.",
    category="validation",
    status_code=422,
)

# ---------------------------------------------------------------------------
# Unexpected fallback
# ---------------------------------------------------------------------------

UNEXPECTED_ERROR = UserError(
    message="Something went wrong while processing your request.",
    action="Please try again. If it keeps happening, try refreshing the page.",
    category="unexpected",
    status_code=500,
)


# ---------------------------------------------------------------------------
# Mapper: internal exception / error code -> UserError
# ---------------------------------------------------------------------------

_INTERNAL_TO_USER: dict[str, UserError] = {
    # url_validation
    "Enter a valid video URL.": VALID_URL,
    "The URL contains invalid control characters.": URL_CONTROL_CHARS,
    "The URL is malformed.": URL_MALFORMED,
    "Only HTTPS video links are accepted.": URL_HTTPS_ONLY,
    "The URL must include a hostname.": URL_HOSTNAME_REQUIRED,
    "URLs containing credentials are not accepted.": URL_CREDENTIALS,
    "Custom ports are not accepted.": URL_CUSTOM_PORT,
    "IP-address URLs are not accepted.": URL_IP_ADDRESS,
    "Internationalized hostnames are not accepted.": URL_INTERNATIONALIZED,
    "Local network addresses are not accepted.": URL_LOCAL,
    "This video platform is not supported.": URL_PLATFORM_NOT_SUPPORTED,
    # extraction codes
    "url_type_not_supported": UNSUPPORTED_CONTENT_TYPE,
    "provider_extraction_failed": PLATFORM_EXTRACTION_FAILED,
    "provider_mismatch": PLATFORM_MISMATCH,
    "single_video_required": PLAYLIST_NOT_SUPPORTED,
    "metadata_incomplete": METADATA_INCOMPLETE,
    # download / worker codes
    "download_timed_out": DOWNLOAD_TOO_SLOW,
    "provider_download_failed": PROVIDER_DOWNLOAD_FAILED,
    "ffmpeg_processing_failed": FFMPEG_FAILED,
    "media_file_too_large": MEDIA_FILE_TOO_LARGE,
    "format_no_longer_available": FORMAT_NO_LONGER_AVAILABLE,
    "lease_lost": WORKER_LOST,
    "worker_lost": WORKER_LOST,
    "worker_shutdown": WORKER_SHUTDOWN,
    "worker_processing_failed": UNEXPECTED_ERROR,
    "platform_adapter_unavailable": PLATFORM_NOT_ENABLED,
    "bulk_download_timed_out": DOWNLOAD_TOO_SLOW,
    "bulk_file_too_large": BULK_FILE_TOO_LARGE,
    "bulk_job_payload_invalid": BULK_INVALID_ITEM,
    "bulk_job_item_count_invalid": BULK_ITEM_COUNT,
    "bulk_limits_invalid": UNEXPECTED_ERROR,
    "media_asset_expired": DOWNLOAD_LINK_INVALID,
    "media_size_mismatch": EMPTY_MEDIA_FILE,
    "download_output_invalid": DOWNLOAD_OUTPUT_INVALID,
    "empty_media_file": EMPTY_MEDIA_FILE,
    "media_source_unavailable": PROVIDER_DOWNLOAD_FAILED,
    "unsupported_media_type": UNSUPPORTED_CONTENT_TYPE,
    "unsafe_media_url": UNEXPECTED_ERROR,
    "media_host_not_allowed": PLATFORM_NOT_ENABLED,
    "media_dns_failed": UNEXPECTED_ERROR,
    "unsafe_media_address": UNEXPECTED_ERROR,
    # download token codes
    "download_delivery_not_configured": DOWNLOAD_DELIVERY_NOT_CONFIGURED,
    "download_link_invalid": DOWNLOAD_LINK_INVALID,
    "download_link_expired": DOWNLOAD_LINK_INVALID,
}


def from_internal(code_or_message: str) -> UserError:
    """Return a user-safe error for an internal error code or message."""
    return _INTERNAL_TO_USER.get(code_or_message, UNEXPECTED_ERROR)


def from_exception(exc: BaseException) -> UserError:
    """Map provider failures to safe responses without leaking extractor output.

    yt-dlp/provider messages vary between releases. Recognize common refusal
    classes, but never expose the raw provider message to the browser.
    """
    if isinstance(exc, ValueError):
        mapped = from_internal(str(exc))
        if mapped is not UNEXPECTED_ERROR:
            return mapped

    message = str(exc).casefold()
    if any(term in message for term in (
        "sign in to confirm", "confirm you're not a bot", "confirm you are not a bot",
        "login required", "authentication required", "private video",
        "members-only", "age-restricted", "video unavailable",
    )):
        return PLATFORM_EXTRACTION_FAILED
    if any(term in message for term in (
        "http error 429", "too many requests", "rate limit exceeded",
    )):
        return PLATFORM_TOO_SLOW
    if any(term in message for term in (
        "timed out", "timeout", "temporary failure in name resolution",
        "connection reset", "connection refused", "network is unreachable",
    )):
        return SERVICE_UNREACHABLE
    if "unsupported url" in message:
        return UNSUPPORTED_CONTENT_TYPE
    if "no suitable extractor" in message:
        return PLATFORM_NOT_ENABLED
    return PLATFORM_EXTRACTION_FAILED


def http_detail(user_error: UserError) -> dict[str, str]:
    """Build a JSON-serializable detail body for an HTTP error response."""
    return {
        "message": user_error.message,
        "action": user_error.action,
        "category": user_error.category,
    }
