# Awrlod API Contract

**Version:** 0.3  
**Status:** Inspection, adapter-backed metadata discovery, and single-node download job lifecycle implemented. No provider adapter is enabled.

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

## GET /jobs/{job_id}

Requires the same `X-Awrlod-Client-Token` browser session that created the job. The Next.js `/api/jobs/{jobId}` proxy forwards the HttpOnly cookie and rewrites the signed delivery path to the same-origin `/api/deliver/{token}` route. A job belonging to another session is returned as 404.

States: `queued`, `processing`, `completed`, `failed`, `expired`.

When completed, the response includes a five-minute `download_url` and file metadata. The signed URL expires no later than the job's one-hour expiry.

## GET /downloads/{signed_token}

Verifies the HMAC signature and token expiry, checks that the job is completed and not expired, and streams the file from private temporary storage. The token is a bearer credential. Reverse-proxy access logs and analytics must redact this path segment.

## Operational notes

- The API and worker must share the same persistent SQLite files and Fernet encryption key on a single node.
- The worker runs separately with `python -m app.worker`.
- The worker requires exact reviewed CDN hostnames in `AWRLOD_MEDIA_HOSTS`, rejects redirects, checks public DNS answers, and enforces a configurable byte cap. Production also requires outbound egress firewall rules to prevent DNS rebinding and private-network access.
- Job source URLs are encrypted at rest; raw URLs are not written to the quota ledger.
- Job TTL is one hour; signed delivery tokens last at most five minutes per issuance. The worker deletes expired files and releases abandoned quota reservations.
- Current storage and SQLite implementation is single-node only. Use shared transactional storage and a shared private media store before horizontal scaling.
- The worker currently transfers one playable asset. FFmpeg merging of separate audio/video tracks is not implemented yet.
- No platform can be downloaded until a documented, authorized adapter is registered.
