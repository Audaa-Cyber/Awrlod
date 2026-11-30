import { NextRequest, NextResponse } from "next/server";
import { getBackendUrl } from "@/lib/backend-url";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  const days = request.nextUrl.searchParams.get("days") || "30";
  if (!["7", "30", "90"].includes(days)) {
    return NextResponse.json({ detail: "Choose a 7, 30, or 90 day window." }, { status: 422 });
  }
  try {
    const upstream = await fetch(getBackendUrl("/api/admin/analytics?days=" + days), {
      headers: { cookie: request.headers.get("cookie") || "" },
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    const payload = await upstream.json().catch(() => ({ detail: "The admin service returned an invalid response." }));
    return NextResponse.json(payload, { status: upstream.status, headers: { "Cache-Control": "no-store" } });
  } catch {
    return NextResponse.json({ detail: "The admin service is temporarily unavailable." }, { status: 503 });
  }
}
