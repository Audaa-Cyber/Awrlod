import type { Metadata, Viewport } from "next";
import "./globals.css";

const siteDescription = "Check video links from YouTube, TikTok, Instagram, Facebook and X with Awrlod. No account or saved download history. See platform availability and real format options where permitted.";

export const metadata: Metadata = {
  title: {
    default: "Awrlod | Video Downloader and Video Link Checker",
    template: "%s | Awrlod",
  },
  description: siteDescription,
  applicationName: "Awrlod",
  keywords: [
    "video downloader", "online video downloader", "video link checker",
    "YouTube video link", "TikTok video link", "Instagram video link",
    "Facebook video link", "X video link", "video formats", "video quality",
    "no account video tool", "privacy conscious video downloader",
  ],
  robots: { index: true, follow: true },
  openGraph: {
    type: "website",
    siteName: "Awrlod",
    title: "Awrlod | Video Downloader and Video Link Checker",
    description: siteDescription,
  },
  twitter: {
    card: "summary",
    title: "Awrlod | Video Downloader and Video Link Checker",
    description: siteDescription,
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#080808",
};

const faqSchema = {
  "@context": "https://schema.org",
  "@type": "FAQPage",
  mainEntity: [
    { "@type": "Question", name: "What is Awrlod?", acceptedAnswer: { "@type": "Answer", text: "Awrlod is a web-based video link tool. It is designed to recognize supported video URLs and, when permitted integrations are available, present real media details and download options." } },
    { "@type": "Question", name: "Which platforms does Awrlod support?", acceptedAnswer: { "@type": "Answer", text: "Awrlod currently recognizes links from YouTube, TikTok, Instagram, Facebook, and X. Recognition does not mean downloads are enabled for every platform." } },
    { "@type": "Question", name: "Do I need to create an account?", acceptedAnswer: { "@type": "Answer", text: "No account or sign-up is part of the product design. There is no personal download library or persistent download history." } },
    { "@type": "Question", name: "Can I download videos in HD or 4K?", acceptedAnswer: { "@type": "Answer", text: "Quality depends on the media actually made available by the source and the permissions for that content. Awrlod should show only available resolutions, not invent higher quality options." } },
  ],
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        {children}
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(faqSchema) }} />
      </body>
    </html>
  );
}
