import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(
  _request: NextRequest,
  context: { params: Promise<{ token: string }> },
) {
  const { token } = await context.params;
  if (!/^[0-9a-f-]{36}\.\d+\.[a-f0-9]{64}$/.test(token)) {
    return NextResponse.json({ detail: "Download link is invalid or expired." }, { status: 404 });
  }
  const backendOrigin = (process.env.AWRLOD_API_URL || "http://127.0.0.1:8000").trim();
  try {
    const target = new URL(`/api/v1/downloads/${token}`, backendOrigin);
    const upstream = await fetch(target, { cache: "no-store", signal: AbortSignal.timeout(60 * 60 * 1000) });
    if (!upstream.ok || !upstream.body) {
      return NextResponse.json({ detail: "Download link is invalid or the file has expired." }, { status: upstream.status || 404, headers: { "Cache-Control": "no-store" } });
    }
    const headers = new Headers({
      "Cache-Control": "no-store, private",
      "X-Content-Type-Options": "nosniff",
      "Referrer-Policy": "no-referrer",
      "X-Accel-Buffering": "no",
    });
    for (const name of ["content-type", "content-length", "content-disposition"]) {
      const value = upstream.headers.get(name);
      if (value) headers.set(name, value);
    }
    return new NextResponse(upstream.body, { status: 200, headers });
  } catch {
    return NextResponse.json({ detail: "Download delivery is temporarily unavailable." }, { status: 503, headers: { "Cache-Control": "no-store" } });
  }
}