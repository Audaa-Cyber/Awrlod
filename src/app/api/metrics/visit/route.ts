import { NextRequest, NextResponse } from "next/server";
import { getBackendUrl } from "@/lib/backend-url";
import { geoHeaders } from "@/lib/geo-headers";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  try {
    await fetch(getBackendUrl("/api/v1/metrics/page-view"), {
      method: "POST",
      headers: geoHeaders(request),
      cache: "no-store",
      signal: AbortSignal.timeout(2000),
    });
  } catch {
    // Aggregate analytics are best-effort and must not affect the page experience.
  }
  return new NextResponse(null, { status: 204, headers: { "Cache-Control": "no-store" } });
}
