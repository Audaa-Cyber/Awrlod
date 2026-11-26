import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { PlatformSeoPage, platformLandings } from "@/components/platform-seo-page";

export const dynamicParams = false;

export function generateStaticParams() {
  return Object.keys(platformLandings).map((slug) => ({ slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const platform = platformLandings[slug];
  if (!platform) return {};

  const canonical = "/" + slug;
  return {
    title: platform.title,
    description: platform.description,
    alternates: { canonical },
    openGraph: {
      type: "website",
      title: platform.title + " | Awrlod",
      description: platform.description,
      url: canonical,
      siteName: "Awrlod",
      images: [{ url: "/opengraph-image", width: 1200, height: 630, alt: platform.title }],
    },
    twitter: {
      card: "summary_large_image",
      title: platform.title + " | Awrlod",
      description: platform.description,
      images: ["/twitter-image"],
    },
  };
}

export default async function PlatformLandingRoute({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const platform = platformLandings[slug];
  if (!platform) notFound();
  return <PlatformSeoPage platform={platform} slug={slug} />;
}
