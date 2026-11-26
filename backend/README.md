# Awrlod API

The API is a separate FastAPI service. The API validates URLs, reports platform availability, and exposes an adapter-backed metadata/format discovery endpoint. No concrete provider adapter is enabled by default, so metadata search currently returns 503 and no outbound provider requests are made.

## Requirements

- Python 3.11 or newer
- pip
- A random quota HMAC secret of at least 32 bytes for metadata search.

## Run locally

From the repository root:

```powershell
py -m venv backend/.venv
backend/.venv/Scripts/Activate.ps1
python -m pip install -r backend/requirements.txt
$env:PYTHONPATH = "backend"
$env:AWRLOD_QUOTA_HMAC_SECRET = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$env:AWRLOD_QUOTA_DB_PATH = "backend/.data/quotas.sqlite3"
uvicorn app.main:app --reload --app-dir backend
```

API: http://127.0.0.1:8000  
OpenAPI docs: http://127.0.0.1:8000/api/docs

## Test

From the repository root, with the virtual environment activated:

```powershell
$env:PYTHONPATH = "backend"
python -m pytest backend/tests -q
```

## Endpoints

- `GET /api/v1/health`
- `GET /api/v1/platforms`
- `POST /api/v1/inspect` with JSON body `{"url":"https://..."}`
- `POST /api/v1/search` with the same request body; requires a reviewed adapter registered at startup.

Copy `backend/.env.example` to `backend/.env` as a reference for the backend environment variables. The backend process does not automatically load the Next.js `.env.local`; set the variables in its environment as shown above.\n\n## Daily quotas

- Metadata searches are limited to 20 per browser identity per UTC day, with a 100-search aggregate ceiling per IP.
- The quota identity is HMAC-derived from the direct peer IP and a random browser-session token. The Next.js proxy sends the token in `X-Awrlod-Client-Token`; browsers receive it only as an HttpOnly, SameSite=Strict session cookie.
- The token must be a random URL-safe value between 16 and 128 characters. Do not use a fingerprint.
- Downloads are limited to 10 unique videos per browser identity per UTC day, with a 50-video aggregate ceiling per IP. A completed video is deduplicated across browser sessions sharing the same IP.
- The SQLite ledger stores only HMAC digests, never raw IP addresses, browser tokens, URLs, or provider video IDs.
- SQLite is single-node only. Production multi-replica deployment requires a shared transactional quota store and a persistent private volume.
- The API trusts `X-Forwarded-For` only when the direct peer IP exactly matches `AWRLOD_TRUSTED_PROXY_IPS`. Configure only proxies that overwrite this header; never add arbitrary clients or use a wildcard.

## API hardening

- Request bodies are capped at 16 KiB, including chunked requests without a content length.
- API responses are marked `Cache-Control: no-store`.
- Defensive headers include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and a restrictive `Permissions-Policy`.
- CORS uses an explicit origin list and does not allow credentials.

## Security boundary

- HTTPS only.
- Explicit host allowlist; no wildcard domain matching.
- Reject credentials, custom ports, IP literals, and local hostnames.
- URL validation itself performs no DNS lookup or outbound HTTP request. Any future adapter must apply the outbound network controls documented in the architecture.
- Submitted URLs are not echoed in API responses or intentionally logged.
- Every integration is unavailable until its permitted access path is reviewed and implemented.

This is not yet a production SSRF defense for a future fetching service. Before any adapter performs network access, add DNS/IP validation at connection time, redirect revalidation, DNS-rebinding protection, egress restrictions, request timeouts, response-size limits, and isolated workers.
