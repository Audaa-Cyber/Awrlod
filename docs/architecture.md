# Awrlod — Architecture Design

**Version:** 0.1  
**Status:** Proposed

## 1. Architectural approach

Start with a modular application and independently scalable background workers. Avoid premature microservices. Separate media processing from request-serving web processes because media workloads are resource-intensive and untrusted.

## 2. Proposed stack

- Frontend: Next.js, React, TypeScript.
- Styling: Tailwind CSS and custom CSS.
- Backend API: Python and FastAPI.
- Background jobs: Celery or equivalent.
- Queue and temporary coordination: Redis or Valkey.
- Persistent data: PostgreSQL for configuration and aggregate metrics.
- Media processing: FFmpeg in isolated workers.
- Media storage: temporary object storage with lifecycle expiry.

## 3. Components

| Component | Responsibility |
|---|---|
| Frontend | URL input, preview, format selection, user-facing states |
| API | Request coordination and business rules |
| URL validator | Scheme, hostname, DNS, redirect, and platform validation |
| Platform adapters | Permitted platform-specific communication |
| Quota service | Search and unique-download limits |
| Job queue | Background processing coordination |
| Worker | Media retrieval and processing |
| Temporary storage | Short-lived media assets |
| Database | Persistent configuration and aggregate metrics |

## 4. Adapter contract

Each adapter should expose platform identification, URL validation, integration availability and permission state, metadata retrieval, actual format discovery, and authorized media retrieval.

A recognized URL does not automatically activate a download method. No adapter may bypass authentication, DRM, paywalls, or anti-bot controls.

## 5. Processing lifecycle

Submitted → Validating → Rejected or Queued → Processing → Ready or Failed → Delivering → Completed or Failed → Expired.

Every job must eventually reach a terminal state. Add worker leases, timeouts, and recovery for abandoned jobs.

## 6. API outline

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/v1/search | Validate URL and retrieve available information |
| GET | /api/v1/jobs/{job_id} | Retrieve temporary job status |
| POST | /api/v1/downloads | Request processing for selected format |
| GET | /api/v1/downloads/{token} | Retrieve temporary download |
| GET | /api/v1/platforms | Platform availability |
| GET | /api/v1/health | Health check |

## 7. Media processing rules

- Prefer stream copy where compatible.
- Merge separate audio/video streams only when required and permitted.
- Avoid unnecessary re-encoding.
- Enforce file-size, duration, CPU, memory, and time limits.
- Never interpolate user input into shell commands.
- Validate outputs before issuing a download link.

## 8. Hosting gate

Before implementation depends on a provider, verify support for web hosting, API runtime, background workers, FFmpeg, outbound networking, queue, temporary storage, CPU/RAM, bandwidth, and execution limits.