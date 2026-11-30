# Awrlod — Test Plan

**Version:** 0.1  
**Status:** Draft

## 1. Test levels

- Unit: URL parser, quota calculations, state transitions, adapter contract.
- Integration: API/queue, worker/storage, adapter/API.
- Validation: end-to-end workflow against the SRS.
- System: browser, API, worker, storage, network, cleanup.
- Security: SSRF, unsafe redirects, token guessing, path traversal, malicious media.
- Performance: concurrent jobs, queue delay, throughput, resource consumption.
- Usability: representative users complete the workflow.
- Accessibility: keyboard navigation, screen readers, contrast, reduced motion.

## 2. Core test cases

| ID | Scenario | Expected result |
|---|---|---|
| TC-001 | Valid supported URL | Platform recognized |
| TC-002 | Invalid URL | Validation error |
| TC-003 | Unknown platform | Unsupported message |
| TC-004 | Recognized but unavailable platform | Download unavailable |
| TC-005 | Search quota exceeded | Request rejected |
| TC-006 | Same video downloaded twice | One unique slot consumed |
| TC-007 | Processing failure | Quota reservation released |
| TC-008 | Unsupported resolution | Never displayed |
| TC-009 | Expired token | Access denied |
| TC-010 | Redirect to private IP | Request blocked |
| TC-011 | Worker crash | Job reaches failure/recovery state |
| TC-012 | Expired media | Asset deleted or inaccessible |

## 3. Acceptance criteria

- Invalid URLs are rejected before processing.
- Unsupported integrations do not use unauthorized fallback methods.
- Only actual available formats are displayed.
- Failed downloads do not consume unique-download quota.
- Duplicate video downloads do not consume another unique slot for the same identity/day.
- Temporary assets are inaccessible after expiry.
- Application analytics do not contain full submitted URLs or raw IPs.
- Worker failures cannot leave jobs indefinitely processing.
- Main workflow is keyboard accessible.
- Responsive layout works on supported mobile and desktop browsers.

## 4. Release gate

All P0 requirements must have traceable passing tests. Security, platform permission, hosting, and cost reviews must pass before public launch.

## UI regression checks

- Verify Dark Technical is the default theme and uses IBM Plex Sans.
- Verify Raycast-inspired Light is a distinct layout treatment and uses Instrument Sans.
- Verify YouTube, TikTok, Instagram, Facebook, and X use their official Simple Icons brand paths.
- Verify platform availability is labeled independently from platform identity.
- Verify no placeholder thumbnail, fabricated metadata, or fake download control is rendered.
- Verify URL input states: default, keyboard focus, checking, invalid, unavailable, and API error.
- Verify both themes at 320px, tablet, and desktop widths.
- Verify keyboard navigation, visible focus, live status announcements, and reduced-motion behavior.
