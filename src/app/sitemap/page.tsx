import type { Metadata } from "next";
import Link from "next/link";
import { LegalPage } from "@/components/legal-page";

export const metadata: Metadata = {
  title: "Sitemap",
  description: "Browse Awrlod's video downloader, FAQ, product information, support, privacy policy, and terms.",
  alternates: { canonical: "/sitemap" },
};

export default function SitemapPage() {
  return <LegalPage eyebrow="RESOURCES / SITEMAP" title="Find your way around." intro="A quick index of the main Awrlod pages and resources.">
    <h2>Product</h2><ul><li><Link href="/#download">Video downloader</Link></li><li><Link href="/#how-it-works">How it works</Link></li><li><Link href="/#formats">Formats and quality</Link></li><li><Link href="/#faq">Homepage questions</Link></li><li><Link href="/faq">Frequently asked questions</Link></li></ul>
    <h2>Platform video downloaders</h2><ul>
      <li><Link href="/youtube-video-downloader">YouTube video downloader</Link></li>
      <li><Link href="/tiktok-video-downloader">TikTok video downloader</Link></li>
      <li><Link href="/instagram-video-downloader">Instagram video downloader</Link></li>
      <li><Link href="/facebook-video-downloader">Facebook video downloader</Link></li>
      <li><Link href="/x-video-downloader">X video downloader</Link></li>
    </ul>
    <h2>Company and support</h2><ul><li><Link href="/about">About Awrlod</Link></li><li><Link href="/support">Help and support</Link></li></ul>
    <h2>Legal</h2><ul><li><Link href="/privacy">Privacy policy</Link></li><li><Link href="/terms">Terms of service</Link></li></ul>
  </LegalPage>;
}
