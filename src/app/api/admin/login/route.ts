import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

function apiUrl(path: string) {
  const origin = (process.env.AWRLOD_API_URL || "http://127.0.0.1:8000").trim();
  return new URL(path, origin);
}

async function proxy(request: NextRequest, path: string, method: "GET" | "POST") {
  try {
    const headers = new Headers({ "Cache-Control": "no-store" });
    const cookie = request.headers.get("cookie");
    if (cookie) headers.set("cookie", cookie);
    let body: string | undefined;
    if (method === "POST") {
      headers.set("Content-Type", "application/json");
      body = await request.text();
      if (body.length > 2048) {
        return NextResponse.json({ detail: "Sign-in request is too large." }, { status: 413 });
      }
    }
    const upstream = await fetch(apiUrl(path), {
      method, headers, body, cache: "no-store", signal: AbortSignal.timeout(8000),
    });
    const payload = await upstream.json().catch(() => ({ detail: "The admin service returned an invalid response." }));
    const response = NextResponse.json(payload, { status: upstream.status, headers: { "Cache-Control": "no-store" } });
    const setCookie = upstream.headers.get("set-cookie");
    if (setCookie) {
      const secureCookie = process.env.NODE_ENV === "production" && !/;\s*Secure/i.test(setCookie)
        ? setCookie + "; Secure"
        : setCookie;
      response.headers.set("Set-Cookie", secureCookie);
    }
    return response;
  } catch {
    return NextResponse.json({ detail: "The admin service is temporarily unavailable." }, { status: 503, headers: { "Cache-Control": "no-store" } });
  }
}

export async function POST(request: NextRequest) {
  return proxy(request, "/api/admin/login", "POST");
}
