"use client";

import { useState } from "react";
import { siFacebook, siInstagram, siTiktok, siX, siYoutube } from "simple-icons";
import { ArrowUpRight, Check, Clipboard, ExternalLink, Link2, Menu, Moon, Search, ShieldCheck, Sun, X as CloseIcon } from "lucide-react";

type PlatformId = "youtube" | "tiktok" | "instagram" | "facebook" | "x";
type Theme = "dark" | "light";
type SearchState = "idle" | "invalid" | "checking" | "unavailable" | "error";

const platforms = [
  { id: "youtube", name: "YouTube", host: "youtube.com", icon: siYoutube, color: "#ff0033" },
  { id: "tiktok", name: "TikTok", host: "tiktok.com", icon: siTiktok, color: "#25f4ee" },
  { id: "instagram", name: "Instagram", host: "instagram.com", icon: siInstagram, color: "#e4405f" },
  { id: "facebook", name: "Facebook", host: "facebook.com", icon: siFacebook, color: "#0866ff" },
  { id: "x", name: "X", host: "x.com", icon: siX, color: "currentColor" },
] as const;

function PlatformIcon({ platform }: { platform: (typeof platforms)[number] }) {
  return <svg className="platform-logo" viewBox="0 0 24 24" role="img" aria-label={platform.name} focusable="false" style={{ color: platform.color }}>
    <path fill="currentColor" d={platform.icon.path} />
  </svg>;
}

function BrandMark() {
  return <span className="brand-mark" aria-hidden="true"><span /><span /><span /></span>;
}

export default function Home() {
  const [theme, setTheme] = useState<Theme>("dark");
  const [url, setUrl] = useState("");
  const [result, setResult] = useState<SearchState>("idle");
  const [selected, setSelected] = useState<PlatformId | null>(null);
  const [apiMessage, setApiMessage] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const selectedPlatform = platforms.find((platform) => platform.id === selected);
  const light = theme === "light";

  function resetResult() {
    setResult("idle");
    setSelected(null);
    setApiMessage("");
  }

  async function searchLink() {
    const value = url.trim();
    if (!value) {
      setResult("invalid");
      setSelected(null);
      setApiMessage("Paste a video link before searching.");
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
      const payload = (await response.json()) as { platform?: PlatformId; message?: string; detail?: string };
      if (!response.ok) {
        setResult(response.status === 422 ? "invalid" : "error");
        setApiMessage(payload.detail || "The request could not be completed. Try again.");
        return;
      }
      if (payload.platform && platforms.some((platform) => platform.id === payload.platform)) {
        setSelected(payload.platform);
        setApiMessage(payload.message || "This platform is recognized, but its download integration is not enabled.");
        setResult("unavailable");
        return;
      }
      setResult("error");
      setApiMessage("The API returned an unexpected response.");
    } catch {
      setResult("error");
      setApiMessage("Awrlod’s API could not be reached. Check that the backend is running, then try again.");
    }
  }

  async function pasteLink() {
    try {
      const clipboardText = await navigator.clipboard.readText();
      if (clipboardText) {
        setUrl(clipboardText.trim());
        resetResult();
        document.getElementById("video-url")?.focus();
      }
    } catch {
      setApiMessage("Clipboard access is unavailable. Paste your link directly into the field.");
    }
  }

  return (
    <main className={"site-shell " + (light ? "theme-light" : "theme-dark")}>
      <header className="topbar">
        <a className="brand" href="#top" aria-label="Awrlod home"><BrandMark /><span>awrlod</span></a>
        <nav className={"main-nav " + (menuOpen ? "nav-open" : "")} aria-label="Main navigation">
          <a href="#download" onClick={() => setMenuOpen(false)}>Download</a>
          <a href="#platforms" onClick={() => setMenuOpen(false)}>Platforms</a>
          <a href="#how-it-works" onClick={() => setMenuOpen(false)}>How it works</a>
          <a href="#privacy" onClick={() => setMenuOpen(false)}>Privacy</a>
        </nav>
        <div className="topbar-actions">
          <a className="github-link" href="https://github.com/Audaa-Cyber/Awrlod" target="_blank" rel="noreferrer">GitHub <ArrowUpRight size={14} /></a>
          <button className="theme-toggle" type="button" onClick={() => setTheme(light ? "dark" : "light")} aria-label={light ? "Switch to Dark Technical theme" : "Switch to Raycast-inspired Light theme"} aria-pressed={light}>
            {light ? <Moon size={16} /> : <Sun size={16} />}<span>{light ? "Dark" : "Light"}</span>
          </button>
          <button className="mobile-menu" type="button" onClick={() => setMenuOpen((open) => !open)} aria-label={menuOpen ? "Close navigation" : "Open navigation"} aria-expanded={menuOpen}>
            {menuOpen ? <CloseIcon size={19} /> : <Menu size={19} />}
          </button>
        </div>
      </header>

      <div className="page-content" id="top">
        <section className="hero" id="download" aria-labelledby="hero-title">
          <div className="hero-copy-block">
            <div className="eyebrow"><span className="eyebrow-mark" /> VIDEO DOWNLOADER <span className="eyebrow-divider">/</span> NO ACCOUNT REQUIRED</div>
            <h1 id="hero-title">Your video.<br /><span>Your choice.</span></h1>
            <p className="hero-description">One link to check what’s available. Choose a real format and keep moving. No account. No saved download history.</p>
          </div>

          <section className="download-tool" aria-label="Video link search">
            <div className="tool-heading">
              <div><span className="field-label">VIDEO URL</span><p>Paste a public link from one of the platforms below.</p></div>
              <span className="privacy-indicator"><ShieldCheck size={14} /> Private by default</span>
            </div>
            <form className={"url-form " + (result === "invalid" ? "form-invalid" : "")} onSubmit={(event) => { event.preventDefault(); void searchLink(); }}>
              <Link2 className="url-leading-icon" size={18} aria-hidden="true" />
              <input id="video-url" type="url" inputMode="url" autoComplete="url" spellCheck={false} placeholder="https://www.youtube.com/watch?v=..." value={url}
                onChange={(event) => { setUrl(event.target.value); resetResult(); }}
                aria-invalid={result === "invalid"} aria-describedby="search-feedback" />
              {url ? (
                <button className="paste-button" type="button" onClick={() => { setUrl(""); resetResult(); }} aria-label="Clear link"><CloseIcon size={16} /></button>
              ) : (
                <button className="paste-button" type="button" onClick={() => void pasteLink()}><Clipboard size={14} /><span>Paste</span></button>
              )}
              <button className="search-button" type="submit" disabled={result === "checking"}>{result === "checking" ? "Checking" : "Search"}<Search size={16} /></button>
            </form>
            <div className="feedback-row" id="search-feedback" role="status" aria-live="polite">
              {result === "idle" && <span>Only download content you own or have permission to use.</span>}
              {result === "checking" && <span className="feedback-progress"><span className="progress-dot" /> Checking the link with Awrlod’s API…</span>}
              {(result === "invalid" || result === "error") && <span className="feedback-error">{apiMessage}</span>}
              {result === "unavailable" && selectedPlatform && (
                <div className="availability-message">
                  <PlatformIcon platform={selectedPlatform} />
                  <div><strong>{selectedPlatform.name} link recognized</strong><span>{apiMessage}</span></div>
                  <span className="status-tag">Not enabled</span>
                </div>
              )}
            </div>
          </section>
        </section>

        <section className="platform-section" id="platforms" aria-labelledby="platform-title">
          <div className="section-topline">
            <div><span className="section-index">01 / PLATFORMS</span><h2 id="platform-title">One place for your links.</h2></div>
            <p>Recognition is implemented. Download integrations remain disabled until a permitted access method is verified.</p>
          </div>
          <div className="platform-grid">
            {platforms.map((platform, index) => (
              <div className="platform-item" key={platform.id}>
                <span className="platform-number">0{index + 1}</span>
                <PlatformIcon platform={platform} />
                <span className="platform-name">{platform.name}</span>
                <span className="platform-status">Not enabled</span>
              </div>
            ))}
          </div>
        </section>

        <section className="workflow-section" id="how-it-works" aria-labelledby="workflow-title">
          <div className="section-topline workflow-heading">
            <div><span className="section-index">02 / THE FLOW</span><h2 id="workflow-title">Nothing extra in the way.</h2></div>
            <p>Three clear steps. No account, feed, or unnecessary metadata.</p>
          </div>
          <div className="workflow-steps">
            <article className="workflow-step"><span className="step-index">01</span><div><h3>Paste a link</h3><p>Start with a public video URL from a recognized platform.</p></div></article>
            <article className="workflow-step"><span className="step-index">02</span><div><h3>Check availability</h3><p>See the title, thumbnail, duration, and formats when a permitted integration is available.</p></div></article>
            <article className="workflow-step"><span className="step-index">03</span><div><h3>Choose your format</h3><p>Select an actual available format and receive a temporary download.</p></div></article>
          </div>
        </section>

        <section className="privacy-section" id="privacy" aria-labelledby="privacy-title">
          <div className="privacy-heading"><span className="section-index">03 / PRIVACY</span><h2 id="privacy-title">Useful, not nosy.</h2></div>
          <p className="privacy-description">Awrlod is designed without accounts or a permanent media library. Processing is temporary, and download history is not saved.</p>
          <ul className="privacy-list">
            <li><Check size={15} /> No sign-up or profiles</li>
            <li><Check size={15} /> No persistent download history</li>
            <li><Check size={15} /> Temporary media processing</li>
          </ul>
        </section>

        <footer className="footer">
          <a className="brand footer-brand" href="#top" aria-label="Awrlod home"><BrandMark /><span>awrlod</span></a>
          <span className="footer-note">A simpler way to handle video links.</span>
          <div className="footer-links"><a href="#privacy">Privacy</a><a href="https://github.com/Audaa-Cyber/Awrlod" target="_blank" rel="noreferrer">Source <ExternalLink size={12} /></a></div>
          <span className="copyright">© {new Date().getFullYear()} Awrlod</span>
        </footer>
      </div>
    </main>
  );
}
