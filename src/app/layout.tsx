import type { Metadata, Viewport } from "next";
import "./globals.css";
import { AnalyticsPageView } from "@/components/analytics-page-view";

const siteDescription =
  "Check video links from YouTube, TikTok, Instagram, Facebook and X. See real media details and available formats where permitted, with no account or saved download history.";

function getCanonicalSiteUrl(): string | undefined {
  const configured = process.env.NEXT_PUBLIC_SITE_URL?.trim();
  if (!configured) return undefined;

  try {
    const url = new URL(configured);
    if (
      (url.protocol === "https:" || url.protocol === "http:") &&
      !url.username &&
      !url.password
    ) {
      return url.origin;
    }
  } catch {
    // Leave metadata relative until a valid public origin is configured.
  }

  return undefined;
}

const siteUrl = getCanonicalSiteUrl();
const metadataBase = siteUrl ? new URL(siteUrl) : undefined;
const googleVerification = process.env.GOOGLE_SITE_VERIFICATION?.trim();

export const metadata: Metadata = {
  metadataBase,
  title: {
    default: "Awrlod | Online Video Downloader",
    template: "%s | Awrlod",
  },
  description: siteDescription,
  applicationName: "Awrlod",
  category: "technology",
  alternates: { canonical: "/" },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-image-preview": "large",
      "max-snippet": -1,
      "max-video-preview": -1,
    },
  },
  ...(googleVerification
    ? { verification: { google: googleVerification } }
    : {}),
  openGraph: {
    type: "website",
    locale: "en_US",
    siteName: "Awrlod",
    title: "Awrlod | Online Video Downloader",
    description: siteDescription,
    url: "/",
    images: [{ url: "/opengraph-image", width: 1200, height: 630, alt: "Awrlod online video downloader" }],
  },
  twitter: {
    card: "summary_large_image",
    title: "Awrlod | Online Video Downloader",
    description: siteDescription,
    images: ["/twitter-image"],
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#080808",
};

const structuredData = [
  {
    "@context": "https://schema.org",
    "@type": "WebSite",
    name: "Awrlod",
    description: siteDescription,
    url: siteUrl || undefined,
  },
  {
    "@context": "https://schema.org",
    "@type": "WebApplication",
    name: "Awrlod",
    applicationCategory: "MultimediaApplication",
    brand: { "@type": "Brand", name: "Awrlod" },
    operatingSystem: "Any",
    browserRequirements: "Requires a modern browser with JavaScript enabled.",
    description: siteDescription,
    featureList: [
      "Video link recognition for YouTube, TikTok, Instagram, Facebook, and X",
      "Single-link checks and batch submissions of up to eight links",
      "Displays media formats and resolutions returned by an enabled source integration",
      "Temporary media processing without user accounts or a personal download library"
    ],
    codeRepository: "https://github.com/Audaa-Cyber/Awrlod",
    url: siteUrl || undefined,
  },
];

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <AnalyticsPageView />
        {children}
        {structuredData.map((schema) => (
          <script
            key={schema["@type"]}
            type="application/ld+json"
            dangerouslySetInnerHTML={{ __html: JSON.stringify(schema) }}
          />
        ))}
      </body>
    </html>
  );
}
