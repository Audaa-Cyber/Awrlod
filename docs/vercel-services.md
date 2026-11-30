# Vercel multi-service deployment

Awrlod is configured as one Vercel project with two services:

- `app`: the Next.js application at the repository root. It is the only public service.
- `backend`: the FastAPI application rooted at `backend/`. It is internal and receives traffic only through the app's Vercel service binding.

## Routing and service communication

The root `vercel.json` sends all public paths to `app`. This is intentional: the existing `/api/*` endpoints are Next.js route handlers. They validate requests, manage the browser session cookie, proxy downloads, and protect the admin API. Sending `/api/*` directly to FastAPI would bypass those handlers and break the current application contract.

The `app` service declares a binding to `backend`. Vercel injects the backend's internal base URL into `AWRLOD_BACKEND_URL` at runtime. Do not create or manually set this variable in Vercel project settings. Server-side route handlers resolve it through `src/lib/backend-url.ts`.

For existing Docker Compose deployments, `AWRLOD_API_URL` remains a supported fallback. Local non-production development falls back to `http://127.0.0.1:8000`.

The FastAPI entrypoint is `app.main:app`, relative to the `backend/` service root. The Python runtime is pinned to 3.12 in `backend/.python-version`.

## Vercel setup

1. Import `Audaa-Cyber/Awrlod` into Vercel and select the repository root as the project root. Do not configure a separate Vercel project for `backend/`.
2. Use the current Vercel CLI / Services-capable platform configuration. Services are currently a beta feature.
3. Add the backend's required environment variables to the **backend service** for Preview and Production. Use the actual independently generated secrets, never placeholders:
   - `AWRLOD_QUOTA_HMAC_SECRET`
   - `AWRLOD_JOB_OWNER_SECRET`
   - `AWRLOD_DOWNLOAD_TOKEN_SECRET`
   - `AWRLOD_JOB_ENCRYPTION_KEY`
   - `AWRLOD_ADMIN_USERNAME`
   - `AWRLOD_ADMIN_PASSWORD` (at least 16 characters)
   - `AWRLOD_ADMIN_SESSION_SECRET` (a separate random secret of at least 32 bytes)
   - `AWRLOD_GEO_PROXY_SECRET` (optional; must be the same secret used by the Next.js app if geographic analytics are enabled)
   - `AWRLOD_YTDLP_ENABLED_PLATFORMS` (leave empty until each provider's permission review is complete)
   - `AWRLOD_YOUTUBE_WRITTEN_APPROVAL` (keep `false` unless the required prior written approval has actually been obtained)
   - `AWRLOD_TRUSTED_PROXY_IPS` only if the deployment's verified proxy peer addresses are known and stable. Do not guess these values; without a trusted proxy configuration, IP-based quotas need a dedicated trusted client-IP strategy.
4. Add the app-only environment variables to the **app** service as needed, including `NEXT_PUBLIC_SITE_URL` and the same `AWRLOD_GEO_PROXY_SECRET` if geo forwarding is enabled.
5. Do not set `AWRLOD_BACKEND_URL` yourself. Vercel supplies it from the declared service binding.
6. Deploy a Preview first and verify the homepage and Next.js route-handler responses. Check the logs for both services.

## Important: the current download pipeline is not Vercel-production-ready

This configuration wires the two HTTP services together. It does **not** convert the existing single-node data and worker architecture into serverless infrastructure.

The current FastAPI code uses SQLite databases and local media files. Vercel function filesystems are ephemeral and cannot act as a shared persistent volume between function invocations, the API, and a worker. The current worker is a permanent polling process (`python -m app.worker`), not an HTTP function. The signed download delivery route also streams media through a long-running Next.js request.

Therefore, do not enable provider integrations or treat Vercel deployment as a working production downloader yet. The complete pipeline needs these changes first:

- Move job state, quotas, and aggregate analytics from SQLite to a managed persistent database.
- Move media files to private object storage and use short-lived signed delivery URLs or a suitable streaming service.
- Replace the local polling worker with a durable queue and a supported worker/daemon runtime. It must share the same database and object storage as the API.
- Rework the download delivery path so it does not depend on a long-lived serverless function proxy.
- Configure provider egress controls, secrets, rate limits, and retention policies for the new infrastructure.

The Docker Compose deployment remains the supported end-to-end deployment for the current single-node pipeline. See [the existing deployment guide](deployment.md).

## Local Vercel Services development

Install or update the Vercel CLI, then run this from the repository root:

```bash
vercel dev
```

Vercel starts the configured services and injects the local service binding. Do not run a separate `next dev` and FastAPI process at the same time when testing the integrated Services setup.

The existing standalone local workflow remains available:

- Frontend: `npm run dev`
- Backend: follow [backend setup](../backend/README.md) and run FastAPI on `127.0.0.1:8000`

In that workflow, `src/lib/backend-url.ts` uses the localhost fallback. Docker Compose continues to use `AWRLOD_API_URL=http://api:8000`.
