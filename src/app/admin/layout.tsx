import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Admin Console",
  description: "Private Awrlod administrator workspace.",
  robots: { index: false, follow: false, noarchive: true, nosnippet: true },
};

export default function AdminLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return children;
}
