# Awrlod

A privacy-conscious, multi-platform video link experience.

## Product direction

Awrlod accepts public video URLs from YouTube, TikTok, Instagram, Facebook, and X. It identifies the source and presents available information and formats only when a permitted integration is configured.

Recognizing a platform does not imply permission to retrieve or download its media. Platform adapters remain unavailable until their access method has been verified.

## Product principles

- No accounts, sign-up, or download history.
- Temporary processing only. No permanent media library.
- Display only the video title, thumbnail, duration, and genuinely available formats.
- Never invent resolutions or claim upscaled media is native quality.
- Keep unsupported platforms visible with a clear unavailable state.
- Collect aggregate operational metrics, not individual browsing histories.

## Initial stack

- Next.js and TypeScript
- Tailwind CSS
- FastAPI backend (planned)
- Isolated background media workers (planned)
- Temporary object storage (planned)

## Development

The initial web experience is being built first. Backend processing and platform integrations will follow feasibility and permission checks.

## Project documents

See [docs/](docs/) for the requirements, architecture, risk, testing, and project plans.
