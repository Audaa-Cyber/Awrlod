import { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

function getSiteOrigin(requestOrigin: string) {
  const configured = process.env.NEXT_PUBLIC_SITE_URL?.trim();
  if (!configured) return requestOrigin;
  try {
    const url = new URL(configured);
    if ((url.protocol === "https:" || url.protocol === "http:") && !url.username && !url.password) {
      return url.origin;
    }
  } catch {
    // Fall back to the current request origin when the environment value is invalid.
  }
  return requestOrigin;
}

export async function GET(request: NextRequest) {
  const origin = getSiteOrigin(request.nextUrl.origin);
  const body = `User-agent: *
Allow: /
Disallow: /api/\nDisallow: /admin

Sitemap: ${origin}/sitemap.xml
`;
  return new Response(body, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "public, max-age=3600, s-maxage=3600",
    },
  });
}
