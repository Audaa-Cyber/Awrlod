import Link from "next/link";

export type PlatformLanding = {
  id: "youtube" | "tiktok" | "instagram" | "facebook" | "x";
  name: string;
  title: string;
  description: string;
  intro: string;
  answer: string;
  linkLabel: string;
  steps: string[];
  faqs: { question: string; answer: string }[];
};

export const platformLandings: Record<string, PlatformLanding> = {
  "youtube-video-downloader": {
    id: "youtube",
    name: "YouTube",
    title: "YouTube Video Downloader",
    description: "Check a YouTube video link with Awrlod. See whether the video can be processed and review the formats and resolutions actually available.",
    intro: "Use Awrlod to check a YouTube video link and see which media formats are available. When the YouTube integration is enabled and the video can be processed, Awrlod displays the actual formats and resolutions returned by the source.",
    answer: "Awrlod is an online tool for checking YouTube video links and, when its permitted YouTube integration can access a video, displaying the media formats available for it. Paste a link to check availability. Private, restricted, or unsupported videos may not be processable.",
    linkLabel: "Check a YouTube link",
    steps: ["Copy the YouTube video link from the Share menu.", "Open Awrlod with YouTube selected and paste the link.", "Choose Search to check availability and view the formats returned for that video."],
    faqs: [
      { question: "How do I use the YouTube video downloader?", answer: "Copy a YouTube link, open the Awrlod downloader with YouTube selected, paste the link, and choose Search. Available options appear only when the enabled integration can process that video." },
      { question: "Can I download YouTube videos in 1080p or 4K?", answer: "Available resolutions depend on the source video and the formats Awrlod can access. The interface should show only genuine available options, not invented or upscaled resolutions." },
      { question: "Can Awrlod download a private or members-only YouTube video?", answer: "Awrlod does not bypass sign-in requirements, memberships, privacy settings, DRM, or other access controls. A link may be recognized without being available for processing." },
      { question: "Why is my YouTube link not working?", answer: "The video may be private, restricted, removed, unavailable in your region, or unsupported by the currently enabled integration. URL recognition does not guarantee that a video can be processed." },
    ],
  },
  "tiktok-video-downloader": {
    id: "tiktok",
    name: "TikTok",
    title: "TikTok Video Downloader",
    description: "Check TikTok video links with Awrlod. See whether a video can be processed and review the formats and quality options actually available.",
    intro: "Awrlod lets you check a TikTok video link and inspect the media options returned when processing is available. No quality or format is promised in advance because availability can vary by video and source access.",
    answer: "Awrlod checks TikTok video links and can display available media options when the video is accessible through an enabled, permitted integration. Paste the TikTok link and choose Search. Availability and quality depend on the specific video and source response.",
    linkLabel: "Check a TikTok link",
    steps: ["Copy the TikTok video's link using Share.", "Open Awrlod with TikTok selected and paste the link.", "Choose Search to check whether the link can be processed and view any available formats."],
    faqs: [
      { question: "How can I check a TikTok video with Awrlod?", answer: "Copy the video's TikTok link, paste it into Awrlod with TikTok selected, and choose Search. If processing is available, the returned media options will be displayed." },
      { question: "Does Awrlod guarantee watermark-free TikTok downloads?", answer: "No. Awrlod does not promise watermark removal or a particular version of a video. It can only show media options genuinely available through its permitted integration." },
      { question: "Can I download a private TikTok video?", answer: "Awrlod does not bypass private-account settings, login requirements, or other access controls. Only submit content you are authorized to access and save." },
      { question: "Why is my TikTok link unavailable?", answer: "The video may be private, removed, region-restricted, or inaccessible to the currently enabled integration. URL recognition alone does not guarantee download availability." },
    ],
  },
  "instagram-video-downloader": {
    id: "instagram",
    name: "Instagram",
    title: "Instagram Video Downloader",
    description: "Check Instagram video and Reel links with Awrlod. Review actual format and quality options when the content can be processed.",
    intro: "Check an Instagram video or Reel link with Awrlod. If the content is accessible through an enabled, permitted integration, the tool can show the media formats and quality options returned for that item.",
    answer: "Awrlod checks Instagram video and Reel links. When a post is accessible through an enabled, permitted integration, it can show the media formats returned for that post. It cannot bypass private-account settings, login requirements, or other access controls.",
    linkLabel: "Check an Instagram link",
    steps: ["Copy the Instagram post or Reel link using Share.", "Open Awrlod with Instagram selected and paste the link.", "Choose Search to check availability and inspect any returned media formats."],
    faqs: [
      { question: "Can I check Instagram Reels with Awrlod?", answer: "You can submit an Instagram Reel link for a check. Whether it can be processed depends on the content's accessibility and the currently enabled integration." },
      { question: "Can Awrlod download private Instagram videos?", answer: "No. Awrlod does not bypass private-account settings, login requirements, or other access controls. Only submit content you are authorized to access and save." },
      { question: "Can I download an Instagram video in its original quality?", answer: "Quality options depend on the media returned for that post. Awrlod displays only formats and resolutions that are actually available through the integration." },
      { question: "Why is my Instagram Reel link not working?", answer: "The post may be private, removed, restricted, or inaccessible to the currently enabled integration. A valid Instagram URL does not guarantee that the media can be processed." },
    ],
  },
  "facebook-video-downloader": {
    id: "facebook",
    name: "Facebook",
    title: "Facebook Video Downloader",
    description: "Check Facebook video links with Awrlod. See whether processing is available and review the actual formats and resolutions returned.",
    intro: "Use Awrlod to check a Facebook video link. When a video is accessible through an enabled integration, the downloader displays the media options that are genuinely available for that source.",
    answer: "Awrlod checks Facebook video links and displays available media options when the video is accessible through an enabled, permitted integration. Paste a link and choose Search to check it. Private or restricted videos cannot be accessed by bypassing their controls.",
    linkLabel: "Check a Facebook link",
    steps: ["Copy the Facebook video's link from its Share menu.", "Open Awrlod with Facebook selected and paste the link.", "Choose Search to check whether the video can be processed and view available formats."],
    faqs: [
      { question: "How do I check a Facebook video link?", answer: "Copy the video link, paste it into Awrlod with Facebook selected, and choose Search. Awrlod will report whether the link can currently be processed." },
      { question: "Can I download private Facebook videos?", answer: "Awrlod does not bypass privacy settings, login requirements, or access controls. A link being shareable does not mean you have permission to download its content." },
      { question: "Which Facebook video resolutions are available?", answer: "Available resolutions depend on the source video and what the enabled integration returns. Awrlod does not invent missing resolutions or upscale a file and label it as native quality." },
      { question: "Why can't Awrlod process a Facebook video?", answer: "The video may be private, restricted, removed, unavailable, or unsupported by the enabled integration. Platform recognition alone does not guarantee processing." },
    ],
  },
  "x-video-downloader": {
    id: "x",
    name: "X",
    title: "X (Twitter) Video Downloader",
    description: "Check videos shared on X (formerly Twitter) with Awrlod. Review real format and quality options when a post can be processed.",
    intro: "Check a video post from X, formerly Twitter, with Awrlod. When the post is publicly accessible through an enabled integration, the tool can show the actual media formats returned for that video.",
    answer: "Awrlod checks video posts from X, formerly Twitter, and can display available formats when a post is accessible through an enabled, permitted integration. Paste the post URL and choose Search. Protected posts and inaccessible media cannot be unlocked by Awrlod.",
    linkLabel: "Check an X video link",
    steps: ["Copy the post link from X using the Share option.", "Open Awrlod with X selected and paste the post link.", "Choose Search to check availability and inspect any returned video formats."],
    faqs: [
      { question: "How do I check a video from X (Twitter)?", answer: "Copy the post URL, paste it into Awrlod with X selected, and choose Search. The result depends on whether the post can be accessed by the enabled integration." },
      { question: "Can Awrlod download videos from protected X accounts?", answer: "No. Awrlod does not bypass protected-account settings, authentication, or other access restrictions." },
      { question: "Does Awrlod offer the original X video quality?", answer: "Only formats returned by the source and supported by the integration can be offered. Available quality can vary from one post to another." },
      { question: "Why is a video from X unavailable?", answer: "The post may be protected, deleted, restricted, or inaccessible to the currently enabled integration. Recognizing the post URL does not guarantee that its video can be processed." },
    ],
  },
};

function getSchemaOrigin() {
  const configured = process.env.NEXT_PUBLIC_SITE_URL?.trim();
  if (!configured) return null;
  try {
    const url = new URL(configured);
    if ((url.protocol === "https:" || url.protocol === "http:") && !url.username && !url.password) return url.origin;
  } catch {
    // Do not emit placeholder or malformed canonical URLs in structured data.
  }
  return null;
}

export function PlatformSeoPage({ platform, slug }: { platform: PlatformLanding; slug: string }) {
  const origin = getSchemaOrigin();
  const pageUrl = origin ? origin + "/" + slug : undefined;
  const faqSchema = {
    "@type": "FAQPage",
    ...(pageUrl ? { "@id": pageUrl + "#faq", url: pageUrl } : {}),
    name: platform.title + " FAQ",
    mainEntity: platform.faqs.map((faq) => ({
      "@type": "Question",
      name: faq.question,
      acceptedAnswer: { "@type": "Answer", text: faq.answer },
    })),
  };
  const pageSchema = {
    "@type": "WebPage",
    ...(pageUrl ? { "@id": pageUrl + "#webpage", url: pageUrl } : {}),
    name: platform.title + " | Awrlod",
    description: platform.description,
    inLanguage: "en",
    about: { "@type": "Thing", name: platform.name + " video links" },
    isPartOf: {
      "@type": "WebSite",
      name: "Awrlod",
      ...(origin ? { url: origin } : {}),
    },
  };
  const breadcrumbSchema = origin ? {
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "Home", item: origin + "/" },
      { "@type": "ListItem", position: 2, name: platform.title, item: origin + "/" + slug },
    ],
  } : null;
  const structuredData = {
    "@context": "https://schema.org",
    "@graph": [pageSchema, faqSchema, ...(breadcrumbSchema ? [breadcrumbSchema] : [])],
  };

  return (
    <main className="platform-seo-shell">
      <header className="platform-seo-header">
        <Link className="platform-seo-brand" href="/">◢ awrlod</Link>
        <Link className="platform-seo-back" href="/">All platforms <span aria-hidden="true">↗</span></Link>
      </header>
      <article className="platform-seo-content">
        <nav className="platform-seo-breadcrumb" aria-label="Breadcrumb">
          <Link href="/">Home</Link><span aria-hidden="true">/</span><span aria-current="page">{platform.name} video downloader</span>
        </nav>
        <span className="platform-seo-kicker">AWRLOD · {platform.name.toUpperCase()}</span>
        <h1>{platform.title}</h1>
        <p className="platform-seo-intro">{platform.intro}</p>

        <section className="platform-seo-answer" aria-labelledby="platform-answer-title">
          <h2 id="platform-answer-title">What is {platform.id === "youtube" || platform.id === "tiktok" || platform.id === "facebook" ? "a" : "an"} {platform.name} video downloader?</h2>
          <p>{platform.answer}</p>
        </section>

        <Link className="platform-seo-cta" href={"/?platform=" + platform.id + "#download"}>{platform.linkLabel}<span aria-hidden="true">↗</span></Link>

        <section className="platform-seo-section" aria-labelledby="platform-how-title">
          <h2 id="platform-how-title">How do I check a {platform.name} video?</h2>
          <ol>{platform.steps.map((step, index) => <li key={step}><span>{String(index + 1).padStart(2, "0")}</span><p>{step}</p></li>)}</ol>
        </section>

        <section className="platform-seo-section" aria-labelledby="platform-quality-title">
          <h2 id="platform-quality-title">What video formats and quality can I choose?</h2>
          <p>There is no fixed resolution that applies to every video. If processing is available, Awrlod displays the formats and resolutions returned for that specific link. It does not label an upscaled file as native HD or 4K, and it does not show unavailable formats as download choices.</p>
        </section>

        <section className="platform-seo-section" aria-labelledby="platform-private-title">
          <h2 id="platform-private-title">Can Awrlod process private or restricted videos?</h2>
          <p>No. Awrlod does not bypass sign-in requirements, privacy settings, DRM, paywalls, or platform access controls. Some links may be recognized but not processable. Availability depends on the source, the content, and whether the relevant permitted integration is enabled.</p>
        </section>

        <section className="platform-seo-section platform-seo-faq" aria-labelledby="platform-faq-title">
          <h2 id="platform-faq-title">Frequently asked questions about {platform.name} videos</h2>
          {platform.faqs.map((faq) => <details key={faq.question}><summary>{faq.question}</summary><p>{faq.answer}</p></details>)}
        </section>

        <nav className="platform-seo-related" aria-label="Related video guides">
          <h2>Learn more about video links</h2>
          <div>
            <Link href="/guides/video-formats-and-quality">Video formats and quality explained <span aria-hidden="true">↗</span></Link>
            <Link href="/guides/why-video-links-fail">Why a video link may not work <span aria-hidden="true">↗</span></Link>
            <Link href="/guides/how-video-link-processing-works">How video link processing works <span aria-hidden="true">↗</span></Link>
          </div>
        </nav>
        <nav className="platform-seo-related" aria-label="Other platform downloaders">
          <h2>Compare video link tools for other platforms</h2>
          <div>{Object.entries(platformLandings).filter(([otherSlug]) => otherSlug !== slug).map(([otherSlug, item]) => <Link href={"/" + otherSlug} key={otherSlug}>{item.name} video downloader <span aria-hidden="true">↗</span></Link>)}</div>
        </nav>
        <p className="platform-seo-disclaimer">Only download content you own or have permission to save. Follow the platform&apos;s terms and applicable laws. Platform names are used to identify link sources; Awrlod is not affiliated with or endorsed by these platforms.</p>
      </article>
      <footer className="platform-seo-footer"><span>© {new Date().getFullYear()} Awrlod</span><nav aria-label="Footer"><Link href="/privacy">Privacy</Link><Link href="/terms">Terms</Link><Link href="/support">Support</Link></nav></footer>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(structuredData) }} />
    </main>
  );
}
