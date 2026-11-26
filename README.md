# Awrlod

A privacy-conscious, multi-platform video link experience.

## Product principles

- No accounts, sign-up, profiles, or persistent download history.
- No permanent media library. Media processing is temporary.
- Display only metadata and formats returned by a permitted provider integration.
- Never invent resolutions or label upscaled media as native quality.
- Keep unsupported platforms visible with a clear unavailable state.
- Collect aggregate operational metrics, not individual browsing histories.
- A public URL is not proof of permission to download or reuse its content.

## Current implementation status

The responsive Next.js interface and initial FastAPI API are in place.

Implemented:
- HTTPS URL validation against an explicit host allowlist.
- Rejection of credentials, custom ports, IP literals, local hostnames, and unsupported hosts.
- Recognition of YouTube, TikTok, Instagram, Facebook, and X without outbound requests.
- Health, platform-list, and inspect endpoints.
- Typed platform adapter contracts and an explicit adapter registry.
- Platform availability is derived from the registered adapter set, not hard-coded status labels.
- API request bodies are capped at 16 KiB, including streamed requests without a declared content length.
- API responses receive no-store and defensive browser security headers.
- Adapter-backed metadata and format discovery endpoint with response validation and a 15-second timeout (no provider adapter is enabled by default).
- HMAC-pseudonymized daily quota ledger: 20 searches and 10 unique download reservations per browser identity/day, plus IP-level aggregate ceilings, duplicate protection, and failed-download release.
- Automated tests cover URL validation, registry behavior, request limits, response headers, metadata discovery, and quota transactions.

Not implemented yet:
- Provider-specific OAuth/API clients and verified platform permissions.
- Concrete provider clients and live metadata retrieval (the adapter-backed API contract exists, but no provider adapter is enabled).
- Download job orchestration and media transfer.
- Shared multi-node quota storage, durable processing jobs, worker isolation, FFmpeg processing, and temporary object storage.
- Production analytics, monitoring, and deployment.

Do not treat the current app as a functioning video downloader. No submitted URL is fetched by the current backend.

## Stack

- Frontend: Next.js 15, React 19, TypeScript, Tailwind CSS.
- Backend: Python 3.11+, FastAPI.
- Adapter contracts: typed asynchronous Python interfaces.
- Planned infrastructure: Redis/Valkey, PostgreSQL, isolated workers, FFmpeg, and temporary object storage. These are not installed or active yet.

## Local development

### Frontend

Requirements: Node.js 20 or newer.

```bash
npm install
npm run dev
```

Open http://localhost:3000.

### Backend

Requirements: Python 3.11 or newer.

Follow [backend/README.md](backend/README.md).

## Verification

Frontend:

```bash
npm run lint
npm run typecheck
npm run build
```

Backend (PowerShell from repository root):

```powershell
$env:PYTHONPATH = "backend"
python -m pytest backend/tests -q
```

## Project documents

- [Architecture](docs/architecture.md)
- [API contract](docs/api-contract.md)
- [Provider integration checklist](docs/provider-integration-checklist.md)
- [UI design system](docs/ui-design-system.md)
