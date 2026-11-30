import { randomBytes } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { BodyTooLargeError, parseJsonBody } from "@/lib/request-body";
import { geoHeaders } from "@/lib/geo-headers";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  let body: unknown;
  try {
    body = await parseJsonBody(request);
  } catch (error) {
    return NextResponse.json(
      { detail: error instanceof BodyTooLargeError ? "Request body is too large." : "A valid JSON request body is required." },
      { status: error instanceof BodyTooLargeError ? 413 : 400 },
    );
  }

  if (
    typeof body !== "object" || body === null ||
    !("url" in body) || typeof body.url !== "string" ||
    body.url.trim().length === 0 || body.url.length > 2048 ||
    !("format_id" in body) || typeof body.format_id !== "string" ||
    body.format_id.length === 0 || body.format_id.length > 128
  ) {
    return NextResponse.json({ detail: "A valid video URL and format are required." }, { status: 422 });
  }

  const backendOrigin = (process.env.AWRLOD_API_URL || "http://127.0.0.1:8000").trim();
  const existingToken = request.cookies.get("awrlod_client")?.value || "";
  const clientToken = /^[A-Za-z0-9_-]{16,128}$/.test(existingToken)
    ? existingToken
    : randomBytes(24).toString("hex");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "X-Awrlod-Client-Token": clientToken,
    ...geoHeaders(request),
  };
  const clientIp = request.headers.get("x-real-ip");
  if (clientIp && clientIp.length <= 64) headers["X-Real-IP"] = clientIp;

  try {
    const upstream = await fetch(new URL("/api/v1/downloads", backendOrigin), {
      method: "POST",
      headers,
      body: JSON.stringify({ url: body.url, format_id: body.format_id }),
      cache: "no-store",
      signal: AbortSignal.timeout(17000),
    });
    const payload: unknown = await upstream.json().catch(() => ({ detail: "The Awrlod API returned an invalid response." }));
    const response = NextResponse.json(payload, {
      status: upstream.status,
      headers: { "Cache-Control": "no-store" },
    });
    response.cookies.set("awrlod_client", clientToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "strict",
      path: "/",
    });
    return response;
  } catch (error) {
    console.error("[Awrlod] Backend download request failed:", error instanceof Error ? error.message : "Unknown connection error");
    const response = NextResponse.json(
      { detail: "The Awrlod download service is temporarily unavailable." },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
    response.cookies.set("awrlod_client", clientToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "strict",
      path: "/",
    });
    return response;
  }
}
