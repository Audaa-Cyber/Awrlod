import Link from "next/link";

export type PlatformLanding = {
  id: "youtube" | "tiktok" | "instagram" | "facebook" | "x";
  name: string;
  title: string;
  description: string;
  intro: string;
  linkLabel: string;
  steps: string[];
  faqs: { question: string; answer: string }[];
};

export const platformLandings: Record<string, PlatformLanding> = {
  "youtube-video-downloader": {
    id: "youtube",
    name: "YouTube",
    title: "YouTube Video Downloader",
    description: "Check YouTube video links with Awrlod. See whether processing is available and view the formats and resolutions actually offered for a video.",
    intro: "Use Awrlod to check a YouTube video link and see which media formats are available. When the YouTube integration is enabled and the video can be processed, Awrlod displays the actual formats and resolutions returned by the source.",
    linkLabel: "Check a YouTube link",
    steps: ["Copy the YouTube video link from the Share menu.", "Open Awrlod with YouTube already selected and paste the link.", "Select Search to check availability and view the formats returned for that video."],
    faqs: [
      { question: "How do I use the YouTube video downloader?", answer: "Copy a YouTube link, open the Awrlod downloader with YouTube selected, paste the link and choose Search. Available options appear only when the integration can process that video." },
      { question: "Can I download YouTube videos in 1080p or 4K?", answer: "Available resolutions depend on the source video and the formats Awrlod can access. The interface should show only genuine available options, not invented or upscaled resolutions." },
      { question: "Why might a YouTube link not be downloadable?", answer: "A video may be private, restricted, unavailable, or unsupported by the currently enabled integration. Recognizing a YouTube URL does not guarantee that it can be processed." },
    ],
  },
  "tiktok-video-downloader": {
    id: "tiktok",
    name: "TikTok",
    title: "TikTok Video Downloader",
    description: "Check TikTok video links with Awrlod. See whether a video can be processed and review the formats and quality options actually available.",
    intro: "Awrlod lets you check a TikTok video link and inspect the media options returned when processing is available. No quality or format is promised in advance because availability can vary by video and source access.",
    linkLabel: "Check a TikTok link",
    steps: ["Copy the TikTok video's link using Share.", "Open Awrlod with TikTok selected and paste the link.", "Choose Search to check whether the link can be processed and view any available formats."],
    faqs: [
      { question: "How can I check a TikTok video with Awrlod?", answer: "Copy the video's TikTok link, paste it into Awrlod with TikTok selected, and choose Search. If processing is available, the returned media options will be displayed." },
      { question: "Does Awrlod guarantee watermark-free TikTok downloads?", answer: "No. Awrlod does not promise watermark removal or a particular version of a video. It can only show media options genuinely available through its permitted integration." },
      { question: "Why is my TikTok link unavailable?", answer: "The video may be private, removed, region-restricted, or inaccessible to the currently enabled integration. URL recognition alone does not guarantee download availability." },
    ],
  },
  "instagram-video-downloader": {
    id: "instagram",
    name: "Instagram",
    title: "Instagram Video Downloader",
    description: "Check Instagram video and Reel links with Awrlod. Review actual format and quality options when the content can be processed.",
    intro: "Check an Instagram video or Reel link with Awrlod. If the content is accessible through an enabled, permitted integration, the tool can show the media formats and quality options returned for that item.",
    linkLabel: "Check an Instagram link",
    steps: ["Copy the Instagram post or Reel link using Share.", "Open Awrlod with Instagram selected and paste the link.", "Choose Search to check availability and inspect any returned media formats."],
    faqs: [
      { question: "Can I check Instagram Reels with Awrlod?", answer: "You can submit an Instagram Reel link for a check. Whether it can be processed depends on the content's accessibility and the currently enabled integration." },
      { question: "Can Awrlod access private Instagram accounts?", answer: "No. Awrlod does not bypass private-account settings, login requirements, or other access controls. Only submit content you are authorized to access and save." },
      { question: "What quality can I choose?", answer: "Quality options depend on the media returned for that post. Awrlod should display only formats and resolutions that are actually available." },
    ],
  },
  "facebook-video-downloader": {
    id: "facebook",
    name: "Facebook",
    title: "Facebook Video Downloader",
    description: "Check Facebook video links with Awrlod. See whether processing is available and review the actual formats and resolutions returned.",
    intro: "Use Awrlod to check a Facebook video link. When a video is accessible through an enabled integration, the downloader displays the media options that are genuinely available for that source.",
    linkLabel: "Check a Facebook link",
    steps: ["Copy the Facebook video's link from its Share menu.", "Open Awrlod with Facebook selected and paste the link.", "Choose Search to check whether the video can be processed and view available formats."],
    faqs: [
      { question: "How do I check a Facebook video link?", answer: "Copy the video link, paste it into Awrlod with Facebook selected, and choose Search. Awrlod will report whether the link can currently be processed." },
      { question: "Can I download private Facebook videos?", answer: "Awrlod does not bypass privacy settings, login requirements, or access controls. A link being shareable does not mean you have permission to download its content." },
      { question: "Which video resolutions are supported?", answer: "The available resolutions depend on the source video and what the enabled integration returns. Awrlod does not invent missing resolutions." },
    ],
  },
  "x-video-downloader": {
    id: "x",
    name: "X",
    title: "X (Twitter) Video Downloader",
    description: "Check videos shared on X (formerly Twitter) with Awrlod. Review real format and quality options when a post can be processed.",
    intro: "Check a video post from X, formerly Twitter, with Awrlod. When the post is publicly accessible through an enabled integration, the tool can show the actual media formats returned for that video.",
    linkLabel: "Check an X video link",
    steps: ["Copy the post link from X using the Share option.", "Open Awrlod with X selected and paste the post link.", "Choose Search to check availability and inspect any returned video formats."],
    faqs: [
      { question: "How do I check a video from X (Twitter)?", answer: "Copy the post URL, paste it into Awrlod with X selected, and choose Search. The result depends on whether the post can be accessed by the enabled integration." },
      { question: "Can Awrlod process videos from protected X accounts?", answer: "No. Awrlod does not bypass protected-account settings, authentication, or other access restrictions." },
      { question: "Does Awrlod always offer the original video quality?", answer: "Only formats returned by the source and supported by the integration can be offered. Available quality can vary from one post to another." },
    ],
  },
};

export function PlatformSeoPage({ platform }: { platform: PlatformLanding }) {
  const faqSchema = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: platform.faqs.map((faq) => ({
      "@type": "Question",
      name: faq.question,
      acceptedAnswer: { "@type": "Answer", text: faq.answer },
    })),
  };

  return (
    <main className="platform-seo-shell">
      <header className="platform-seo-header">
        <Link className="platform-seo-brand" href="/">◢ awrlod</Link>
        <Link className="platform-seo-back" href="/">All platforms <span aria-hidden="true">↗</span></Link>
      </header>
      <article className="platform-seo-content">
        <nav className="platform-seo-breadcrumb" aria-label="Breadcrumb">
          <Link href="/">Home</Link><span aria-hidden="true">/</span><span>{platform.name} video downloader</span>
        </nav>
        <span className="platform-seo-kicker">AWRLOD · {platform.name.toUpperCase()}</span>
        <h1>{platform.title}</h1>
        <p className="platform-seo-intro">{platform.intro}</p>
        <Link className="platform-seo-cta" href={"/?platform=" + platform.id + "#download"}>{platform.linkLabel}<span aria-hidden="true">↗</span></Link>

        <section className="platform-seo-section">
          <h2>How to check a {platform.name} video</h2>
          <ol>{platform.steps.map((step, index) => <li key={step}><span>{String(index + 1).padStart(2, "0")}</span><p>{step}</p></li>)}</ol>
        </section>

        <section className="platform-seo-section">
          <h2>Formats and video quality</h2>
          <p>There is no fixed resolution that applies to every video. If processing is available, Awrlod displays the formats and resolutions returned for that specific link. It does not label an upscaled file as native HD or 4K, and it does not show unavailable formats as download choices.</p>
        </section>

        <section className="platform-seo-section">
          <h2>Private, restricted, and unavailable videos</h2>
          <p>Awrlod does not bypass sign-in requirements, privacy settings, DRM, paywalls, or platform access controls. Some links may be recognized but not processable. Availability depends on the source, the content, and whether the relevant permitted integration is enabled.</p>
        </section>

        <section className="platform-seo-section platform-seo-faq">
          <h2>Frequently asked questions</h2>
          {platform.faqs.map((faq) => <details key={faq.question}><summary>{faq.question}</summary><p>{faq.answer}</p></details>)}
        </section>

        <section className="platform-seo-related">
          <h2>Video downloaders for other platforms</h2>
          <div>{Object.entries(platformLandings).filter(([slug]) => slug !== platform.id + "-video-downloader").map(([slug, item]) => <Link href={"/" + slug} key={slug}>{item.name} video downloader <span aria-hidden="true">↗</span></Link>)}</div>
        </section>
        <p className="platform-seo-disclaimer">Only download content you own or have permission to save. Follow the platform's terms and applicable laws. Platform names are used to identify link sources; Awrlod is not affiliated with or endorsed by these platforms.</p>
      </article>
      <footer className="platform-seo-footer"><span>© {new Date().getFullYear()} Awrlod</span><nav><Link href="/privacy">Privacy</Link><Link href="/terms">Terms</Link><Link href="/support">Support</Link></nav></footer>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(faqSchema) }} />
    </main>
  );
}
