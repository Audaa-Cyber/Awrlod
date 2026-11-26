import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "A valid JSON request body is required." }, { status: 400 });
  }

  if (
    typeof body !== "object" ||
    body === null ||
    !("url" in body) ||
    typeof body.url !== "string" ||
    body.url.trim().length === 0 ||
    body.url.length > 2048
  ) {
    return NextResponse.json({ detail: "Enter a video URL up to 2,048 characters long." }, { status: 422 });
  }

  const backendOrigin = (process.env.AWRLOD_API_URL || "http://127.0.0.1:8000").trim();
  const clientToken = request.headers.get("x-awrlod-client-token") || "";
  const headers: Record<string, string> = { "Content-Type": "application/json" };

  if (/^[A-Za-z0-9_-]{16,128}$/.test(clientToken)) {
    headers["X-Awrlod-Client-Token"] = clientToken;
  }

  try {
    const backendUrl = new URL("/api/v1/search", backendOrigin);
    const upstream = await fetch(backendUrl, {
      method: "POST",
      headers,
      body: JSON.stringify({ url: body.url }),
      cache: "no-store",
      signal: AbortSignal.timeout(17000),
    });

    const payload: unknown = await upstream.json().catch(() => ({
      detail: "The Awrlod API returned an invalid response.",
    }));
    const responseHeaders = new Headers({ "Cache-Control": "no-store" });
    for (const name of ["x-quota-limit", "x-quota-remaining", "retry-after"]) {
      const value = upstream.headers.get(name);
      if (value) responseHeaders.set(name, value);
    }

    return NextResponse.json(payload, {
      status: upstream.status,
      headers: responseHeaders,
    });
  } catch (error) {
    console.error(
      "[Awrlod] Backend search request failed:",
      error instanceof Error ? error.message : "Unknown connection error",
    );
    return NextResponse.json(
      { detail: "The Awrlod search service is temporarily unavailable. Try again shortly." },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }
}
