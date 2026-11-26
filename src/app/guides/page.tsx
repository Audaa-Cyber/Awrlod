import type { Metadata } from "next";
import Link from "next/link";
import { guides } from "@/components/guide-content";
import { LegalPage } from "@/components/legal-page";

export const metadata: Metadata = {
  title: "Video Downloading Guides",
  description: "Practical guides to video formats, resolution, link troubleshooting, and how video-link processing works.",
  alternates: { canonical: "/guides" },
};

export default function GuidesPage() {
  return (
    <LegalPage eyebrow="RESOURCES / GUIDES" title="Understand video links." intro="Clear, practical explanations of video formats, quality, link availability, and the steps behind video processing.">
      <div className="guide-index-list">
        {guides.map((guide) => (
          <article key={guide.slug}>
            <span>{guide.readingTime}</span>
            <h2><Link href={"/guides/" + guide.slug}>{guide.title} ↗</Link></h2>
            <p>{guide.description}</p>
          </article>
        ))}
      </div>
      <h2>Need help with Awrlod?</h2>
      <p>Read the <Link href="/faq">frequently asked questions</Link> or visit <Link href="/support">help and support</Link>.</p>
    </LegalPage>
  );
}
