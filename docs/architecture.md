# Awrlod — Architecture Design

**Version:** 0.4  
**Status:** Initial API slice, adapter contracts, and request hardening implemented; media pipeline not implemented.

## 1. Architectural approach

Use a modular application with independently scalable background workers. Keep media workloads out of request-serving web processes. Treat all external URLs, provider responses, and media files as untrusted input.

## 2. Stack

- Frontend: Next.js, React, TypeScript.
- Backend API: Python and FastAPI.
- Adapter contracts: asynchronous Python interfaces and explicit registry.
- Background jobs: Redis-backed queue, planned.
- Persistent data: PostgreSQL, planned.
- Media processing: FFmpeg in isolated workers, planned.
- Media storage: private temporary object storage with lifecycle expiry, planned.

## 3. Components

| Component | Responsibility | Status |
|---|---|---|
| Frontend | URL input, preview, format selection, user-facing states | Implemented UI; not connected to a media pipeline |
| API | Request validation, platform recognition, and adapter-backed metadata discovery | Implemented; no provider adapter enabled |
| URL validator | HTTPS and explicit host checks | Implemented; network-free |
| API hardening | 16 KiB streamed request limit and defensive response headers | Implemented |
| Adapter contract | Typed metadata, format, and authorized asset interfaces | Implemented |
| Adapter registry | Explicit registration of reviewed integrations | Implemented; empty by default |
| Provider clients | Documented API/OAuth communication | Not implemented |
| Quota service | HMAC-pseudonymized daily search quota and unique-download reservation ledger | Implemented with single-node SQLite; shared production datastore still required |
| Job queue | Processing coordination and recovery | Not implemented |
| Worker | Authorized media transfer and processing | Not implemented |
| Temporary storage | Short-lived media assets | Not implemented |
| Database | Durable job state and aggregate metrics | Not implemented |

## 4. Current API

- `GET /api/v1/health`
- `GET /api/v1/platforms`
- `POST /api/v1/inspect`

The inspect endpoint validates the URL against explicit platform hosts without outbound requests. The search endpoint delegates metadata and format discovery to a registered adapter, applies a 15-second timeout, validates the returned platform and response shape, and does not create a download asset. The registry starts empty, so all five platforms report unavailable and search returns 503 until a reviewed adapter is registered.

API request bodies are limited to 16 KiB. The middleware checks declared content length and also streams bodies without a content length into a bounded buffer. API responses use `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and a restrictive `Permissions-Policy`.

## 5. Platform adapter boundary

The adapter contract is in `backend/app/adapters/base.py`. A concrete adapter must implement:
- `get_metadata(canonical_url)`
- `get_formats(canonical_url)`
- `create_download_asset(canonical_url, format_id)`
- `close()`

The registry in `backend/app/adapters/registry.py` starts empty. An adapter must not be registered until its provider approval, documented API scope, OAuth flow, security review, and contract tests are complete. The contract does not itself grant access or prove that a provider permits downloading.

A recognized URL is not authorization. No adapter may bypass authentication, DRM, paywalls, access controls, or anti-bot protections.

Before any adapter makes network requests, implement connection-time DNS/IP validation, redirect revalidation, DNS-rebinding protection, outbound egress restrictions, strict timeouts, response-size limits, and worker isolation. The current request-size middleware does not replace those outbound-network controls.

See [provider integration checklist](provider-integration-checklist.md).

## 6. Quotas and privacy

The quota service stores only HMAC-derived network/browser identity and provider video identifiers. It enforces 20 searches and 10 unique successful-download reservations per browser identity per UTC day, with aggregate ceilings of 100 searches and 50 unique downloads per IP per UTC day to limit token rotation. A download reservation is counted while active and becomes a completed unique download only after successful delivery; failed work releases the reservation. Duplicate completed or in-progress videos do not reserve another slot. Raw IPs, browser tokens, submitted URLs, and provider video IDs are not written to the quota database.

The current ledger uses SQLite and is suitable only for a single API node with a persistent private volume. It is not a horizontally shared quota backend. Multi-replica production requires a shared transactional store such as PostgreSQL or Redis with atomic reservation semantics. Behind a reverse proxy, configure the ASGI server to trust forwarded client addresses only from explicitly trusted proxy IPs; never trust arbitrary X-Forwarded-For headers. The Next.js search proxy issues a cryptographically random, HttpOnly, SameSite=Strict session cookie and forwards it to the API. It is not a fingerprint and expires with the browser session. The proxy forwards the ingress X-Forwarded-For chain; the API uses it only when the direct peer matches AWRLOD_TRUSTED_PROXY_IPS. Configure that allowlist only with exact trusted proxy addresses that overwrite forwarded headers.

## 7. Processing lifecycle

Submitted → Validating → Rejected or Queued → Processing → Ready or Failed → Delivering → Completed or Failed → Expired.

Every job must reach a terminal state. Production implementation requires worker leases, timeouts, retry limits, and recovery for abandoned jobs.

## 8. Planned API

| Method | Endpoint | Purpose | Status |
|---|---|---|---|
| GET | /api/v1/health | Health check | Implemented |
| GET | /api/v1/platforms | Platform availability | Implemented |
| POST | /api/v1/inspect | Validate URL and identify platform | Implemented |
| POST | /api/v1/search | Retrieve permitted metadata and actual formats | Implemented; adapter required |
| GET | /api/v1/jobs/{job_id} | Retrieve temporary job status | Planned |
| POST | /api/v1/downloads | Request processing for selected format | Planned |
| GET | /api/v1/downloads/{token} | Retrieve temporary download | Planned |

## 9. Media processing rules

- Prefer stream copy where compatible.
- Merge separate audio/video streams only when required and permitted.
- Avoid unnecessary re-encoding.
- Enforce file-size, duration, CPU, memory, and time limits.
- Never interpolate user input into shell commands.
- Validate output before issuing a download link.
- Use private storage, short-lived signed delivery tokens, and automatic lifecycle deletion.

## 10. Hosting gate

Verify support for the API runtime, background workers, FFmpeg, outbound networking, queue, private temporary storage, CPU/RAM, bandwidth, and execution limits before selecting a production host.
