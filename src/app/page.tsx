"use client";

import { useState } from "react";
import { siFacebook, siInstagram, siTiktok, siX, siYoutube } from "simple-icons";
import { Check, ChevronDown, Clipboard, Link2, LockKeyhole, Menu, Moon, Search, Sun, Zap, X as CloseIcon } from "lucide-react";

type PlatformId = "youtube" | "tiktok" | "instagram" | "facebook" | "x";
type Theme = "dark" | "light";
type SearchState = "idle" | "invalid" | "checking" | "unavailable" | "error";
const platforms = [
  { id: "youtube", name: "YouTube", icon: siYoutube, color: "#ff0033" },
  { id: "tiktok", name: "TikTok", icon: siTiktok, color: "#111111" },
  { id: "instagram", name: "Instagram", icon: siInstagram, color: "#e4405f" },
  { id: "facebook", name: "Facebook", icon: siFacebook, color: "#0866ff" },
  { id: "x", name: "X", icon: siX, color: "currentColor" },
] as const;

function PlatformIcon({ platform }: { platform: (typeof platforms)[number] }) {
  return <svg className="platform-logo" viewBox="0 0 24 24" role="img" aria-label={platform.name} focusable="false" style={{ color: platform.color }}><path fill="currentColor" d={platform.icon.path} /></svg>;
}
function BrandMark() {
  return <span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 20 20"><path d="M5 3.5 16 10 5 16.5V3.5Z" fill="currentColor" /></svg></span>;
}

export default function Home() {
  const [theme, setTheme] = useState<Theme>("dark");
  const [url, setUrl] = useState("");
  const [platform, setPlatform] = useState<PlatformId>("youtube");
  const [platformMenuOpen, setPlatformMenuOpen] = useState(false);
  const [result, setResult] = useState<SearchState>("idle");
  const [detected, setDetected] = useState<PlatformId | null>(null);
  const [apiMessage, setApiMessage] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const light = theme === "light";
  const detectedPlatform = platforms.find((item) => item.id === detected);
  const selectedPlatform = platforms.find((item) => item.id === platform)!;

  function resetResult() { setResult("idle"); setDetected(null); setApiMessage(""); }
  async function searchLink() {
    const value = url.trim();
    if (!value) { setResult("invalid"); setApiMessage("Paste a video link before searching."); return; }
    setResult("checking"); setDetected(null); setApiMessage("");
    try {
      const response = await fetch("/api/inspect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: value }) });
      const payload = (await response.json()) as { platform?: PlatformId; message?: string; detail?: string };
      if (!response.ok) { setResult(response.status === 422 ? "invalid" : "error"); setApiMessage(payload.detail || "The request could not be completed. Try again."); return; }
      if (payload.platform && platforms.some((item) => item.id === payload.platform)) {
        setDetected(payload.platform);
        if (payload.platform !== platform) {
          setResult("invalid");
          setApiMessage("This link belongs to " + platforms.find((item) => item.id === payload.platform)?.name + ". Change the platform selector and search again.");
        } else {
          setResult("unavailable");
          setApiMessage(payload.message || "This platform is recognized, but its download integration is not enabled yet.");
        }
        return;
      }
      setResult("error"); setApiMessage("The API returned an unexpected response.");
    } catch {
      setResult("error"); setApiMessage("Awrlod’s API could not be reached. Check that the backend is running, then try again.");
    }
  }
  async function pasteLink() {
    try {
      const value = await navigator.clipboard.readText();
      if (value) { setUrl(value.trim()); resetResult(); document.getElementById("video-url")?.focus(); }
    } catch { setApiMessage("Clipboard access is unavailable. Paste your link directly into the field."); }
  }

  return (
    <main className={"site-shell " + (light ? "theme-light" : "theme-dark")}>
      <header className="topbar">
        <a className="brand" href="#top" aria-label="Awrlod home"><BrandMark /><span>awrlod</span></a>
        <nav className={"main-nav " + (menuOpen ? "nav-open" : "")} aria-label="Main navigation">
          <a href="#download" onClick={() => setMenuOpen(false)}>Download</a>
          <a href="#platforms" onClick={() => setMenuOpen(false)}>Supported Platforms</a>
          <a href="#faq" onClick={() => setMenuOpen(false)}>FAQ</a>
        </nav>
        <div className="topbar-actions">
          <button className="theme-toggle" type="button" onClick={() => setTheme(light ? "dark" : "light")} aria-label={light ? "Switch to dark theme" : "Switch to light theme"} aria-pressed={light}>
            {light ? <Moon size={17} /> : <Sun size={17} />}<span className="theme-label">{light ? "Dark" : "Light"}</span>
          </button>
          <button className="mobile-menu" type="button" onClick={() => setMenuOpen((open) => !open)} aria-label={menuOpen ? "Close navigation" : "Open navigation"} aria-expanded={menuOpen}>{menuOpen ? <CloseIcon size={19} /> : <Menu size={19} />}</button>
        </div>
      </header>

      <div className="page-content" id="top">
        <section className="hero" id="download" aria-labelledby="hero-title">
          <div className="hero-copy-block">
            <h1 id="hero-title">Download Videos<br /><span>in Seconds.</span></h1>
            <p className="hero-description">Paste a video link, choose its platform, and check what’s available. </p>
          </div>
          <section className="download-tool" aria-label="Video link checker">
            <form className={"url-form " + (result === "invalid" ? "form-invalid" : "")} onSubmit={(event) => { event.preventDefault(); void searchLink(); }}>
              <Link2 className="url-leading-icon" size={19} aria-hidden="true" />
              <label className="sr-only" htmlFor="video-url">Video link</label>
              <input id="video-url" type="url" inputMode="url" autoComplete="url" spellCheck={false} placeholder="Paste video link here..." value={url} onChange={(event) => { setUrl(event.target.value); resetResult(); }} aria-invalid={result === "invalid"} aria-describedby="search-feedback" />
              <button className="paste-button" type="button" onClick={() => url ? (setUrl(""), resetResult()) : void pasteLink()} aria-label={url ? "Clear link" : "Paste from clipboard"}>{url ? <CloseIcon size={16} /> : <Clipboard size={16} />}<span>{url ? "Clear" : "Paste"}</span></button>
              <span className="form-divider" />
              <div className="platform-select-wrap">
                <button
                  className="platform-select-trigger"
                  type="button"
                  aria-label={"Platform: " + selectedPlatform.name}
                  aria-haspopup="listbox"
                  aria-expanded={platformMenuOpen}
                  aria-controls="platform-options"
                  onClick={() => setPlatformMenuOpen((open) => !open)}
                  onKeyDown={(event) => { if (event.key === "Escape") setPlatformMenuOpen(false); }}
                >
                  <PlatformIcon platform={selectedPlatform} />
                  <span>{selectedPlatform.name}</span>
                  <ChevronDown size={14} />
                </button>
                {platformMenuOpen && <div className="platform-options" id="platform-options" role="listbox" aria-label="Choose a platform">
                  {platforms.map((item) => <button
                    className={"platform-option " + (item.id === platform ? "is-selected" : "")}
                    type="button"
                    role="option"
                    aria-selected={item.id === platform}
                    key={item.id}
                    onClick={() => { setPlatform(item.id); setPlatformMenuOpen(false); resetResult(); }}
                  >
                    <PlatformIcon platform={item} />
                    <span>{item.name}</span>
                    {item.id === platform && <Check size={14} />}
                  </button>)}
                </div>}
              </div>
              <button className="search-button" type="submit" disabled={result === "checking"}>{result === "checking" ? "Checking" : "Search"}<Search size={17} /></button>
            </form>
            <div className="feedback-row" id="search-feedback" role="status" aria-live="polite">
              {result === "idle" && <span>By continuing, you confirm you have the right to access this content.</span>}
              {result === "checking" && <span className="feedback-progress"><span className="progress-dot" /> Checking your link…</span>}
              {(result === "invalid" || result === "error") && <span className="feedback-error">{apiMessage}</span>}
              {result === "unavailable" && detectedPlatform && <div className="availability-message"><PlatformIcon platform={detectedPlatform} /><div><strong>{detectedPlatform.name} link recognized</strong><span>{apiMessage}</span></div><span className="status-tag">Coming later</span></div>}
            </div>
          </section>
          <div className="hero-platforms" aria-label="Platforms">
            {platforms.map((item) => <span className="hero-platform" key={item.id}><PlatformIcon platform={item} /><span>{item.name}</span></span>)}
          </div>
        </section>

        <section className="benefits" aria-label="Awrlod benefits">
          <article className="benefit"><Zap size={23} strokeWidth={1.7} /><h2>Quick to use</h2><p>Paste a link and check its availability in a few steps.</p></article>
          <article className="benefit"><Check size={23} strokeWidth={1.7} /><h2>No account</h2><p>No sign-up, profile, or saved download history.</p></article>
          <article className="benefit"><LockKeyhole size={23} strokeWidth={1.7} /><h2>Privacy-minded</h2><p>Designed around temporary processing, not a personal media library.</p></article>
        </section>

        <section className="content-section" id="platforms">
          <div className="section-heading"><div><span className="section-kicker">SUPPORTED PLATFORMS</span><h2>Links from the platforms you use.</h2></div><p></p></div>
          <div className="platform-list">
            {platforms.map((item, index) => <div className="platform-row" key={item.id}><span className="row-index">0{index + 1}</span><PlatformIcon platform={item} /><strong>{item.name}</strong><span className="platform-note">Link recognition available</span><span className="availability">Download integration not enabled</span></div>)}
          </div>
          <p className="fine-print"></p>
        </section>

        <section className="content-section" id="how-it-works">
          <div className="section-heading"><div><span className="section-kicker">HOW IT WORKS</span><h2>Three steps. That’s it.</h2></div><p></p></div>
          <div className="steps-grid">
            <article className="step"><span className="step-number">01</span><div><h3>Copy your video link</h3><p>Copy the URL from the video page or the platform’s share option.</p></div></article>
            <article className="step"><span className="step-number">02</span><div><h3>Choose the platform</h3><p>Select YouTube, TikTok, Instagram, Facebook, or X, then search the link.</p></div></article>
            <article className="step"><span className="step-number">03</span><div><h3>Check available options</h3><p>When a permitted integration is active, Awrlod can show real metadata and available formats before delivery.</p></div></article>
          </div>
        </section>

        <section className="content-section" id="formats">
          <div className="section-heading"><div><span className="section-kicker">FORMATS & QUALITY</span><h2>Choose from what’s really there.</h2></div><p></p></div>
          <div className="format-grid">
            <article className="format-item"><span className="format-label">VIDEO QUALITY</span><h3>Available resolutions</h3><p>Options should reflect the actual streams returned by the source. If a resolution is unavailable, it should not appear in the list.</p></article>
            <article className="format-item"><span className="format-label">FILE FORMAT</span><h3>Clear format choices</h3><p>Supported containers and audio options should be shown before you start. No misleading labels or artificial upscaling claims.</p></article>
            <article className="format-item"><span className="format-label">MEDIA PROCESSING</span><h3>Keep the original quality</h3><p>Where permitted, separate audio and video streams can be combined without unnecessary re-encoding.</p></article>
          </div>
        </section>

        <section className="privacy-band" id="privacy">
          <div className="privacy-title"><span className="section-kicker">BUILT WITH PRIVACY IN MIND</span><h2>Your links aren’t a library.</h2></div>
          <p></p>
          <ul><li><Check size={15} /> No sign-up or profile</li><li><Check size={15} /> No persistent download history</li></ul>
        </section>

        <section className="content-section faq-section" id="faq">
          <div className="section-heading"><div><span className="section-kicker">FREQUENTLY ASKED QUESTIONS</span><h2>Good to know.</h2></div><p></p></div>
          <div className="faq-list">
            <details><summary>What is Awrlod?</summary><p>Awrlod is a web-based video link tool. It is designed to recognize supported video URLs and, when permitted integrations are available, present real media details and download options.</p></details>
            <details><summary>How do I use Awrlod to check a video link?</summary><p>Paste the video URL, choose the platform that hosts it, and select Search. Awrlod checks whether the link belongs to a recognized source. Download options will appear only when that source has an active, permitted integration.</p></details>
            <details><summary>Which platforms does Awrlod support?</summary><p>Awrlod currently recognizes links from YouTube, TikTok, Instagram, Facebook, and X. Recognition does not mean downloads are enabled for every platform.</p></details>
            <details><summary>Can I download videos in HD or 4K?</summary><p>Quality depends on the media actually made available by the source and the permissions for that content. Awrlod should show only available resolutions, not invent higher quality options.</p></details>
            <details><summary>Do I need to create an account?</summary><p>No account or sign-up is part of the product design. There is no personal download library or persistent download history.</p></details>
            <details><summary>Does Awrlod store my videos or links?</summary><p>The product is designed for temporary processing rather than permanent media storage. Temporary files should be removed after delivery or expiry. Do not submit private links or content you do not have permission to use.</p></details>
            <details><summary>Why might a link not be available?</summary><p>A link may be unsupported, private, restricted, unavailable in the source, or served by a platform without an enabled permitted integration. Awrlod should explain these cases instead of promising a download that cannot be provided.</p></details>
            <details><summary>Is it okay to download any video?</summary><p>Only download content you own or have permission to save, and follow the source platform’s terms and applicable law. A public URL does not automatically grant permission to download or reuse its content.</p></details>
          </div>
        </section>

        <footer className="footer">
          <a className="brand footer-brand" href="#top" aria-label="Awrlod home"><BrandMark /><span>awrlod</span></a>
          <span className="footer-note">Simple video links. Clear choices.</span>
          <nav className="footer-links" aria-label="Footer"><a href="#platforms">Platforms</a><a href="#privacy">Privacy</a><a href="#faq">FAQ</a><a href="https://github.com/Audaa-Cyber/Awrlod" target="_blank" rel="noreferrer">GitHub</a></nav>
          <span className="copyright">© {new Date().getFullYear()} Awrlod</span>
        </footer>
      </div>
    </main>
  );
}
