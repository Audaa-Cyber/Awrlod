import { NextRequest, NextResponse } from "next/server";
import { geoHeaders } from "@/lib/geo-headers";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const backendOrigin = (process.env.AWRLOD_API_URL || "http://127.0.0.1:8000").trim();
  try {
    await fetch(new URL("/api/v1/metrics/page-view", backendOrigin), {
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
