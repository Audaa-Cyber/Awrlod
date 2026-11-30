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
  const existingToken = request.cookies.get("awrlod_client")?.value || "";
  const clientToken = /^[A-Za-z0-9_-]{16,128}$/.test(existingToken)
    ? existingToken
    : randomBytes(24).toString("hex");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "X-Awrlod-Client-Token": clientToken,
    ...geoHeaders(request),
  };
  // The API trusts this value only when the direct peer is an explicitly
  // configured proxy in AWRLOD_TRUSTED_PROXY_IPS.
  const clientIp = request.headers.get("x-real-ip");
  if (clientIp && clientIp.length <= 64) {
    headers["X-Real-IP"] = clientIp;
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

    const response = NextResponse.json(payload, {
      status: upstream.status,
      headers: responseHeaders,
    });
    response.cookies.set("awrlod_client", clientToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "strict",
      path: "/",
    });
    return response;
  } catch (error) {
    console.error(
      "[Awrlod] Backend search request failed:",
      error instanceof Error ? error.message : "Unknown connection error",
    );
    const response = NextResponse.json(
      { detail: "The Awrlod search service is temporarily unavailable. Try again shortly." },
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
