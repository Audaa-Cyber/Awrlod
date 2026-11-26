# Awrlod API Contract

**Version:** 0.2  
**Status:** URL inspection and adapter-backed metadata discovery implemented. No concrete provider adapter is enabled.

## Base path

`/api/v1`

## GET /health

Returns service health.

```json
{
  "status": "ok",
  "service": "awrlod-api"
}
```

## GET /platforms

Returns all five target platforms and their adapter state. A platform is available only when its reviewed adapter is registered at startup.

## POST /inspect

Validates the URL against the explicit platform host allowlist and returns the recognized platform and integration state. This endpoint does not fetch metadata or media.

Request:

```json
{ "url": "https://youtu.be/example" }
```

## POST /search

Uses the registered adapter for the recognized platform to retrieve metadata and its actual available formats. The endpoint does not create a download asset and does not persist the submitted URL.

Request:

```json
{ "url": "https://youtu.be/example" }
```

Successful response shape:

```json
{
  "metadata": {
    "platform": "youtube",
    "source_id": "provider-video-id",
    "title": "Provider supplied title",
    "thumbnail_url": "https://cdn.example.test/thumbnail.jpg",
    "duration_seconds": 90,
    "creator_name": "Creator"
  },
  "formats": [
    {
      "format_id": "provider-format-id",
      "container": "mp4",
      "video_codec": "h264",
      "audio_codec": "aac",
      "width": 1920,
      "height": 1080,
      "bitrate_kbps": 4000,
      "file_size_bytes": 123456,
      "has_video": true,
      "has_audio": true
    }
  ]
}
```

The response contains only values returned by the adapter. Awrlod must not synthesize resolutions or formats.

### Error responses

- `422`: malformed, unsupported, or unsafe URL.
- `429`: the daily browser-session or aggregate IP search quota has been reached.\n- `503`: no permitted adapter is enabled or quota storage is not configured.
- `504`: adapter exceeded the 15-second discovery timeout.
- `502`: adapter failed or returned invalid/mismatched data.

## Privacy and security notes

- Do not log request bodies or submitted URLs.
- Do not add URL values to analytics or persistent storage.
- Adapters may use only reviewed provider APIs and documented permissions.
- Before enabling outbound requests, enforce connection-time DNS/IP validation, redirect revalidation, DNS-rebinding protection, egress restrictions, strict timeouts, and response-size limits.
- Search consumes one of 20 daily searches per browser session after a permitted adapter is found, with a 100-search aggregate ceiling per IP. The Next.js proxy issues a random HttpOnly session cookie and forwards its token to the API. Counters are keyed by HMAC digests, not raw IPs or browser tokens. Downloads are reserved at 10 unique videos per browser session and 50 per IP per UTC day.
- Search does not reserve download quota and does not create a download job. Download reservations are provided by the quota service for the future download-job endpoint.
