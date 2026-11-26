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

The first responsive web interface is in place. It includes:
- Dark and light appearance modes.
- URL input and clipboard paste.
- Client-side recognition of the five target platform domains.
- Clear invalid-link and integration-unavailable states.
- Responsive layout and illustrative workflow preview.

**The current interface does not fetch metadata or download media yet.** Backend processing and platform integrations will follow technical and permission feasibility checks.

## Stack

- Next.js 15
- React 19
- TypeScript
- Tailwind CSS
- Lucide icons

FastAPI, background workers, FFmpeg, queueing, and temporary object storage are planned backend components, not implemented yet.

## Local development

Requirements: Node.js 20 or newer and Git.

```bash
git clone https://github.com/Audaa-Cyber/Awrlod.git
cd Awrlod
npm install
npm run dev
```

Open http://localhost:3000.

Verification commands:

```bash
npm run lint
npm run typecheck
npm run build
```

## Project documents

See the docs directory for the project charter, SRS, architecture, risk register, test plan, and project plan.
