# Provider integration checklist

This checklist is mandatory before enabling any platform adapter.

## Required evidence

For each provider, record:
- Written approval or contract reference and the approved account/application.
- Exact permitted operations: identity, metadata, media access, format discovery, and download delivery.
- Allowed content ownership/access scope and user-consent requirements.
- Rate limits, attribution requirements, retention rules, and geographic restrictions.
- Production and test credentials, redirect URIs, scopes, and token rotation process.

Do not put credentials or private approval documents in Git. Store secrets in the deployment secret manager and share approval evidence through an access-controlled channel.

## Adapter implementation gate

An adapter may be registered only after:
1. The provider's official API documentation and approval scope are reviewed.
2. OAuth and token refresh follow the provider's documented flow.
3. Every returned format is derived from provider data, never inferred.
4. Private, deleted, restricted, or unauthorized resources fail closed.
5. Network calls enforce timeouts, bounded response sizes, redirect validation, and connection-time DNS/IP checks.
6. Tokens and signed media URLs are redacted from logs and never sent to analytics.
7. Contract tests cover success, permission denial, expiry, throttling, malformed responses, and provider outages.
8. Legal and product approval is recorded for the specific operation.

## Runtime configuration

Use provider-specific environment variables with namespaced prefixes, for example:
- `AWRLOD_YOUTUBE_CLIENT_ID`
- `AWRLOD_YOUTUBE_CLIENT_SECRET`
- `AWRLOD_YOUTUBE_REDIRECT_URI`

These are naming examples, not a claim that YouTube exposes a general-purpose public video-download API. Configure only credentials and scopes the provider has explicitly approved. Never add secrets to `.env.example`, source code, issues, or commits.

## Current implementation state

The backend now has a typed adapter contract and an explicit registry. The registry starts empty. All five platform integrations remain unavailable until concrete, reviewed adapters are implemented and registered. Metadata retrieval, format discovery, media transfer, background jobs, quotas, and temporary storage are not yet production features.
