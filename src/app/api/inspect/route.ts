import { NextRequest, NextResponse } from "next/server";
import { BodyTooLargeError, InvalidJsonBodyError, parseJsonBody } from "@/lib/request-body";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  let body: unknown;
  try {
    body = await parseJsonBody(request);
  } catch (error) {
    if (error instanceof BodyTooLargeError) {
      return NextResponse.json({ detail: "Request body is too large." }, { status: 413 });
    }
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

  try {
    const backendUrl = new URL("/api/v1/inspect", backendOrigin);
    const upstream = await fetch(backendUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: body.url }),
      cache: "no-store",
      signal: AbortSignal.timeout(6000),
    });

    const payload: unknown = await upstream.json().catch(() => ({
      detail: "The Awrlod API returned an invalid response.",
    }));

    return NextResponse.json(payload, {
      status: upstream.status,
      headers: { "Cache-Control": "no-store" },
    });
  } catch (error) {
    console.error(
      "[Awrlod] Backend inspect request failed:",
      error instanceof Error ? error.message : "Unknown connection error",
    );
    return NextResponse.json(
      {
        detail:
          "The Next.js server could not connect to the Awrlod backend. Check AWRLOD_API_URL in .env.local, confirm the backend is listening on port 8000, and restart Next.js.",
      },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }
}
