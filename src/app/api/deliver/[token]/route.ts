import { NextRequest, NextResponse } from "next/server";
import { getBackendUrl } from "@/lib/backend-url";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(
  _request: NextRequest,
  context: { params: Promise<{ token: string }> },
) {
  const { token } = await context.params;
  if (!/^[0-9a-f-]{36}\.\d+\.[a-f0-9]{64}$/.test(token)) {
    return NextResponse.json(
      { detail: "Download link is invalid or expired." },
      { status: 404, headers: { "Cache-Control": "no-store" } },
    );
  }

  try {
    // Let the browser download directly from the API host. Proxying a large
    // media response through a Vercel function can hit function duration and
    // streaming limits, even though the backend file is ready.
    const target = getBackendUrl(`/api/v1/downloads/${token}`);
    return NextResponse.redirect(target, {
      status: 302,
      headers: {
        "Cache-Control": "no-store, private",
        "Referrer-Policy": "no-referrer",
      },
    });
  } catch {
    return NextResponse.json(
      { detail: "Download delivery is temporarily unavailable." },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }
}
