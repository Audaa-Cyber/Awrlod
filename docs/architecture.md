# Awrlod — Architecture Design

**Version:** 0.5  
**Status:** API, quota ledger, durable single-node job lifecycle, worker lease/recovery, signed delivery, and temporary cleanup implemented. Provider adapters remain disabled.

## 1. Architectural approach

Use a modular application with independently scalable background workers. Keep media workloads out of request-serving web processes. Treat external URLs, provider responses, and media files as untrusted input.

## 2. Stack

- Frontend: Next.js, React, TypeScript.
- Backend API: Python and FastAPI.
- Adapter contracts: asynchronous Python interfaces and explicit registry.
- Durable job state: SQLite WAL for single-node development; PostgreSQL required for multi-replica production.
- Worker: independent Python process with atomic leases and bounded media transfer.
- Media processing: FFmpeg merging/remuxing planned; current worker transfers one playable asset.
- Media storage: private local temporary directory for single-node development; private object storage with lifecycle expiry required for production.

## 3. Components

| Component | Responsibility | Status |
|---|---|---|
| Frontend | URL input, preview, format selection, job creation, status polling, signed download link | Implemented; provider adapters remain unavailable |
| API | Validation, platform recognition, adapter-backed metadata and job endpoints | Implemented; no provider adapter enabled |
| URL validator | HTTPS and explicit platform host checks | Implemented; network-free |
| API hardening | 16 KiB streamed request limit and defensive headers | Implemented |
| Adapter contract | Metadata, format, and authorized asset interfaces | Implemented |
| Adapter registry | Explicit registration of reviewed integrations | Empty by default |
| Quota service | HMAC-pseudonymized daily search and download reservations | Implemented; single-node SQLite |
| Job store | Persistent state, encrypted URL payload, owner scope, lease, retry and expiry | Implemented; single-node SQLite |
| Worker | Lease renewal, recovery, bounded authorized asset transfer | Implemented; requires registered adapter and CDN host allowlist |
| Signed delivery | HMAC token verification and private FileResponse delivery | Implemented |
| Cleanup | Expired job/file cleanup and abandoned quota release | Implemented in worker loop |
| Provider clients | Documented API/OAuth communication | Not implemented |
| Frontend job experience | Create job, poll status, initiate signed delivery | Implemented through Next.js API proxies |

## 4. API and job lifecycle

- `GET /api/v1/health`
- `GET /api/v1/platforms`
- `POST /api/v1/inspect`
- `POST /api/v1/search`
- `POST /api/v1/downloads`
- `GET /api/v1/jobs/{job_id}`
- `GET /api/v1/downloads/{signed_token}`

The Next.js client uses `/api/downloads`, `/api/jobs/{jobId}`, and `/api/deliver/{token}` as same-origin proxies. The download proxy forwards the HttpOnly browser session token; the delivery proxy redirects only after validating the signed token shape.

A download request revalidates the URL, verifies the selected format against the adapter's current format list, reserves quota, encrypts the canonical URL into the job record, and returns a job ID. The browser session token is never stored directly; ownership is an HMAC digest.

The worker atomically claims queued jobs or jobs whose prior lease expired. It renews a 90-second lease while processing. Attempts are capped at three. A worker can mark a job complete only while it still owns an unexpired lease. Terminal failures release quota reservations. The worker periodically reaps expired jobs, deletes their private media files, and releases abandoned reservations.

Completed files are stored outside the web root. The job status endpoint issues a five-minute HMAC-signed delivery token, bounded by the job's one-hour lifetime. The delivery endpoint verifies the signature and expiry, checks the job state and storage path, then streams the file with no-store headers. Tokens are bearer credentials: redact them from reverse-proxy access logs and analytics.

The source URL is encrypted at rest with Fernet. The encryption key must remain stable and be shared by the API and worker. Losing or rotating it without re-encrypting queued records makes those jobs unrecoverable.

## 5. Worker network boundary

The worker accepts only HTTPS media URLs on exact hostnames configured in `AWRLOD_MEDIA_HOSTS`, rejects redirects, checks DNS answers for public IP addresses, limits response size, validates media content type, and uses bounded request timeouts. This is defense in depth, not complete DNS-rebinding protection: production must enforce network-level egress rules that prevent access to private, loopback, link-local, and cloud metadata networks. Provider adapters must return only short-lived, authorized asset URLs on reviewed CDN hosts.

The worker currently transfers a single playable asset. FFmpeg stream merging/remuxing, sandboxing, CPU/memory limits, and production object storage remain follow-up work.

## 6. Platform adapter boundary

A concrete adapter implements `get_metadata`, `get_formats`, `create_download_asset`, and `close`. The registry starts empty. Do not register an adapter until provider permissions, documented API scope, credentials, and contract tests are reviewed. Technical extractor support does not grant permission to download content.

## 7. Scaling and hosting gate

The current SQLite job/quota stores and local media directory are single-node only. Horizontal deployment requires a shared transactional database for atomic leases and quotas, shared private object storage, distributed worker coordination, and lifecycle policies. Verify outbound networking, FFmpeg support, CPU/RAM, bandwidth, worker runtime limits, and persistent storage before selecting production hosting.
