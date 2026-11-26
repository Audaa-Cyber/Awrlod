import { ImageResponse } from "next/og";

export const runtime = "edge";
export const alt = "Awrlod online video downloader";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "72px",
          background: "#080808",
          color: "#ffffff",
          fontFamily: "Arial, sans-serif",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "18px", fontSize: 34, fontWeight: 700, letterSpacing: "-1px" }}>
          <div style={{ width: 42, height: 42, background: "#ffffff", color: "#080808", display: "flex", alignItems: "center", justifyContent: "center", borderRadius: 12, fontSize: 27 }}>▶</div>
          awrlod
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div style={{ fontSize: 76, lineHeight: 1.04, fontWeight: 700, letterSpacing: "-4px" }}>Download videos.</div>
          <div style={{ fontSize: 32, color: "#b8b8b8" }}>Clear choices. No account. No clutter.</div>
        </div>
        <div style={{ display: "flex", gap: 20, fontSize: 22, color: "#a5a5a5" }}>YouTube · TikTok · Instagram · Facebook · X</div>
      </div>
    ),
    size,
  );
}
