import { randomBytes } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { BodyTooLargeError, parseJsonBody } from "@/lib/request-body";
import { geoHeaders } from "@/lib/geo-headers";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  let body: unknown;
  try { body = await parseJsonBody(request); }
  catch (error) {
    return NextResponse.json({ detail: error instanceof BodyTooLargeError ? "Request body is too large." : "A valid JSON request body is required." }, { status: error instanceof BodyTooLargeError ? 413 : 400 });
  }
  if (typeof body !== "object" || body === null || !("items" in body) || !Array.isArray(body.items) || body.items.length < 1 || body.items.length > 8) {
    return NextResponse.json({ detail: "Choose between 1 and 8 videos." }, { status: 422 });
  }
  const valid = body.items.every((item) => typeof item === "object" && item !== null && "url" in item && typeof item.url === "string" && item.url.trim().length > 0 && item.url.length <= 2048 && "format_id" in item && typeof item.format_id === "string" && item.format_id.length > 0 && item.format_id.length <= 128);
  if (!valid) return NextResponse.json({ detail: "Every video needs a valid link and selected format." }, { status: 422 });
  const backendOrigin = (process.env.AWRLOD_API_URL || "http://127.0.0.1:8000").trim();
  const existingToken = request.cookies.get("awrlod_client")?.value || "";
  const clientToken = /^[A-Za-z0-9_-]{16,128}$/.test(existingToken) ? existingToken : randomBytes(24).toString("hex");
  const headers: Record<string, string> = { "Content-Type": "application/json", "X-Awrlod-Client-Token": clientToken, ...geoHeaders(request) };
  const clientIp = request.headers.get("x-real-ip");
  if (clientIp && clientIp.length <= 64) headers["X-Real-IP"] = clientIp;
  try {
    const upstream = await fetch(new URL("/api/v1/bulk-downloads", backendOrigin), {
      method: "POST",
      headers,
      body: JSON.stringify(body), cache: "no-store", signal: AbortSignal.timeout(60000),
    });
    const payload: unknown = await upstream.json().catch(() => ({ detail: "The Awrlod API returned an invalid response." }));
    const response = NextResponse.json(payload, { status: upstream.status, headers: { "Cache-Control": "no-store" } });
    response.cookies.set("awrlod_client", clientToken, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "strict", path: "/" });
    return response;
  } catch (error) {
    console.error("[Awrlod] Bulk download request failed:", error instanceof Error ? error.message : "Unknown connection error");
    const response = NextResponse.json({ detail: "The bulk download service is temporarily unavailable." }, { status: 503, headers: { "Cache-Control": "no-store" } });
    response.cookies.set("awrlod_client", clientToken, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "strict", path: "/" });
    return response;
  }
}