# Awrlod — Architecture Design

**Version:** 0.2  
**Status:** Initial API slice implemented; media pipeline proposed

## 1. Architectural approach

Start with a modular application and independently scalable background workers. Avoid premature microservices. Separate media processing from request-serving web processes because media workloads are resource-intensive and untrusted.

## 2. Stack

- Frontend: Next.js, React, TypeScript.
- Styling: custom CSS design tokens with Tailwind base utilities.
- Platform marks: official Simple Icons path data rendered as accessible inline SVG.
- Backend API: Python and FastAPI.
- Background jobs: Celery or equivalent, not yet implemented.
- Queue and temporary coordination: Redis or Valkey, not yet implemented.
- Persistent data: PostgreSQL for configuration and aggregate metrics, not yet implemented.
- Media processing: FFmpeg in isolated workers, not yet implemented.
- Media storage: temporary object storage with lifecycle expiry, not yet implemented.

## 3. Components

| Component | Responsibility | Status |
|---|---|---|
| Frontend | URL input, preview, format selection, user-facing states | Implemented |
| API | Request coordination and business rules | Initial slice implemented |
| URL validator | HTTPS, host allowlist, credential, port, and IP-literal checks | Initial slice implemented |
| Platform registry | Explicit host recognition and availability state | Implemented; all integrations unavailable |
| Platform adapters | Permitted platform-specific communication | Not implemented |
| Quota service | Search and unique-download limits | Not implemented |
| Job queue | Background processing coordination | Not implemented |
| Worker | Authorized media processing | Not implemented |
| Temporary storage | Short-lived media assets | Not implemented |
| Database | Configuration and aggregate metrics | Not implemented |

## 4. Current API

The FastAPI service exposes:
- `GET /api/v1/health`
- `GET /api/v1/platforms`
- `POST /api/v1/inspect`

The inspect endpoint validates the submitted HTTPS URL against explicit platform hosts. It does not resolve DNS, follow redirects, or make outbound requests. It reports the recognized platform and its integration status.

## 5. Adapter contract

Each future adapter should expose platform identification, URL validation, integration availability and permission state, metadata retrieval, actual format discovery, and authorized media retrieval.

A recognized URL does not automatically activate a download method. No adapter may bypass authentication, DRM, paywalls, or anti-bot controls.

Before any adapter makes a network request, implement connection-time DNS/IP validation, redirect revalidation, DNS-rebinding protection, outbound egress restrictions, request timeouts, response-size limits, and worker isolation. The current URL validator alone is not a complete SSRF defense for a fetching service.

## 6. Processing lifecycle

Submitted → Validating → Rejected or Queued → Processing → Ready or Failed → Delivering → Completed or Failed → Expired.

Every job must eventually reach a terminal state. Add worker leases, timeouts, and recovery for abandoned jobs.

## 7. Planned API

| Method | Endpoint | Purpose | Status |
|---|---|---|---|
| GET | /api/v1/health | Health check | Implemented |
| GET | /api/v1/platforms | Platform availability | Implemented |
| POST | /api/v1/inspect | Validate URL and identify platform | Implemented |
| POST | /api/v1/search | Retrieve permitted metadata and actual formats | Planned |
| GET | /api/v1/jobs/{job_id} | Retrieve temporary job status | Planned |
| POST | /api/v1/downloads | Request processing for selected format | Planned |
| GET | /api/v1/downloads/{token} | Retrieve temporary download | Planned |

## 8. Media processing rules

- Prefer stream copy where compatible.
- Merge separate audio/video streams only when required and permitted.
- Avoid unnecessary re-encoding.
- Enforce file-size, duration, CPU, memory, and time limits.
- Never interpolate user input into shell commands.
- Validate outputs before issuing a download link.

## 9. Hosting gate

Before implementation depends on a provider, verify support for web hosting, API runtime, background workers, FFmpeg, outbound networking, queue, temporary storage, CPU/RAM, bandwidth, and execution limits.
