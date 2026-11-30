"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";

export function AnalyticsPageView() {
  const pathname = usePathname();
  useEffect(() => {
    if (!pathname || pathname.startsWith("/admin")) return;
    void fetch("/api/metrics/visit", { method: "POST", cache: "no-store", keepalive: true }).catch(() => undefined);
  }, [pathname]);
  return null;
}
