import { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

function getSiteOrigin(requestOrigin: string) {
  const configured = process.env.NEXT_PUBLIC_SITE_URL?.trim();
  if (!configured) return requestOrigin;
  try {
    const url = new URL(configured);
    if ((url.protocol === "https:" || url.protocol === "http:") && !url.username && !url.password) return url.origin;
  } catch {
    // Fall back to the current request origin when the environment value is invalid.
  }
  return requestOrigin;
}

export async function GET(request: NextRequest) {
  const origin = getSiteOrigin(request.nextUrl.origin);
  const paths = ["/", "/faq", "/about", "/support", "/sitemap", "/privacy", "/terms", "/youtube-video-downloader", "/tiktok-video-downloader", "/instagram-video-downloader", "/facebook-video-downloader", "/x-video-downloader", "/guides", "/guides/video-formats-and-quality", "/guides/why-video-links-fail", "/guides/how-video-link-processing-works"];
  const urls = paths.map((path) => `<url><loc>${origin}${path}</loc></url>`).join("");
  const xml = `<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${urls}</urlset>`;
  return new Response(xml, {
    headers: {
      "Content-Type": "application/xml; charset=utf-8",
      "Cache-Control": "public, max-age=3600, s-maxage=3600",
    },
  });
}
