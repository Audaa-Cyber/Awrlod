# Awrlod — Project Charter

**Version:** 0.1  
**Status:** Draft

## Vision

Build a simple, privacy-conscious website that accepts public video URLs, identifies their source, and presents available information and media formats when a permitted integration exists.

## Target platforms

YouTube, TikTok, Instagram, Facebook, and X.

Platform recognition does not imply permission to retrieve or download media. An adapter may only be enabled after its access method and intended use have been verified.

## Product principles

- No accounts, sign-up, or user profiles.
- No persistent download history.
- Temporary processing only; no permanent media library.
- Display only title, thumbnail, duration, and genuinely available formats.
- Never invent quality options or describe upscaled output as native resolution.
- Keep all five platforms visible; clearly mark unavailable integrations.
- Collect aggregate operational metrics rather than individual browsing histories.

## Initial quotas

- 20 searches per quota identity per UTC day.
- 10 unique successfully downloaded videos per quota identity per UTC day.
- Re-downloading the same video does not consume another unique-video slot.
- Failed downloads do not consume a unique-video slot.

## Initial delivery

A public, responsive website. Backend processing and platform adapters follow after technical and permission feasibility checks.

## Release blockers

1. Verify a permitted integration path for each enabled platform.
2. Verify hosting support for background workers and media processing.
3. Demonstrate a permitted end-to-end proof of concept.
4. Establish cost, file-size, duration, and concurrency limits.