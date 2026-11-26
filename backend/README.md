# Awrlod API

The API validates links, discovers metadata through explicitly registered adapters, and queues authorized media downloads. No concrete provider adapter is enabled by default, so the five target platforms remain unavailable until a reviewed integration is registered.

## Requirements

- Python 3.11 or newer
- pip
- yt-dlp 2026.11.23 (installed from the pinned requirements)
- FFmpeg and ffprobe on the worker host (required to merge separate video/audio streams)
- Node.js 20+ on the worker host for yt-dlp's JavaScript challenge support
- Separate random secrets for quota HMAC, job ownership, and download-token signing (at least 32 bytes each)
- A generated Fernet key for encrypting queued source URLs
- Exact approved CDN hostnames in `AWRLOD_MEDIA_HOSTS`

## Run locally

From the repository root:

```powershell
py -m venv backend/.venv
backend/.venv/Scripts/Activate.ps1
python -m pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
```

Edit `backend/.env` and replace the placeholder values with real secrets. Set `AWRLOD_YTDLP_ENABLED_PLATFORMS` to a comma-separated list of platforms for which your deployment has explicit permission to retrieve and download media. Supported IDs are `youtube`, `tiktok`, `instagram`, `facebook`, and `x`. Leave it empty by default. YouTube is additionally blocked unless `AWRLOD_YOUTUBE_WRITTEN_APPROVAL=true`; set that only after obtaining prior written approval for this download service. YouTube's published developer policies prohibit downloading audiovisual content through API clients without prior written approval. See [YouTube Developer Policies](https://developers.google.com/youtube/terms/developer-policies). The adapter does not import browser cookies, accept account credentials, rotate proxies, spoof locations, or bypass DRM, authentication, paywalls, or anti-bot controls. A public URL alone does not establish download permission.

Set `AWRLOD_FFMPEG_BINARY` only if FFmpeg is not on `PATH`; otherwise leave it empty. Generate three separate HMAC secrets with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Run that command three times for `AWRLOD_QUOTA_HMAC_SECRET`, `AWRLOD_JOB_OWNER_SECRET`, and `AWRLOD_DOWNLOAD_TOKEN_SECRET`. Generate the Fernet key once with:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Paste that value into `AWRLOD_JOB_ENCRYPTION_KEY`. Keep all four keys stable and private. The API and worker both load the same `backend/.env` automatically.

Start the API:

```powershell
$env:PYTHONPATH = "backend"
uvicorn app.main:app --reload --app-dir backend
```

Start the worker in a second terminal using the same virtual environment:

```powershell
$env:PYTHONPATH = "backend"
python -m app.worker
```

The API and worker share the same SQLite paths and private media directory. Keep `AWRLOD_MEDIA_HOSTS` empty until a provider adapter and its exact CDN hostnames are reviewed.

API: http://127.0.0.1:8000  
OpenAPI docs: http://127.0.0.1:8000/api/docs

## Private admin console

The Next.js admin workspace is available at `/admin` and is intentionally not linked from public navigation or indexed by search engines. It uses the backend endpoints `/api/admin/login`, `/api/admin/session`, `/api/admin/analytics`, and `/api/admin/logout` through same-origin Next.js proxies. Configure `AWRLOD_ADMIN_USERNAME`, `AWRLOD_ADMIN_PASSWORD` (at least 16 characters), and a separate random `AWRLOD_ADMIN_SESSION_SECRET` (at least 32 bytes) in `backend/.env`. Never commit real credentials. Generate the session secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. The dashboard session is an HttpOnly, SameSite=Strict cookie with an eight-hour lifetime. Sign-in attempts are temporarily throttled in process memory; production ingress must also enforce a shared rate limit on `/api/admin/login`.

Analytics are daily aggregate counters only, retained for 90 days. The dashboard supports 7-, 30-, and 90-day windows and shows page-load counts (not unique visitors), searches, download outcomes, selected resolution, processing time, queue states, and temporary storage size. No job rows, URLs, IP addresses, or browser tokens are returned by admin analytics. Workers publish a 15-second heartbeat; the dashboard marks a worker online when its heartbeat is no older than 60 seconds. This is a worker liveness signal, not a full host or API uptime monitor.

## Container deployment

See [the single-node deployment guide](../docs/deployment.md). The Compose stack uses one persistent data volume and is not horizontally scalable. Keep provider integrations disabled until permission review and host-level egress filtering are complete.

## Test

```powershell
$env:PYTHONPATH = "backend"
python -m pytest backend/tests -q
```

## Endpoints

- `GET /api/v1/health`
- `GET /api/v1/platforms`
- `POST /api/v1/inspect`
- `POST /api/v1/search`
- `POST /api/v1/downloads` with `url` and `format_id`; requires a permitted adapter, browser-session header, and configured quotas/job storage.
- `POST /api/v1/bulk-downloads` with 1–8 `{url, format_id}` items; validates each selected format, reserves quota per video, and returns one ZIP job.
- `GET /api/v1/jobs/{job_id}` with the same browser-session header.
- `GET /api/v1/downloads/{signed_token}` streams a completed temporary file.

The browser-facing Next.js routes are `/api/downloads`, `/api/bulk-downloads`, `/api/jobs/{jobId}`, and `/api/deliver/{token}`.

The Next.js search and download proxies issue or reuse the HttpOnly browser-session cookie and forward it as `X-Awrlod-Client-Token`; the job-status proxy forwards the same token. Do not expose this token to browser JavaScript. The frontend polls job status and automatically starts the signed file download when processing completes. The UI shows a percentage only when yt-dlp reports a real percentage; it does not invent progress or display an elapsed timer.

## Download jobs

- Job states: `queued`, `processing`, `completed`, `failed`, `expired`.
- Workers claim jobs transactionally with a 90-second lease and renew it while processing. Expired leases can be reclaimed; retries are capped at three attempts.
- Bulk jobs process up to eight videos from mixed enabled platforms, preserve an independent selected format per video, and package the results into one ZIP. The worker enforces `AWRLOD_MAX_BULK_DOWNLOAD_BYTES` (default 2 GiB) and `AWRLOD_MAX_BULK_JOB_SECONDS` (default 3600 seconds).
- Source URLs are encrypted at rest with Fernet. Job ownership is scoped to an HMAC of the random browser-session token.
- A successful job gets a short-lived HMAC-signed download token. Delivery is streamed from a private temporary directory and never exposed as a public static file.
- Single-download jobs and files expire after one hour; batch ZIP jobs expire after two hours to allow bounded queueing plus multi-video processing. The worker deletes media immediately after delivery and also reaps expired files, abandoned batch staging directories, and abandoned quota reservations.
- Download quota reservations last two hours to cover queueing and processing. Successful jobs commit each reservation; terminal failures release every reservation in the batch.
- SQLite and local disk are single-node only. Multi-replica production needs a shared transactional database, shared private object storage, and a distributed queue or equivalent atomic lease backend.
- Configure the worker's outbound network egress firewall. The worker requires HTTPS and exact allowlisted media hosts, rejects non-public DNS answers, disallows redirects, and enforces a byte limit. DNS validation alone does not eliminate DNS-rebinding risk.
- The yt-dlp adapter returns only actual formats discovered from the source. When the selected video and audio are separate streams, yt-dlp invokes FFmpeg to merge them into Matroska without re-encoding. Combined source formats are kept in their original container where possible.
- yt-dlp is a third-party extractor, not a guarantee that every URL will work. Extractor support and platform behavior can change; private, login-only, DRM-protected, geo-restricted, or anti-bot-protected content is not supported by this integration.
- Provider extraction happens in a subprocess for downloads, with a job timeout, file-size limit, no user/system yt-dlp config, no cookies, no proxy, and no playlist mode. Keep yt-dlp updated through reviewed dependency upgrades.

## Aggregate analytics

Awrlod stores daily counters only: page loads, successful/failed searches by platform, successful/failed downloads by platform and selected resolution, and aggregate processing-time totals. It does not store per-user events, raw IP addresses, browser tokens, job IDs, or submitted URLs in analytics. Page loads are request counts, not unique-visitor tracking. Aggregate rows are retained for 90 days.

Export the last 30 days from the backend environment:

```powershell
$env:PYTHONPATH = "backend"
python -m app.metrics --days 30
```

## Quotas and privacy

- Searches: 20 per browser identity and 100 aggregate per IP per UTC day.
- Unique downloads: 10 per browser identity and 50 aggregate per IP per UTC day.
- The quota ledger stores HMAC digests, not raw IPs, browser tokens, URLs, or provider IDs.
- The API trusts `X-Real-IP` only from exact configured proxy peer IPs. The ingress proxy must overwrite this header and strip any client-supplied copy; Next.js forwards only this normalized value.
- SQLite is single-node only and requires persistent private storage.

## Security boundary

- URL validation uses an explicit platform host allowlist and performs no outbound requests.
- The worker fetches only HTTPS URLs whose exact hostname appears in `AWRLOD_MEDIA_HOSTS`; redirects are rejected.
- Production must additionally enforce outbound egress restrictions that block private, loopback, link-local, and metadata-service networks, including after DNS resolution.
- Do not register adapters until their documented provider permissions and API scopes are reviewed.
- Never bypass authentication, DRM, paywalls, access controls, or platform restrictions.
