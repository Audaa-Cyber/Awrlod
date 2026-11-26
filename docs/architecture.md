# Awrlod — Architecture Design

**Version:** 0.5  
**Status:** API, quota ledger, durable single-node job lifecycle, worker lease/recovery, signed delivery, temporary cleanup, single downloads, and bounded ZIP batches implemented. The yt-dlp adapter remains opt-in per platform.

## 1. Architectural approach

Use a modular application with independently scalable background workers. Keep media workloads out of request-serving web processes. Treat external URLs, provider responses, and media files as untrusted input.

## 2. Stack

- Frontend: Next.js, React, TypeScript.
- Backend API: Python and FastAPI.
- Adapter contracts: asynchronous Python interfaces and explicit registry.
- Durable job state: SQLite WAL for single-node development; PostgreSQL required for multi-replica production.
- Worker: independent Python process with atomic leases and bounded media transfer.
- Media processing: yt-dlp format discovery and downloads; FFmpeg merges separate streams without re-encoding.
- Media storage: private local temporary directory for single-node development; private object storage with lifecycle expiry required for production.

## 3. Components

| Component | Responsibility | Status |
|---|---|---|
| Frontend | Single and multi-link input, per-video format selection, job polling, automatic file delivery | Implemented; provider adapters remain unavailable until enabled |
| API | Validation, platform recognition, adapter-backed metadata and job endpoints | Implemented; configured yt-dlp platforms only |
| URL validator | HTTPS and explicit platform host checks | Implemented; network-free |
| API hardening | 32 KiB streamed request limit and defensive headers | Implemented |
| Adapter contract | Metadata, format, and authorized asset interfaces | Implemented |
| yt-dlp adapter | Public metadata/formats and bounded downloads for configured extractors | Implemented; opt-in per platform |
| FFmpeg | Merge separate audio/video streams | Implemented; required for split formats |
| Adapter registry | Explicit registration of reviewed integrations | Empty by default |
| Quota service | HMAC-pseudonymized daily search and download reservations | Implemented; single-node SQLite |
| Aggregate metrics | Daily page-load, search, download, resolution, and processing-time counters | Implemented; no per-user event records |
| Job store | Persistent state, encrypted URL payload, owner scope, lease, retry and expiry | Implemented; single-node SQLite |
| Worker | Lease renewal, recovery, yt-dlp subprocess, ZIP batches, file-size/time limits | Implemented; local single-node only |
| Signed delivery | HMAC token verification and private FileResponse delivery | Implemented |
| Cleanup | Expired job/file cleanup and abandoned quota release | Implemented in worker loop |
| Provider clients | yt-dlp extractor support for enabled public resources | Implemented; no cookies or access-control bypass |
| Frontend job experience | Create job, poll status, initiate signed delivery | Implemented through Next.js API proxies |

## 4. API and job lifecycle

- `GET /api/v1/health`
- `GET /api/v1/platforms`
- `POST /api/v1/inspect`
- `POST /api/v1/search`
- `POST /api/v1/downloads`
- `POST /api/v1/bulk-downloads` (1–8 items, independent format selection, one ZIP response)
- `GET /api/v1/jobs/{job_id}`
- `GET /api/v1/downloads/{signed_token}`

The Next.js client uses `/api/downloads`, `/api/bulk-downloads`, `/api/jobs/{jobId}`, and `/api/deliver/{token}` as same-origin proxies. The download proxy forwards the HttpOnly browser session token; the delivery proxy streams the file through the same origin after validating the signed token shape. This avoids sending the browser to an internal backend address.

A download request revalidates the URL, verifies the selected format against the adapter's current format list, reserves quota, encrypts the canonical URL into the job record, and returns a job ID. The browser session token is never stored directly; ownership is an HMAC digest. The UI automatically starts the download when the job completes and displays only provider-reported progress, with no fabricated percentage or timer.

Bulk requests validate every link and selected format, reserve quota independently for each unique video, and store the batch payload encrypted in one owner-scoped job. The worker processes the batch, reports actual progress for each video without inventing a batch-wide percentage, creates a ZIP with sanitized unique filenames, and commits or releases all quota reservations together. Batch size is limited to eight; total archive bytes and total processing time are bounded by environment settings.

The worker atomically claims queued jobs or jobs whose prior lease expired. It renews a 90-second lease while processing. Attempts are capped at three. A worker can mark a job complete only while it still owns an unexpired lease. Terminal failures release quota reservations. The worker periodically reaps expired jobs, deletes their private media files, and releases abandoned reservations.

Completed files are stored outside the web root. The job status endpoint issues a five-minute HMAC-signed delivery token, bounded by the job's lifetime (one hour for single downloads, two hours for batches). The delivery endpoint verifies the signature and expiry, checks the job state and storage path, streams the file with no-store headers, and deletes the temporary file after the response finishes. Tokens are bearer credentials: redact them from reverse-proxy access logs and analytics.

The source URL is encrypted at rest with Fernet. The encryption key must remain stable and be shared by the API and worker. Losing or rotating it without re-encrypting queued records makes those jobs unrecoverable.

## 5. Worker network boundary

The legacy provider-asset path accepts only HTTPS URLs on exact configured hosts, rejects redirects, checks DNS answers, and enforces byte/time limits. The yt-dlp path resolves provider CDN URLs itself, so the worker must run behind a production outbound egress policy that blocks private, loopback, link-local, and cloud metadata addresses across redirects and DNS changes. Run workers in a restricted container or isolated host with CPU, memory, process, and filesystem limits.

yt-dlp runs as a subprocess with user/system configuration disabled, no cookies, no proxy, no playlist mode, bounded retries, a maximum file size, and a hard job timeout. FFmpeg merges separate streams into Matroska without re-encoding; combined formats retain their source container when possible. yt-dlp is not guaranteed to work for every URL or every platform version.

## 6. Platform adapter boundary

A concrete adapter implements metadata and format discovery. The yt-dlp adapter additionally implements `download_to_file` so provider-signed media URLs and required headers stay inside the extractor process. `AWRLOD_YTDLP_ENABLED_PLATFORMS` is an explicit comma-separated allowlist and defaults to empty. YouTube additionally requires `AWRLOD_YOUTUBE_WRITTEN_APPROVAL=true` after prior written approval. Enable only platforms and content for which the deployment has permission. No browser cookies, account credentials, proxy rotation, geo bypass, DRM handling, or anti-bot bypass are provided. Technical extractor support does not grant permission to download content.

## 7. Scaling and hosting gate

The current SQLite job/quota stores and local media directory are single-node only. Horizontal deployment requires a shared transactional database for atomic leases and quotas, shared private object storage, distributed worker coordination, and lifecycle policies. Verify outbound networking, FFmpeg support, CPU/RAM, bandwidth, worker runtime limits, and persistent storage before selecting production hosting.


## 8. Deployment

A rootless single-node Docker Compose deployment is provided. It is intended for one Linux VM only; SQLite and local media are shared by one API and one worker. See [the deployment guide](deployment.md) for reverse-proxy, egress, storage, and launch requirements. Do not scale this Compose stack horizontally.
