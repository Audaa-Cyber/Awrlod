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
    return new NextResponse(null, {
      status: 307,
      headers: {
        Location: target.toString(),
        "Cache-Control": "no-store",
        "Referrer-Policy": "no-referrer",
      },
    });
  } catch {
    return NextResponse.json({ detail: "Download delivery is unavailable." }, { status: 503 });
  }
}
