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

The responsive Next.js interface, FastAPI API, and single-node download pipeline are implemented.

Implemented:
- HTTPS URL validation against an explicit host allowlist.
- Recognition of YouTube, TikTok, Instagram, Facebook, and X.
- yt-dlp adapter for metadata discovery, real format enumeration, and selected-format downloads.
- FFmpeg merging of separate audio/video streams without re-encoding.
- Explicit per-platform opt-in through `AWRLOD_YTDLP_ENABLED_PLATFORMS`; empty by default.
- Single-video downloads and batches of up to eight links, each with an independent quality choice and one automatically delivered ZIP.
- Download jobs with encrypted source URLs, owner-scoped sessions, worker leases, retries, signed delivery tokens, and automatic temporary-file cleanup.
- Real yt-dlp progress reporting, with no fabricated percentage or elapsed timer.
- File-size and processing-time limits; yt-dlp runs with user/system config, cookies, proxies, and playlist mode disabled.
- HMAC-pseudonymized search/download quotas and defensive API request limits.
- Anonymous daily aggregate metrics for public page loads, search/download outcomes, downloaded resolution, and processing time. No per-user events, raw IPs, or submitted URLs.\n- Private `/admin` console with environment-configured administrator credentials, signed HttpOnly sessions, aggregate analytics charts, queue/storage visibility, and privacy status. The console is not linked from public navigation or indexed.
- Per-video quota reservations for batches, bounded ZIP size/runtime, safe archive filenames, and cleanup of temporary batch files.
- Tests for format selection, stream merging arguments, progress parsing, bulk ZIP packaging, batch limits, metadata cache, extractor/platform matching, and registration gates.

Not production-ready:
- Platform permission and terms review is required before enabling each extractor.
- yt-dlp support changes as upstream platforms change; some links will fail or expose fewer formats.
- DRM-protected, login-only, paywalled, and anti-bot-protected resources are not supported.
- SQLite and local media storage are single-node only.
- Production still needs isolated workers, strict outbound egress controls, shared transactional job/quota storage, private object storage, monitoring, and load testing.

A public URL is not proof of permission to download or reuse its content. No platform is enabled by default. YouTube additionally requires `AWRLOD_YOUTUBE_WRITTEN_APPROVAL=true` after prior written approval. See [backend setup](backend/README.md) before enabling any provider.

## Stack

- Frontend: Next.js 15, React 19, TypeScript, Tailwind CSS.
- Backend: Python 3.11+, FastAPI, yt-dlp.
- Media processing: FFmpeg and Node.js runtime for yt-dlp JavaScript challenge support.
- Adapter contracts: typed asynchronous Python interfaces.
- Current storage: SQLite and private local temporary files for single-node development; PostgreSQL and private object storage are required for multi-node production.

## Container deployment

A single-node Docker Compose deployment is provided for a Linux VM. It runs the Next.js app, FastAPI API, and worker with a shared private data volume. It is not a multi-node or million-visitor setup. Follow [the deployment guide](docs/deployment.md) and enforce the documented outbound egress policy before enabling provider integrations.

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

## SEO and Google Search Console

The frontend includes page titles and descriptions, canonical metadata, Open Graph and X/Twitter preview images, WebSite/WebApplication structured data, platform-specific landing pages, original video guides with Article and breadcrumb structured data, an XML sitemap, robots.txt, and an llms.txt product overview.

Before deploying to a public domain:

1. Set `NEXT_PUBLIC_SITE_URL` in the frontend deployment environment to the final canonical HTTPS origin, for example `https://www.example.com`. Do not include a path.
2. Deploy the site and confirm that `/robots.txt`, `/sitemap.xml`, and `/opengraph-image` load on that domain.
3. Add the domain to Google Search Console and complete its ownership verification.
4. For HTML-tag verification, set `GOOGLE_SITE_VERIFICATION` to the token shown by Search Console, redeploy, and then click Verify in Search Console.
5. Submit `https://www.example.com/sitemap.xml` in Search Console, replacing the example with the real domain.
6. Use URL Inspection to request indexing for the homepage and important public pages.

The site can prepare the verification meta tag and sitemap, but ownership verification and sitemap submission must be completed in the Search Console account. Indexing is not a guarantee of ranking or traffic. A Google Business Profile is not appropriate unless Awrlod has an eligible real-world local business.

## Project documents
- [SEO and GEO content standards](docs/seo-geo-content-standards.md)

- [Admin console and analytics](docs/admin-console.md)
- [Architecture](docs/architecture.md)
- [Single-node deployment](docs/deployment.md)
- [Vercel multi-service deployment](docs/vercel-services.md)
- [API contract](docs/api-contract.md)
- [Provider integration checklist](docs/provider-integration-checklist.md)
- [UI design system](docs/ui-design-system.md)
