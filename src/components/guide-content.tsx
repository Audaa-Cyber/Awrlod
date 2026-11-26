import Link from "next/link";

export type GuideSection = {
  heading: string;
  paragraphs: string[];
  bullets?: string[];
};

export type Guide = {
  slug: string;
  title: string;
  description: string;
  summary: string;
  readingTime: string;
  sections: GuideSection[];
  related: { label: string; href: string }[];
};

export const guides: Guide[] = [
  {
    slug: "video-formats-and-quality",
    title: "Video formats and quality explained",
    description: "Understand video resolution, containers, codecs, and separate audio and video streams before choosing a download format.",
    summary: "Video quality is more than a resolution number. The source file, codec, bitrate, container, and available audio all affect the result. Awrlod should show only formats actually returned for the link being checked.",
    readingTime: "5 min read",
    sections: [
      {
        heading: "What does video resolution mean?",
        paragraphs: [
          "Resolution describes the number of pixels in a video frame, usually written as width × height. Labels such as 720p, 1080p, and 2160p are shorthand for common vertical pixel counts.",
          "A larger resolution can contain more visual detail, but it does not automatically mean a better-looking video. The original recording, compression, bitrate, and display size also matter."
        ],
        bullets: ["720p is commonly called HD.", "1080p is commonly called Full HD.", "2160p is commonly called 4K UHD."]
      },
      {
        heading: "What is the difference between a container and a codec?",
        paragraphs: [
          "A container is the file format that holds media tracks and related information. MP4 and WebM are examples of containers.",
          "A codec is the method used to encode or decode a video or audio stream. H.264, VP9, AV1, and AAC are examples. A container can support more than one codec, so an MP4 label alone does not describe every compatibility or quality detail."
        ]
      },
      {
        heading: "Why might audio and video be separate?",
        paragraphs: [
          "Some sources provide high-quality video and audio as separate streams. A downloader may need to fetch both streams and combine them into one playable file.",
          "Combining streams into a container that supports their codecs can preserve the encoded audio and video. Re-encoding is a different process that decodes and compresses media again, which can take longer and may reduce quality."
        ]
      },
      {
        heading: "Why does the same video have different quality options?",
        paragraphs: [
          "Available formats depend on what the source exposes for that particular video and what the enabled integration can access. Two videos on the same platform can return different resolutions, codecs, containers, and audio options.",
          "A responsible tool should not promise 1080p or 4K before checking the source. It should not upscale a lower-resolution file and present it as native 4K."
        ]
      },
      {
        heading: "How should you choose a format?",
        paragraphs: ["Choose a format that works with the device or editor you plan to use, then compare the actual resolution, audio availability, and file size shown for that video."],
        bullets: ["Choose a format with audio included if you want one ready-to-play file.", "A video-only stream may need a matching audio stream before it is useful.", "Prefer a compatible container over a larger resolution label that your workflow cannot use.", "If file size is unknown, do not assume it from resolution alone."]
      }
    ],
    related: [
      { label: "Check a YouTube video link", href: "/youtube-video-downloader" },
      { label: "Check a TikTok video link", href: "/tiktok-video-downloader" },
      { label: "Awrlod FAQ", href: "/faq" }
    ]
  },
  {
    slug: "why-video-links-fail",
    title: "Why a video link may not work",
    description: "Learn why a video URL can be recognized but unavailable, and how to troubleshoot common link and access problems.",
    summary: "A valid video URL does not guarantee that its media can be processed. The post may be private, removed, region-restricted, unsupported, or unavailable through the integration currently enabled for that source.",
    readingTime: "4 min read",
    sections: [
      {
        heading: "A recognized link is not the same as an available video",
        paragraphs: [
          "Link recognition checks whether a URL belongs to a known platform and matches an expected link pattern. Processing is a separate step that asks the source for video details and available media.",
          "A tool can recognize a YouTube, TikTok, Instagram, Facebook, or X URL even when it cannot retrieve that video's media. A clear unavailable message is more accurate than pretending every recognized link is downloadable."
        ]
      },
      {
        heading: "Common reasons a video cannot be processed",
        paragraphs: ["The cause can be related to the link, the content's visibility, the source platform, or the integration."],
        bullets: [
          "The URL is incomplete, malformed, or points to a page rather than a supported video.",
          "The post was deleted, removed, or made unavailable by its owner.",
          "The content is private, login-only, members-only, or otherwise access-restricted.",
          "The source applies regional restrictions or temporary availability limits.",
          "The platform integration is disabled, unsupported, or temporarily unable to retrieve the media.",
          "The platform changed its delivery behavior and the integration needs maintenance."
        ]
      },
      {
        heading: "What can you check?",
        paragraphs: ["Try these basic checks before submitting the link again."],
        bullets: [
          "Copy the link again from the platform's Share option.",
          "Open the link in your browser and confirm that the post is still available to you.",
          "Check that you selected the matching platform in the Awrlod interface.",
          "Remove accidental spaces before or after the URL.",
          "If the source is temporarily unavailable, wait and try again later."
        ]
      },
      {
        heading: "What a downloader should not do",
        paragraphs: [
          "A downloader should not bypass private-account settings, authentication, DRM, paywalls, or other access controls to make an unavailable link work. It should also avoid asking users to submit passwords, session cookies, or private account credentials.",
          "Only download content you own or have permission to save. Public accessibility by itself does not grant copyright or reuse rights."
        ]
      },
      {
        heading: "Still having trouble?",
        paragraphs: ["Check the Awrlod FAQ for product limitations. If you report a problem, include the platform, a sanitized error message, and the approximate time. Do not publish private links, credentials, access tokens, or personal information in a public issue."]
      }
    ],
    related: [
      { label: "Frequently asked questions", href: "/faq" },
      { label: "Awrlod help and support", href: "/support" },
      { label: "How Awrlod processes a video link", href: "/guides/how-video-link-processing-works" }
    ]
  },
  {
    slug: "how-video-link-processing-works",
    title: "How video link processing works",
    description: "A practical explanation of link recognition, metadata checks, format discovery, download jobs, and temporary media handling.",
    summary: "A video-link workflow has several distinct stages: validate the URL, identify its platform, retrieve available metadata and formats through an enabled integration, process the selected media, and deliver the resulting file.",
    readingTime: "5 min read",
    sections: [
      {
        heading: "1. Validate and recognize the link",
        paragraphs: [
          "The first step is checking whether the submitted value is a valid web URL and whether its hostname belongs to a platform the application recognizes. Host validation helps reject unrelated or unsafe destinations.",
          "Recognition identifies the likely source. It does not prove that the video is public, that the user has permission to save it, or that a download integration is enabled."
        ]
      },
      {
        heading: "2. Check whether the source can be accessed",
        paragraphs: [
          "When an integration is enabled, the application can request metadata such as a title, creator, duration, and thumbnail. It can also ask the source which media formats are available.",
          "The result can vary by video. Private, deleted, restricted, or unsupported content may not return usable metadata or formats."
        ]
      },
      {
        heading: "3. Show the formats that are actually available",
        paragraphs: [
          "A format list should reflect the source response rather than a fixed menu of promised resolutions. A video may offer one combined file, separate audio and video streams, or fewer options than another video.",
          "If separate streams are selected, the processing pipeline may combine them into a compatible container. The application should avoid unnecessary re-encoding when stream copying is possible."
        ]
      },
      {
        heading: "4. Process and deliver the selected media",
        paragraphs: [
          "After a user selects an available format, the application creates a processing job. A worker retrieves the selected media, reports real progress where the source provides enough information, and prepares the result for delivery.",
          "For a batch, each submitted video should be checked independently. A combined archive should use safe filenames and enforce limits on the number of items, total size, and processing time."
        ]
      },
      {
        heading: "5. Keep temporary processing temporary",
        paragraphs: [
          "Temporary media storage is different from a personal media library. A privacy-minded workflow limits how long media files and job data remain available and removes temporary files after delivery or expiry.",
          "Operational systems may still need short-lived job state and aggregate service metrics. Those records should not become a personal browsing or download history."
        ]
      },
      {
        heading: "Permission and platform limits still apply",
        paragraphs: [
          "A technically accessible URL is not proof that a user has permission to download or reuse its content. Users should only save content they own or are authorized to save and should follow applicable platform terms and laws.",
          "A downloader should not bypass authentication, private-account settings, DRM, paywalls, or platform access controls. Platform recognition should never be presented as a guarantee of successful processing."
        ]
      }
    ],
    related: [
      { label: "About Awrlod", href: "/about" },
      { label: "Video formats and quality explained", href: "/guides/video-formats-and-quality" },
      { label: "Why a video link may not work", href: "/guides/why-video-links-fail" }
    ]
  }
];

export function GuideArticle({ guide }: { guide: Guide }) {
  const origin = process.env.NEXT_PUBLIC_SITE_URL?.trim();
  let pageUrl: string | undefined;
  if (origin) {
    try {
      const parsed = new URL(origin);
      if ((parsed.protocol === "https:" || parsed.protocol === "http:") && !parsed.username && !parsed.password) {
        pageUrl = parsed.origin + "/guides/" + guide.slug;
      }
    } catch {
      // Keep structured data URLs relative-free when no valid public origin is configured.
    }
  }

  const graph = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "Article",
        ...(pageUrl ? { "@id": pageUrl + "#article", mainEntityOfPage: pageUrl } : {}),
        headline: guide.title,
        description: guide.description,
        inLanguage: "en",
        publisher: { "@type": "Organization", name: "Awrlod" }
      },
      ...(pageUrl ? [{
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Home", item: pageUrl.replace(/\/guides\/[^/]+$/, "/") },
          { "@type": "ListItem", position: 2, name: "Guides", item: pageUrl.replace(/\/guides\/[^/]+$/, "/guides") },
          { "@type": "ListItem", position: 3, name: guide.title, item: pageUrl }
        ]
      }] : [])
    ]
  };

  return (
    <main className="guide-shell">
      <header className="guide-topbar">
        <Link className="guide-brand" href="/">◢ awrlod</Link>
        <nav aria-label="Main navigation"><Link href="/guides">Guides</Link><Link href="/faq">FAQ</Link><Link href="/#download">Open downloader</Link></nav>
      </header>
      <article className="guide-article">
        <nav className="guide-breadcrumb" aria-label="Breadcrumb">
          <Link href="/">Home</Link><span>/</span><Link href="/guides">Guides</Link><span>/</span><span aria-current="page">{guide.title}</span>
        </nav>
        <span className="guide-eyebrow">AWRLOD GUIDE · {guide.readingTime.toUpperCase()}</span>
        <h1>{guide.title}</h1>
        <p className="guide-summary">{guide.summary}</p>
        <div className="guide-body">
          {guide.sections.map((section) => (
            <section key={section.heading}>
              <h2>{section.heading}</h2>
              {section.paragraphs.map((paragraph) => <p key={paragraph}>{paragraph}</p>)}
              {section.bullets && <ul>{section.bullets.map((bullet) => <li key={bullet}>{bullet}</li>)}</ul>}
            </section>
          ))}
        </div>
        <aside className="guide-related">
          <h2>Related resources</h2>
          {guide.related.map((item) => <Link href={item.href} key={item.href}>{item.label}<span aria-hidden="true">↗</span></Link>)}
        </aside>
        <p className="guide-disclaimer">This guide explains general video and link-processing concepts. Actual platform availability and formats vary by source and by the integrations enabled in the Awrlod deployment. Only save content you own or have permission to download.</p>
      </article>
      <footer className="guide-footer"><span>© {new Date().getFullYear()} Awrlod</span><nav aria-label="Footer"><Link href="/about">About</Link><Link href="/privacy">Privacy</Link><Link href="/terms">Terms</Link><Link href="/support">Support</Link></nav></footer>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(graph) }} />
    </main>
  );
}
