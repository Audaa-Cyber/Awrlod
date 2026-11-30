import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { GuideArticle, guides } from "@/components/guide-content";

export const dynamicParams = false;

export function generateStaticParams() {
  return guides.map((guide) => ({ slug: guide.slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const guide = guides.find((item) => item.slug === slug);
  if (!guide) return {};
  const canonical = "/guides/" + guide.slug;
  return {
    title: guide.title,
    description: guide.description,
    alternates: { canonical },
    openGraph: {
      type: "article",
      title: guide.title + " | Awrlod",
      description: guide.description,
      url: canonical,
      siteName: "Awrlod",
      images: [{ url: "/opengraph-image", width: 1200, height: 630, alt: guide.title }]
    },
    twitter: {
      card: "summary_large_image",
      title: guide.title + " | Awrlod",
      description: guide.description,
      images: ["/twitter-image"]
    }
  };
}

export default async function GuideRoute({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const guide = guides.find((item) => item.slug === slug);
  if (!guide) notFound();
  return <GuideArticle guide={guide} />;
}
