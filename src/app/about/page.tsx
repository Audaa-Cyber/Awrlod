import type { Metadata } from "next";
import Link from "next/link";
import { LegalPage } from "@/components/legal-page";

export const metadata: Metadata = {
  title: "About Awrlod",
  description: "Learn how Awrlod checks video links, displays available media formats, and keeps the experience account-free.",
  alternates: { canonical: "/about" },
};

export default function AboutPage() {
  return <LegalPage eyebrow="ABOUT" title="Less friction. Clear choices." intro="Awrlod is a straightforward video-link tool built around a simple idea: show people what is actually available, without asking them to create an account.">
    <h2>What we focus on</h2>
    <ul><li><strong>No account required.</strong> The product is designed without profiles or a personal download library.</li><li><strong>Honest quality options.</strong> Available formats should reflect what the source actually provides.</li><li><strong>Temporary processing.</strong> Media is processed for the requested job, not collected into a permanent library.</li><li><strong>Responsible use.</strong> People should only download content they own or have permission to save.</li></ul>
    <h2>Supported video platforms</h2><p>Awrlod recognizes links from YouTube, TikTok, Instagram, Facebook, and X. Recognition does not guarantee that a permitted download integration is enabled.</p>
    <p><Link href="/#download">Check a video link →</Link></p>
  </LegalPage>;
}
