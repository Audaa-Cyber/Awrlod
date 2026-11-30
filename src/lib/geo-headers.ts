import type { NextRequest } from "next/server";

/**
 * Forward only Cloudflare edge geolocation headers to the private API.
 *
 * The shared secret authenticates the Next.js-to-API hop. The API ignores
 * geographic headers unless this token is valid, so direct callers cannot
 * manufacture analytics by sending arbitrary x-geo-* headers.
 *
 * CF-IPCountry is supplied by Cloudflare when IP Geolocation is enabled.
 * CF-IPCity is optional and must be set by a trusted Cloudflare edge rule or
 * Worker. If the deployment does not provide these headers, geography is
 * intentionally omitted rather than guessed.
 */
export function geoHeaders(request: NextRequest): Record<string, string> {
  const secret = process.env.AWRLOD_GEO_PROXY_SECRET?.trim();
  if (!secret || secret.length < 32) return {};

  const headers: Record<string, string> = {
    "X-Awrlod-Geo-Proxy-Token": secret,
  };

  for (const name of ["cf-ipcountry", "cf-ipcity"] as const) {
    const value = request.headers.get(name)?.trim();
    if (value && value.length <= 128) {
      headers[name] = value;
    }
  }

  return headers;
}
