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
$env:PYTHONPATH = "backend"
$env:AWRLOD_QUOTA_HMAC_SECRET = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$env:AWRLOD_JOB_OWNER_SECRET = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$env:AWRLOD_DOWNLOAD_TOKEN_SECRET = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$env:AWRLOD_JOB_ENCRYPTION_KEY = (python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
$env:AWRLOD_QUOTA_DB_PATH = "backend/.data/quotas.sqlite3"
$env:AWRLOD_JOB_DB_PATH = "backend/.data/jobs.sqlite3"
$env:AWRLOD_TEMP_STORAGE = "backend/.data/media"
uvicorn app.main:app --reload --app-dir backend
```

Start a second terminal for the worker, activate the same environment, set the same secrets and paths, then run:

```powershell
$env:PYTHONPATH = "backend"
python -m app.worker
```

The API and worker must share the same persistent database paths, encryption key, quota secret, and private media volume. The worker needs exact media CDN hostnames in `AWRLOD_MEDIA_HOSTS`; leave this empty until a provider adapter and its media hosts are reviewed.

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

The Next.js proxy currently issues the browser-session cookie on the search route. Any frontend download/job proxy must forward its HttpOnly cookie as `X-Awrlod-Client-Token`; do not expose this token to browser JavaScript.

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
