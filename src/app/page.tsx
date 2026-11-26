"use client";

import { useState } from "react";
import { ArrowRight, Check, Clipboard, Download, ExternalLink, Link2, LockKeyhole, Menu, Moon, Search, ShieldCheck, Sun, X } from "lucide-react";

type PlatformId = "youtube" | "tiktok" | "instagram" | "facebook" | "x";
type Theme = "dark" | "light";
type SearchState = "idle" | "invalid" | "checking" | "unavailable" | "error";

const platforms: { id: PlatformId; name: string; hosts: string[]; mark: string }[] = [
  { id: "youtube", name: "YouTube", hosts: ["youtube.com", "youtu.be"], mark: "▶" },
  { id: "tiktok", name: "TikTok", hosts: ["tiktok.com", "vm.tiktok.com"], mark: "♪" },
  { id: "instagram", name: "Instagram", hosts: ["instagram.com"], mark: "◎" },
  { id: "facebook", name: "Facebook", hosts: ["facebook.com", "fb.watch"], mark: "f" },
  { id: "x", name: "X", hosts: ["x.com", "twitter.com"], mark: "𝕏" },
];

function BrandMark() {
  return <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>;
}

export default function Home() {
  const [theme, setTheme] = useState<Theme>("dark");
  const [url, setUrl] = useState("");
  const [result, setResult] = useState<SearchState>("idle");
  const [selected, setSelected] = useState<PlatformId | null>(null);
  const [apiMessage, setApiMessage] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const light = theme === "light";
  const selectedName = platforms.find((item) => item.id === selected)?.name;

  async function searchLink() {
    const value = url.trim();
    if (!value) {
      setResult("invalid");
      setSelected(null);
      setApiMessage("");
      return;
    }

    setResult("checking");
    setSelected(null);
    setApiMessage("");

    try {
      const response = await fetch("/api/inspect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: value }),
      });
      const payload = await response.json() as {
        platform?: PlatformId;
        platform_name?: string;
        integration_status?: string;
        message?: string;
        detail?: string;
      };

      if (!response.ok) {
        if (response.status === 422) {
          setResult("invalid");
          setApiMessage(payload.detail || "That link is invalid or unsupported.");
        } else {
          setResult("error");
          setApiMessage(payload.detail || "The request could not be completed. Try again.");
        }
        return;
      }

      if (payload.platform && platforms.some((item) => item.id === payload.platform)) {
        setSelected(payload.platform);
        setApiMessage(payload.message || "This platform is recognized, but its integration is not available yet.");
        setResult("unavailable");
      } else {
        setResult("error");
        setApiMessage("The API returned an unexpected response.");
      }
    } catch {
      setResult("error");
      setApiMessage("Awrlod’s API could not be reached. Make sure the backend is running, then try again.");
    }
  }

  async function pasteLink() {
    try {
      const value = await navigator.clipboard.readText();
      if (value) {
        setUrl(value.trim());
        setResult("idle");
        setSelected(null);
        setApiMessage("");
      }
    } catch { /* Clipboard permission may be unavailable. */ }
  }

  return (
    <main className={"site-shell " + (light ? "theme-light" : "theme-dark")}>
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />

      <header className="topbar">
        <a className="brand" href="#" aria-label="Awrlod home"><BrandMark /><span>awrlod</span></a>
        <nav className={"desktop-nav " + (menuOpen ? "nav-open" : "")} aria-label="Main navigation">
          <a href="#how-it-works" onClick={() => setMenuOpen(false)}>How it works</a>
          <a href="#platforms" onClick={() => setMenuOpen(false)}>Platforms</a>
          <a href="#privacy" onClick={() => setMenuOpen(false)}>Privacy</a>
        </nav>
        <div className="topbar-actions">
          <button className="theme-toggle" type="button" onClick={() => setTheme(light ? "dark" : "light")} aria-label="Toggle color theme">
            {light ? <Moon size={16} /> : <Sun size={16} />}
          </button>
          <a className="github-link" href="https://github.com/Audaa-Cyber/Awrlod" target="_blank" rel="noreferrer">GitHub <ExternalLink size={13} /></a>
          <button className="mobile-menu" type="button" onClick={() => setMenuOpen(!menuOpen)} aria-label="Toggle navigation"><Menu size={19} /></button>
        </div>
      </header>

      <section className="hero">
        <div className="hero-kicker"><span className="live-dot" /> ONE LINK. LESS FRICTION.</div>
        <h1>Videos, without<br /><span>the runaround.</span></h1>
        <p className="hero-copy">Drop a link. See what’s available. Get straight to it.<br className="desktop-break" /> No account, no clutter, no download history.</p>

        <div className="downloader-card">
          <div className="input-label-row"><label htmlFor="video-url">VIDEO LINK</label><span>Paste any supported link</span></div>
          <div className={"url-input-wrap " + (result === "invalid" ? "has-error" : "")}>
            <Link2 className="url-icon" size={18} />
            <input
              id="video-url"
              type="url"
              inputMode="url"
              autoComplete="url"
              spellCheck={false}
              placeholder="https://www.youtube.com/watch?v=..."
              value={url}
              onChange={(event) => { setUrl(event.target.value); setResult("idle"); setSelected(null); setApiMessage(""); }}
              onKeyDown={(event) => { if (event.key === "Enter") void searchLink(); }}
              aria-invalid={result === "invalid"}
              aria-describedby="search-feedback"
            />
            {url ? <button className="clear-input" type="button" onClick={() => { setUrl(""); setResult("idle"); setSelected(null); setApiMessage(""); }} aria-label="Clear URL"><X size={15} /></button> : <button className="paste-button" type="button" onClick={pasteLink}><Clipboard size={14} /> Paste</button>}
            <button className="search-button" type="button" onClick={() => void searchLink()} disabled={result === "checking"}>
              {result === "checking" ? "Checking..." : "Search"} {result === "checking" ? <Search size={15} /> : <ArrowRight size={16} />}
            </button>
          </div>
          <p className={"form-message " + (result === "invalid" || result === "error" ? "error-message" : "")} id="search-feedback" role="status" aria-live="polite">
            {result === "invalid" ? (apiMessage || "That link doesn’t look right. Check the URL and try again.")
              : result === "error" ? apiMessage
              : result === "checking" ? "Checking the link with Awrlod’s API..."
              : "Only download content you own or have permission to use."}
          </p>
          {result === "unavailable" && selectedName && (
            <div className="availability-panel" role="status" aria-live="polite">
              <div className="availability-icon"><Search size={17} /></div>
              <div><strong>{selectedName} link recognized</strong><p>{apiMessage}</p></div>
            </div>
          )}
        </div>

        <div className="platform-line" id="platforms">
          <span className="platform-caption">BUILT AROUND YOUR LINKS</span>
          <div className="platform-list">
            {platforms.map((platform) => (
              <button key={platform.id} type="button" className={"platform-chip " + (selected === platform.id ? "platform-active" : "")} onClick={() => { setUrl("https://" + platform.hosts[0] + "/"); setResult("idle"); setSelected(null); setApiMessage(""); document.getElementById("video-url")?.focus(); }}>
                <span className={"platform-mark mark-" + platform.id}>{platform.mark}</span>{platform.name}
              </button>
            ))}
          </div>
        </div>
      </section>

      <section className="preview-section" aria-label="Illustrative download interface">
        <div className="preview-topline"><span className="preview-label"><i /> THE WORKFLOW</span><span className="preview-note">A little less complicated.</span></div>
        <div className="preview-window">
          <div className="window-bar"><div className="window-controls"><i /><i /><i /></div><div className="window-address"><LockKeyhole size={11} /> awrlod.com</div><div className="window-menu">•••</div></div>
          <div className="window-content">
            <div className="window-heading"><div><span className="window-eyebrow">YOUR DOWNLOAD</span><h2>Everything in its place.</h2></div><span className="secure-tag"><ShieldCheck size={13} /> Private by design</span></div>
            <div className="preview-body">
              <div className="video-placeholder"><div className="placeholder-grid" /><div className="play-button"><Download size={18} /></div><span className="placeholder-caption">VIDEO PREVIEW</span></div>
              <div className="preview-details">
                <div className="skeleton-line skeleton-long" /><div className="skeleton-line skeleton-short" />
                <div className="detail-divider" />
                <div className="format-heading"><span>AVAILABLE FORMATS</span><span>—</span></div>
                <div className="format-placeholder">Quality options appear here <span>⌄</span></div>
                <div className="preview-download"><Download size={14} /> Download when available</div>
                <p className="preview-disclaimer">Illustrative preview. No media is fetched here.</p>
              </div>
            </div>
          </div>
        </div>
        <p className="preview-footnote">Only formats returned by a verified, permitted source will be shown.</p>
      </section>

      <section className="steps-section" id="how-it-works">
        <div className="section-heading"><span className="section-eyebrow">THREE STEPS. THAT’S IT.</span><h2>From link to file.</h2></div>
        <div className="steps-grid">
          <article className="step-card"><span className="step-number">01</span><div className="step-icon"><Link2 size={18} /></div><h3>Drop your link</h3><p>Paste a public video URL. No sign-up or setup required.</p></article>
          <article className="step-card"><span className="step-number">02</span><div className="step-icon"><Search size={18} /></div><h3>Check what’s available</h3><p>See video details and real format options supported by the source.</p></article>
          <article className="step-card"><span className="step-number">03</span><div className="step-icon"><Download size={18} /></div><h3>Take it with you</h3><p>Choose an available format and download content you’re permitted to use.</p></article>
        </div>
      </section>

      <section className="privacy-section" id="privacy">
        <div className="privacy-icon"><ShieldCheck size={21} /></div>
        <div className="privacy-copy"><span className="section-eyebrow">YOUR PRIVACY ISN’T AN AFTERTHOUGHT</span><h2>Useful, not nosy.</h2><p>No accounts. No saved download history. Media is processed temporarily and removed after delivery or expiry.</p></div>
        <div className="privacy-points"><span><Check size={14} /> No sign-up</span><span><Check size={14} /> No download history</span><span><Check size={14} /> Temporary processing</span></div>
      </section>

      <footer className="footer">
        <a className="brand footer-brand" href="#"><BrandMark /><span>awrlod</span></a>
        <span className="footer-note">Made to keep things simple.</span>
        <div className="footer-links"><a href="#privacy">Privacy</a><a href="https://github.com/Audaa-Cyber/Awrlod" target="_blank" rel="noreferrer">GitHub <ExternalLink size={12} /></a></div>
        <span className="copyright">© {new Date().getFullYear()} Awrlod</span>
      </footer>
    </main>
  );
}
