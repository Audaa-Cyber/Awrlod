# Single-node container deployment

This Compose setup is for a **single Linux VM or container host**. It is not a multi-node or million-visitor deployment. The API and worker share one local SQLite volume and one private media volume. Do not scale the API or worker services horizontally.

## 1. Prepare secrets

Copy the example file:

```bash
cp deploy.env.example .env.production
```

Generate three independent HMAC secrets. Run this command three separate times and use a different result for each setting:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Generate the Fernet encryption key:

```bash
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Put the four values and the separate `AWRLOD_GEO_PROXY_SECRET` in `.env.production`. Generate the geo proxy secret independently with the same random-secret command. Keep this file out of Git and backups that are not encrypted. Keep the values stable; losing the Fernet key makes queued job payloads unreadable.

Leave `AWRLOD_YTDLP_ENABLED_PLATFORMS` empty until the permission and terms review for each provider is complete. YouTube additionally requires prior written approval for this particular download service. Do not set its approval flag without that approval.

## 2. Build and start

Requirements: Docker Engine and the Docker Compose plugin.

```bash
docker compose --env-file .env.production build
docker compose --env-file .env.production up -d
docker compose --env-file .env.production ps
docker compose --env-file .env.production logs -f web api worker
```

The web app listens on `127.0.0.1:3000`. The API is not published to the host; only the web container can reach it over the private Compose network. The API and worker share the persistent `awrlod-data` volume.

## 3. Put a TLS reverse proxy in front

Configure the host's reverse proxy to send public HTTPS traffic to `http://127.0.0.1:3000`. An Nginx example is provided in [nginx.conf.example](nginx.conf.example). Adapt the hostname and certificate paths before use. The proxy must:

- Terminate TLS and redirect HTTP to HTTPS.
- Overwrite `X-Real-IP` with the actual client IP. Strip any client-supplied `X-Real-IP` first.
- Preserve the `Host` header and support streaming responses.
- Disable response buffering for `/api/deliver/*` and use a read timeout long enough for large downloads (up to the configured job/file limits).
- Redact the signed token path from access logs for `/api/deliver/*` and `/api/v1/downloads/*`. These URLs contain bearer credentials.
- Apply edge rate limits and bot/abuse controls before traffic reaches Next.js.

The API trusts `X-Real-IP` only when the direct peer is the fixed Next.js container address `172.30.0.10`. If you change the Compose network or web container address, update `AWRLOD_TRUSTED_PROXY_IPS` accordingly.

### Geographic analytics (optional)

Geographic analytics are aggregate-only and require a trusted edge provider. For the Cloudflare path, enable Cloudflare IP Geolocation and keep the origin inaccessible except through Cloudflare. Cloudflare must overwrite `CF-IPCountry`; never create that header from a browser-provided value. City reporting is optional: if you want it, configure a trusted Cloudflare Worker or edge rule to set `CF-IPCity` from Cloudflare's edge request metadata. The application forwards only these two Cloudflare headers and ignores arbitrary `x-geo-*` and Vercel headers.

Set the same independently generated `AWRLOD_GEO_PROXY_SECRET` in the Next.js and API service environments. The Next.js proxy sends it only on server-to-server API requests; the API records geography only when the token matches. If EthioDeploy does not provide Cloudflare edge headers or cannot keep the origin behind the trusted proxy, leave geographic analytics disabled rather than accepting spoofable location data. Missing city metadata simply means country-level reporting.

Geographic `visits` are page-load counts, not unique people: Awrlod does not create visitor identities or retain per-person location histories. Search and download totals are aggregate events; a bulk download contributes one download event per successfully completed video. The dashboard intentionally labels page activity as visits to avoid implying unique-user tracking.

## 4. Worker egress is a hard requirement

The yt-dlp extractor performs provider metadata requests in the API process and media downloads in the worker. Both containers need outbound HTTPS access. The application-level URL allowlist does **not** fully constrain yt-dlp's provider/CDN requests.

Before enabling any provider, enforce outbound network policy at the host firewall or a dedicated egress gateway for both API and worker traffic. Block loopback, private, link-local, multicast, reserved, and cloud metadata destinations, including after DNS resolution and redirects. Allow only the provider endpoints and media CDN destinations that were reviewed. Do not treat `AWRLOD_MEDIA_HOSTS` as a complete yt-dlp egress firewall.

Run the worker with CPU, memory, process-count, and disk limits. The Compose file sets baseline container limits, but host-level egress controls and monitoring remain your responsibility.

## 5. Storage, retention, and backups

- Monitor free disk space on the Docker volume. Single downloads are capped at 1 GiB by default; a batch ZIP is capped at 2 GiB.
- Temporary media and SQLite databases are stored in the private `awrlod-data` volume.
- Delivered media is deleted after the response stream finishes. Expired files and abandoned batch staging directories are removed by the worker cleanup loop.
- Back up the volume only while accounting for SQLite WAL files. Encrypt backups because they contain job metadata and temporary user content.
- Back up the four secrets separately and securely. A database backup without the Fernet key cannot recover encrypted queued job payloads.
- Never serve `/data` as a static directory.

## 6. Known deployment limits

- SQLite and local media storage are single-node only. Do not run multiple API replicas or multiple hosts against this volume.
- Serverless functions are not suitable for the worker process, local SQLite state, or long-running streamed downloads.
- The app has no production autoscaling, distributed queue, object storage, or global rate-limit service yet.
- The default quotas are per browser-session/IP per UTC day. A shared IP can reach the aggregate limit sooner; this is intentional abuse protection, not a per-person guarantee.
- A public URL does not grant permission to download. Keep integrations disabled until the provider permission review is complete.

For a multi-node public launch, replace SQLite with a shared transactional database, move media to private object storage with lifecycle expiry, add a distributed queue, centralize rate limits, and load-test the full pipeline. Do that before claiming support for large traffic volumes.
