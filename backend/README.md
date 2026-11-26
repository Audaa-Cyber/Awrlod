# Awrlod API

The API validates links, discovers metadata through explicitly registered adapters, and queues authorized media downloads. No concrete provider adapter is enabled by default, so the five target platforms remain unavailable until a reviewed integration is registered.

## Requirements

- Python 3.11 or newer
- pip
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

Edit `backend/.env` and replace the placeholder values with real secrets. Generate three separate HMAC secrets with:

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
- `GET /api/v1/jobs/{job_id}` with the same browser-session header.
- `GET /api/v1/downloads/{signed_token}` streams a completed temporary file.

The browser-facing Next.js routes are `/api/downloads`, `/api/jobs/{jobId}`, and `/api/deliver/{token}`.

The Next.js search and download proxies issue or reuse the HttpOnly browser-session cookie and forward it as `X-Awrlod-Client-Token`; the job-status proxy forwards the same token. Do not expose this token to browser JavaScript. The frontend polls job status and presents the signed delivery link when processing completes.

## Download jobs

- Job states: `queued`, `processing`, `completed`, `failed`, `expired`.
- Workers claim jobs transactionally with a 90-second lease and renew it while processing. Expired leases can be reclaimed; retries are capped at three attempts.
- Source URLs are encrypted at rest with Fernet. Job ownership is scoped to an HMAC of the random browser-session token.
- A successful job gets a short-lived HMAC-signed download token. Delivery is streamed from a private temporary directory and never exposed as a public static file.
- Jobs and files expire after one hour. The worker removes expired files and releases abandoned quota reservations.
- Download quota reservations last two hours to cover queueing and processing. Successful jobs commit the reservation; terminal failures release it.
- SQLite and local disk are single-node only. Multi-replica production needs a shared transactional database, shared private object storage, and a distributed queue or equivalent atomic lease backend.
- Configure the worker's outbound network egress firewall. The worker requires HTTPS and exact allowlisted media hosts, rejects non-public DNS answers, disallows redirects, and enforces a byte limit. DNS validation alone does not eliminate DNS-rebinding risk.
- This worker currently transfers one provider-authorized media asset. Separate audio/video merging with FFmpeg is a later processing step; adapters must currently supply a single playable asset.

## Quotas and privacy

- Searches: 20 per browser identity and 100 aggregate per IP per UTC day.
- Unique downloads: 10 per browser identity and 50 aggregate per IP per UTC day.
- The quota ledger stores HMAC digests, not raw IPs, browser tokens, URLs, or provider IDs.
- The API trusts forwarded IP headers only from exact configured proxy peer IPs. The ingress proxy must overwrite/sanitize forwarded headers.
- SQLite is single-node only and requires persistent private storage.

## Security boundary

- URL validation uses an explicit platform host allowlist and performs no outbound requests.
- The worker fetches only HTTPS URLs whose exact hostname appears in `AWRLOD_MEDIA_HOSTS`; redirects are rejected.
- Production must additionally enforce outbound egress restrictions that block private, loopback, link-local, and metadata-service networks, including after DNS resolution.
- Do not register adapters until their documented provider permissions and API scopes are reviewed.
- Never bypass authentication, DRM, paywalls, access controls, or platform restrictions.
