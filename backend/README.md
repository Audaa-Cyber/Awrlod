# Awrlod API

The API is a separate FastAPI service. This initial milestone performs URL
validation and platform recognition only. It makes no outbound requests and
does not retrieve metadata or media.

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
- `POST /api/v1/inspect` with JSON body `{"url":"https://..." }`

## Security boundary

- HTTPS only.
- Explicit host allowlist; no wildcard domain matching.
- Reject credentials, custom ports, IP literals, and local hostnames.
- No DNS lookup, redirect following, or outbound HTTP request.
- Submitted URLs are not echoed in API responses or intentionally logged.
- Every integration is unavailable until its permitted access path is reviewed and implemented.

This is not yet a production SSRF defense for a future fetching service. Before
any adapter performs network access, add DNS/IP validation at connection time,
redirect revalidation, DNS-rebinding protection, egress restrictions, request
timeouts, response-size limits, and isolated workers.
