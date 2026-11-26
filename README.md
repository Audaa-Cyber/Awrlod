# Awrlod

A privacy-conscious, multi-platform video link experience.

## Product direction

Awrlod accepts public video URLs from YouTube, TikTok, Instagram, Facebook, and X. It identifies the source and presents available information and formats only when a permitted integration is configured.

Recognizing a platform does not imply permission to retrieve or download its media. Platform adapters remain unavailable until their access method has been verified.

## Product principles

- No accounts, sign-up, or download history.
- No permanent media library. Processing is temporary.
- Display only the video title, thumbnail, duration, and genuinely available formats.
- Never invent resolutions or call upscaled media native quality.
- Keep unsupported platforms visible with a clear unavailable state.
- Collect aggregate operational metrics, not individual browsing histories.

## Current status

The responsive web interface and first FastAPI backend milestone are in place.

The backend currently:
- Exposes health and platform availability endpoints.
- Validates HTTPS URLs against an explicit host allowlist.
- Rejects credentials, custom ports, IP literals, local hostnames, and spoofed domains.
- Recognizes the five target platforms without making outbound requests.
- Reports all platform integrations as unavailable.

**Metadata retrieval and media downloading are not implemented.** No URL is fetched or stored by the current backend.

## Stack

- Frontend: Next.js 15, React 19, TypeScript, Tailwind CSS.
- Backend: Python 3.11+, FastAPI.
- Planned, not implemented: background workers, FFmpeg, Redis/Valkey, PostgreSQL, temporary object storage.

## Local development

### Frontend

Requirements: Node.js 20 or newer and Git.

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

See the docs directory for the project charter, SRS, architecture, risk register, test plan, project plan, [API contract](docs/api-contract.md), and [UI design system](docs/ui-design-system.md).
