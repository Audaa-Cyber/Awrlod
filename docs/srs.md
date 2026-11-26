# Software Requirements Specification

**Project:** Awrlod  
**Version:** 0.1  
**Status:** Draft for validation

## 1. Purpose

Define the functional and nonfunctional requirements for Awrlod, a public responsive web application for discovering available media options from submitted video URLs and downloading media only where permitted.

## 2. Scope

### In scope
- Public responsive web application.
- URL input and platform detection for YouTube, TikTok, Instagram, Facebook, and X.
- Safe URL validation.
- Platform adapter architecture.
- Permitted metadata and format retrieval.
- Format selection and temporary media delivery.
- Temporary processing and automatic cleanup.
- Anonymous quota enforcement.
- Aggregate operational analytics.

### Out of scope
- Accounts, sign-up, profiles, and download history.
- Permanent media storage.
- Social feeds and recommendations.
- Private or access-controlled content extraction.
- Bypassing DRM, authentication, paywalls, or anti-bot controls.
- Guaranteeing downloads from every public URL regardless of platform restrictions.

## 3. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-001 | Accept a video URL. | P0 |
| FR-002 | Identify the URL's platform. | P0 |
| FR-003 | Validate the URL and reject unsafe input. | P0 |
| FR-004 | Check platform integration availability. | P0 |
| FR-005 | Retrieve metadata using a permitted integration. | P0 |
| FR-006 | Display title, thumbnail, and duration when available. | P0 |
| FR-007 | Display only formats and resolutions actually returned. | P0 |
| FR-008 | Allow selection of an available format. | P0 |
| FR-009 | Create a processing job for a valid selection. | P0 |
| FR-010 | Process and deliver media when permitted. | P0 |
| FR-011 | Merge separate audio/video streams when necessary and permitted. | P0 |
| FR-012 | Issue a short-lived download link. | P0 |
| FR-013 | Delete temporary media after delivery or expiry. | P0 |
| FR-014 | Enforce daily search quotas. | P0 |
| FR-015 | Enforce daily unique-video download quotas. | P0 |
| FR-016 | Show loading, success, error, and unavailable states. | P0 |
| FR-017 | Record anonymous aggregate usage metrics. | P1 |
| FR-018 | Support configurable platform availability. | P1 |

## 4. Nonfunctional requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-001 | Usability | Main workflow is understandable without an account or tutorial. |
| NFR-002 | Responsiveness | Interface adapts to mobile, tablet, and desktop. |
| NFR-003 | Performance | Avoid unnecessary media re-encoding. |
| NFR-004 | Reliability | Failed jobs are never reported as successful. |
| NFR-005 | Security | Protect against SSRF, unsafe redirects, and path traversal. |
| NFR-006 | Privacy | Do not maintain persistent user download histories. |
| NFR-007 | Privacy | Do not store submitted URLs in application analytics. |
| NFR-008 | Privacy | Do not store raw IP addresses in application analytics. |
| NFR-009 | Maintainability | Platform integrations implement a shared adapter contract. |
| NFR-010 | Scalability | Background workers can scale independently. |
| NFR-011 | Compatibility | Support current mainstream browsers. |
| NFR-012 | Accessibility | Target WCAG 2.2 AA. |
| NFR-013 | Recovery | Interrupted jobs eventually reach a terminal state. |
| NFR-014 | Resource control | Apply configurable time, size, CPU, memory, and concurrency limits. |

## 5. Business rules

- BR-001: No registration or account is required.
- BR-002: No persistent download history is maintained.
- BR-003: 20 searches per quota identity per UTC day.
- BR-004: 10 unique successfully downloaded videos per quota identity per UTC day.
- BR-005: Re-downloading the same video does not consume another unique-video slot.
- BR-006: Failed downloads do not consume unique-video quota.
- BR-007: Daily quota resets at 00:00 UTC.
- BR-008: Temporary media is deleted after delivery or expiry.
- BR-009: Only actual available formats are displayed.
- BR-010: Only permitted platform operations are executed.
- BR-011: All five platforms remain visible in the interface.
- BR-012: Unavailable integrations display a clear unavailable state.
- BR-013: Analytics contain aggregate metrics, not individual browsing histories.
- BR-014: Aggregate analytics use daily counters only and never persist raw IP addresses, browser tokens, job IDs, submitted URLs, or provider video IDs. Page-load counts are not represented as unique people.

## 6. Quota identity

Use a random temporary browser token combined with a daily HMAC-derived network identifier for quota enforcement. Keep quota data short-lived, do not store raw IP addresses in application analytics, and apply aggregate network abuse limits. This is pseudonymous processing and must be disclosed in the privacy policy.

## 7. Validation criteria

- Invalid URLs are rejected.
- Unsupported URLs produce a clear error.
- Recognized but unavailable platforms do not trigger unauthorized fallback extraction.
- No unavailable resolution is displayed.
- Failed jobs release unique-download quota reservations.
- Duplicate videos do not consume additional unique slots for the same quota identity/day.
- Expired download tokens are rejected.
- Temporary assets become inaccessible after expiry.
- Worker failures cannot leave jobs processing indefinitely.
- Main workflow is keyboard accessible.