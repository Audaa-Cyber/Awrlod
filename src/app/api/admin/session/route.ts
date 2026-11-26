import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  const origin = (process.env.AWRLOD_API_URL || "http://127.0.0.1:8000").trim();
  try {
    const upstream = await fetch(new URL("/api/admin/session", origin), {
      headers: { cookie: request.headers.get("cookie") || "" },
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    const payload = await upstream.json().catch(() => ({ authenticated: false }));
    return NextResponse.json(payload, { status: upstream.status, headers: { "Cache-Control": "no-store" } });
  } catch {
    return NextResponse.json({ detail: "The admin service is temporarily unavailable." }, { status: 503 });
  }
}
