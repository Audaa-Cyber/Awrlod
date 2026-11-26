# Awrlod API Contract

**Version:** 0.3  
**Status:** Inspection, adapter-backed metadata discovery, single downloads, and bounded batch ZIP jobs implemented. No provider adapter is enabled by default.

## Base path

`/api/v1`

## POST /inspect

Validates the URL against the explicit platform host allowlist and returns recognized platform and integration state. It makes no outbound requests.

Request: `{"url":"https://youtu.be/example"}`

## POST /search

Uses a registered adapter to return provider-supplied metadata and available formats. Requires the daily search quota configuration.

## POST /downloads

Creates a background job for a selected format. The platform must have an enabled adapter and the format ID must still be present in the adapter's current format list.

Request:

```json
{"url":"https://provider.example/video","format_id":"provider-format-id"}
```

The implemented Next.js `/api/downloads` proxy forwards the HttpOnly browser session cookie as `X-Awrlod-Client-Token`. The token is not accepted from browser-controlled JSON. Successful response is HTTP 202:

```json
{
  "job_id": "uuid",
  "status": "queued",
  "created_at": 0,
  "expires_at": 0,
  "attempts": 0
}
```

Quota responses: 409 for duplicate/in-progress videos, 429 when the daily download limit is reached, 503 when adapter or durable storage is unavailable.

## POST /bulk-downloads

Creates one ZIP job for 1–8 videos. Every item contains its own `url` and `format_id`; the API revalidates every URL and format and reserves the daily download quota separately for each video.

Request:

```json
{"items":[{"url":"https://provider.example/a","format_id":"format-a"},{"url":"https://provider.example/b","format_id":"format-b"}]}
```

The worker downloads up to the configured bounded concurrency, packages the files into `awrlod-downloads.zip`, and delivers that ZIP through the same signed job flow. Batch processing has a configurable total byte limit and runtime limit.

## GET /jobs/{job_id}

Requires the same `X-Awrlod-Client-Token` browser session that created the job. The Next.js `/api/jobs/{jobId}` proxy forwards the HttpOnly cookie and rewrites the signed delivery path to the same-origin `/api/deliver/{token}` route. A job belonging to another session is returned as 404.

States: `queued`, `processing`, `completed`, `failed`, `expired`.

While processing, single jobs keep `progress_percent` at zero until yt-dlp reports a usable total byte count. Bulk jobs return `progress_items`, one percentage per video; the API does not invent a batch-wide percentage. When completed, the response includes a short-lived `download_url` and file metadata. The signed URL never outlives the job (one hour for single jobs, two hours for batch jobs).

## GET /downloads/{signed_token}

Verifies the HMAC signature and token expiry, checks that the job is completed and not expired, and streams the file from private temporary storage. The token is a bearer credential. Reverse-proxy access logs and analytics must redact this path segment.

## Operational notes

- The API and worker must share the same persistent SQLite files and Fernet encryption key on a single node.
- The worker runs separately with `python -m app.worker`.
- The worker requires exact reviewed CDN hostnames in `AWRLOD_MEDIA_HOSTS`, rejects redirects, checks public DNS answers, and enforces a configurable byte cap. Production also requires outbound egress firewall rules to prevent DNS rebinding and private-network access.
- Job source URLs are encrypted at rest; raw URLs are not written to the quota ledger.
- Job TTL is one hour; signed delivery tokens last at most five minutes per issuance. The worker deletes expired files and releases abandoned quota reservations.
- Current storage and SQLite implementation is single-node only. Use shared transactional storage and a shared private media store before horizontal scaling.
- The yt-dlp worker merges separate audio/video tracks with FFmpeg without re-encoding when needed. Bulk jobs produce one ZIP archive and clean their staging files after packaging.
- No platform can be downloaded until a documented, authorized adapter is registered.
