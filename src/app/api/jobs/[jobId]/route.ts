import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ jobId: string }> },
) {
  const { jobId } = await context.params;
  if (!/^[0-9a-f-]{36}$/i.test(jobId)) {
    return NextResponse.json({ detail: "Download job not found." }, { status: 404 });
  }
  const clientToken = request.cookies.get("awrlod_client")?.value || "";
  if (!/^[A-Za-z0-9_-]{16,128}$/.test(clientToken)) {
    return NextResponse.json({ detail: "Download job not found." }, { status: 404 });
  }

  const backendOrigin = (process.env.AWRLOD_API_URL || "http://127.0.0.1:8000").trim();
  try {
    const upstream = await fetch(
      new URL(\`/api/v1/jobs/\${encodeURIComponent(jobId)}\`, backendOrigin),
      {
        headers: { "X-Awrlod-Client-Token": clientToken },
        cache: "no-store",
        signal: AbortSignal.timeout(6000),
      },
    );
    const payload: unknown = await upstream.json().catch(() => ({ detail: "The Awrlod API returned an invalid response." }));
    if (upstream.ok && typeof payload === "object" && payload !== null) {
      const data = payload as { download_url?: unknown };
      if (typeof data.download_url === "string") {
        const token = data.download_url.split("/").pop() || "";
        if (/^[0-9a-f-]{36}\.\d+\.[a-f0-9]{64}$/.test(token)) {
          data.download_url = \`/api/deliver/\${token}\`;
        }
      }
    }
    return NextResponse.json(payload, {
      status: upstream.status,
      headers: { "Cache-Control": "no-store" },
    });
  } catch (error) {
    console.error("[Awrlod] Backend job status request failed:", error instanceof Error ? error.message : "Unknown connection error");
    return NextResponse.json(
      { detail: "The Awrlod job service is temporarily unavailable." },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }
}
