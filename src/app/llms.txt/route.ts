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
    // Use the current request origin if the configured public URL is invalid.
  }
  return requestOrigin;
}

export async function GET(request: NextRequest) {
  const origin = getSiteOrigin(request.nextUrl.origin);
  const body = `# Awrlod

> Awrlod is a web-based video link checker and downloader interface. It recognizes links from YouTube, TikTok, Instagram, Facebook, and X. Link recognition does not guarantee that a download integration is enabled or that a particular video can be processed.

## Product

- Paste a supported video link, select its platform, and search to check availability.
- When an enabled, permitted integration can process a video, Awrlod displays the formats and resolutions returned by the source.
- Awrlod does not invent formats, upscale files and label them as native quality, or bypass private-account settings, authentication, DRM, paywalls, or platform access controls.
- Awrlod is designed without user accounts or a personal download history. Media processing is temporary and subject to job expiry and cleanup.
- Users should only download content they own or have permission to save and must follow platform terms and applicable laws.

## Platform pages

- [YouTube video downloader](${origin}/youtube-video-downloader): Check YouTube video link availability and actual returned formats.
- [TikTok video downloader](${origin}/tiktok-video-downloader): Check TikTok video link availability and actual returned formats.
- [Instagram video downloader](${origin}/instagram-video-downloader): Check Instagram video and Reel link availability.
- [Facebook video downloader](${origin}/facebook-video-downloader): Check Facebook video link availability and actual returned formats.
- [X video downloader](${origin}/x-video-downloader): Check video post link availability on X.

## Video guides

- [Video downloading guides](${origin}/guides): Practical explanations of video formats, quality, link availability, and processing.
- [Video formats and quality explained](${origin}/guides/video-formats-and-quality): Resolution, containers, codecs, and audio/video streams.
- [Why a video link may not work](${origin}/guides/why-video-links-fail): Common reasons a recognized URL cannot be processed.
- [How video link processing works](${origin}/guides/how-video-link-processing-works): URL validation, source checks, format discovery, processing, and temporary delivery.

## Helpful pages

- [Awrlod home](${origin}/)
- [Frequently asked questions](${origin}/faq)
- [About Awrlod](${origin}/about)
- [Help and support](${origin}/support)
- [Privacy policy](${origin}/privacy)
- [Terms of service](${origin}/terms)
- [XML sitemap](${origin}/sitemap.xml)

## Accuracy notes

Platform availability can change. The website's live interface and responses for a submitted link are the source of truth for current processing availability and format options. Awrlod is not affiliated with or endorsed by the named platforms.
`;
  return new Response(body, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "public, max-age=3600, s-maxage=3600",
    },
  });
}
