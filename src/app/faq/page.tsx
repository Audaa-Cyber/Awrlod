import type { Metadata } from "next";
import { LegalPage } from "@/components/legal-page";

export const metadata: Metadata = {
  title: "Video Downloader FAQ",
  description: "Answers about how Awrlod checks video links, available formats, privacy, platform limitations, and responsible use.",
  alternates: { canonical: "/faq" },
};

const questions = [
  { q: "What is Awrlod?", a: "Awrlod is a web tool for checking video links from YouTube, TikTok, Instagram, Facebook, and X. It shows whether a permitted integration is available and, when supported, the media formats provided by the source." },
  { q: "How do I use Awrlod?", a: "Paste a video link, select its platform, and choose Search. If the platform integration can process the link, Awrlod displays the available media details and formats. Choose an available format to start a download." },
  { q: "Which platforms does Awrlod support?", a: "Awrlod recognizes links from YouTube, TikTok, Instagram, Facebook, and X. Recognition is not a promise that downloading is enabled. Availability depends on the platform integration and the specific video." },
  { q: "Can I choose video quality?", a: "When a permitted download is available, Awrlod lists the formats and resolutions reported by the source. It does not promise a resolution that the source does not provide or label an upscaled file as native quality." },
  { q: "Do I need an account?", a: "No. Awrlod is designed to work without account registration, user profiles, or a personal download history." },
  { q: "Does Awrlod store my downloaded videos?", a: "Awrlod uses temporary media processing. Temporary files are intended to be deleted after delivery or when the associated job expires. Operational job records may remain until their configured expiry and cleanup." },
  { q: "Why might a video link fail?", a: "A link may fail if it is incomplete, private, restricted, removed, unsupported by an enabled integration, or temporarily unavailable from its source. Platform recognition alone does not guarantee processing." },
  { q: "Can I download any public video?", a: "No. Only download content you own or have permission to save. Public accessibility does not automatically grant copyright, reuse, or distribution rights. You must also follow platform terms and applicable law." },
];

const faqSchema = {
  "@context": "https://schema.org",
  "@type": "FAQPage",
  mainEntity: questions.map(({ q, a }) => ({
    "@type": "Question",
    name: q,
    acceptedAnswer: { "@type": "Answer", text: a },
  })),
};

export default function FaqPage() {
  return (
    <>
      <LegalPage eyebrow="HELP / FAQ" title="Awrlod questions, answered." intro="Awrlod is a video-link checker and downloader for supported sources. These answers explain how it works, what it can process, and the limits you should know about.">
        {questions.map(({ q, a }) => <section key={q}><h2>{q}</h2><p>{a}</p></section>)}
      </LegalPage>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(faqSchema) }} />
    </>
  );
}
