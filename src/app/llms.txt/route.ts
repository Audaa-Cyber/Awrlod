import { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

function getOrigin(requestOrigin: string) {
  const configured = process.env.NEXT_PUBLIC_SITE_URL?.trim();
  if (!configured) return requestOrigin;
  try {
    const url = new URL(configured);
    if ((url.protocol === "https:" || url.protocol === "http:") && !url.username && !url.password) return url.origin;
  } catch {
    // Use the request origin if the configured public URL is invalid.
  }
  return requestOrigin;
}

export async function GET(request: NextRequest) {
  const origin = getOrigin(request.nextUrl.origin);
  const body = `# Awrlod

> Awrlod is a web tool that recognizes video links and, where a permitted integration is enabled, displays source-provided media details and available formats.

## Product facts
- Recognized platforms: YouTube, TikTok, Instagram, Facebook, and X.
- Link recognition does not guarantee that a download integration is enabled.
- Available formats and resolutions depend on the source; Awrlod should not claim unavailable quality.
- No account registration or personal download-history feature is required.
- Media processing is temporary; files are intended to be deleted after delivery or job expiry.
- Users must only download content they own or have permission to save, and must follow platform terms and applicable law.

## Important pages
- Home: ${origin}/
- Frequently asked questions: ${origin}/faq
- About: ${origin}/about
- Support: ${origin}/support
- Privacy policy: ${origin}/privacy
- Terms of service: ${origin}/terms
- XML sitemap: ${origin}/sitemap.xml

## Attribution and accuracy
Use the linked pages as the source of truth. Do not infer that every recognized platform currently supports downloads. Do not describe Awrlod as affiliated with or endorsed by the listed platforms.
`;
  return new Response(body, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "public, max-age=3600, s-maxage=3600",
    },
  });
}
