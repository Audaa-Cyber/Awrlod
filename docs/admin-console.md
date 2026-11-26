# Awrlod Admin Console

## Access and placement

- Open the private console directly at `/admin`.
- The public downloader does not link to the console.
- The route is marked `noindex` and excluded from `robots.txt` and the public sitemap.
- Public visitors do not need accounts. Administrator access is separate and configured on the server.

## Authentication

Configure these backend environment variables:

- `AWRLOD_ADMIN_USERNAME`
- `AWRLOD_ADMIN_PASSWORD` (minimum 16 characters)
- `AWRLOD_ADMIN_SESSION_SECRET` (minimum 32 bytes, generated independently)

The backend signs an eight-hour stateless session. The browser receives an HttpOnly, SameSite=Strict cookie scoped to `/api/admin`; the Next.js proxy adds Secure in production. There is no public admin registration or password reset flow. Rotate the password and signing secret through the deployment environment to revoke existing sessions.

The API applies a small in-process sign-in throttle. It is not a substitute for a shared ingress/WAF rate limit. Production must rate-limit `/api/admin/login` at the edge and keep the FastAPI service private behind the Next.js application or trusted network.

## Dashboard metrics

| Metric | Definition |
|---|---|
| Page views | Aggregate public route loads. Not unique visitors. |
| Searches | Successful and failed metadata searches recorded by the API. Invalid requests rejected before adapter processing may not be included. |
| Successful downloads | Completed file responses. Counted after the response background task runs. |
| Processing success rate | Completed processing jobs divided by completed plus terminally failed processing jobs. This is not the same as a browser-confirmed download rate. |
| Processing failures | Terminal worker failures. Retry attempts are not individually counted. |
| Average processing time | Average worker processing duration across recorded completed and terminally failed jobs. |
| Platform activity | Aggregate search and processing events grouped by platform. |
| Quality | Selected output resolution on completed processing jobs. |
| Formats | Observed output filename extensions on completed single-video jobs. Bulk ZIP item formats are not yet broken down individually. |
| Delivered volume | Sum of output bytes served by completed file responses. This is an application-level estimate, not a network-provider billing meter. |
| Queue | Grouped job counts by state. No job IDs or individual job details are exposed. |
| Temporary storage | Current file count and byte size in the configured temporary media directory. |
| Worker liveness | Number of workers with a heartbeat within the last 60 seconds. Worker identifiers are hashed; stale heartbeat rows are pruned after 48 hours. |

Reporting windows are 7, 30, and 90 days. Daily analytics aggregates are retained for 90 days.

## Privacy boundaries

The analytics database stores daily counters only. It does not store names, email addresses, account records, submitted URLs, provider video IDs, raw IP addresses, browser tokens, or per-visitor event rows.

Short-lived quota/security state is separate from analytics. Download jobs contain encrypted source references only for processing and delivery, and are subject to the existing job expiry and cleanup lifecycle. The dashboard exposes aggregate job counts, not job contents.

The dashboard deliberately reports page views rather than unique visitors. Estimating unique people would require an identifier or fingerprinting mechanism, which Awrlod does not use.

## Current operational limits

- SQLite and local media storage are single-node development infrastructure.
- Worker heartbeats provide liveness only. They do not measure CPU, memory, host uptime, API latency, network saturation, or provider health.
- Delivered bytes are measured by completed application file responses, not by the cloud provider's billing system.
- The admin credential model currently supports one configured administrator. Multi-admin roles, permission management, and administrative action audit trails are not included.
- The configuration screen is read-only. Secrets must never be returned to the browser or edited through dashboard forms.

## Production checklist

1. Set unique administrator credentials and a separate random session secret in the backend deployment environment.
2. Serve the public site over HTTPS and ensure the proxy preserves secure cookie behavior.
3. Keep the FastAPI origin private; expose admin APIs only through the same-origin Next.js proxy or trusted internal network.
4. Add shared edge rate limiting for admin login.
5. Replace SQLite/local storage with shared transactional storage and private object storage before multi-replica deployment.
6. Add infrastructure monitoring for host resources, API health, provider errors, network egress, and cloud bandwidth billing.
7. Test sign-in, expiry, logout, authorization failures, analytics aggregation, worker heartbeat, and automatic temporary-file deletion before launch.
