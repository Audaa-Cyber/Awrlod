import { NextRequest, NextResponse } from "next/server";
import { getBackendUrl } from "@/lib/backend-url";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  try {
    const upstream = await fetch(getBackendUrl("/api/admin/logout"), {
      method: "POST",
      headers: { cookie: request.headers.get("cookie") || "" },
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    const payload = await upstream.json().catch(() => ({ success: false }));
    const response = NextResponse.json(payload, { status: upstream.status, headers: { "Cache-Control": "no-store" } });
    const setCookie = upstream.headers.get("set-cookie");
    if (setCookie) response.headers.set("Set-Cookie", process.env.NODE_ENV === "production" && !/;\s*Secure/i.test(setCookie) ? setCookie + "; Secure" : setCookie);
    return response;
  } catch {
    return NextResponse.json({ detail: "The admin service is temporarily unavailable." }, { status: 503 });
  }
}
