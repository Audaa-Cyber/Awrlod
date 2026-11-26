# Awrlod API

The API is a separate FastAPI service. The API validates URLs, reports platform availability, and exposes an adapter-backed metadata/format discovery endpoint. No concrete provider adapter is enabled by default, so metadata search currently returns 503 and no outbound provider requests are made.

## Requirements

- Python 3.11 or newer
- pip

## Run locally

From the repository root:

```powershell
py -m venv backend/.venv
backend/.venv/Scripts/Activate.ps1
python -m pip install -r backend/requirements.txt
$env:PYTHONPATH = "backend"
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
- `POST /api/v1/inspect` with JSON body `{"url":"https://..."}`\n- `POST /api/v1/search` with the same request body; requires a reviewed adapter registered at startup.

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
