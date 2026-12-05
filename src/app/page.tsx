"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { siFacebook, siInstagram, siTiktok, siX, siYoutube } from "simple-icons";
import { Check, ChevronDown, Clipboard, Download, Link2, LockKeyhole, Menu, Moon, Search, Sun, Zap, X as CloseIcon } from "lucide-react";
import { parseJobErrorCode, parseResponseError, networkError, timeoutError, detailMessage, type UserError } from "@/lib/errors";

type PlatformId = "youtube" | "tiktok" | "instagram" | "facebook" | "x";
type Theme = "dark" | "light";
type SearchState = "idle" | "invalid" | "checking" | "unavailable" | "error" | "ready";
type SearchFormat = {
  format_id: string;
  container: string;
  video_codec: string | null;
  audio_codec: string | null;
  width: number | null;
  height: number | null;
  bitrate_kbps: number | null;
  file_size_bytes: number | null;
  has_video: boolean;
  has_audio: boolean;
};
type DownloadJobPayload = {
  job_id: string;
  status: "queued" | "processing" | "completed" | "failed" | "expired";
  download_url?: string | null;
  file_name?: string | null;
  file_size_bytes?: number | null;
  error_code?: string | null;
  progress_percent?: number;
  progress_items?: number[];
  detail?: string;
};
type SearchPayload = {
  metadata: {
    platform: PlatformId;
    source_id: string;
    title: string;
    thumbnail_url: string | null;
    duration_seconds: number | null;
    creator_name: string | null;
    thumbnail_width: number | null;
    thumbnail_height: number | null;
  };
  formats: SearchFormat[];
};

type BulkItem = { key: string; url: string; metadata: SearchPayload["metadata"]; formats: SearchFormat[]; selectedFormatId: string | null };

function formatDuration(seconds: number | null): string {
  if (seconds === null) return "Duration unavailable";
  const minutes = Math.floor(seconds / 60);
  const remainder = seconds % 60;
  return minutes + ":" + String(remainder).padStart(2, "0");
}

function formatFileSize(bytes: number | null): string {
  if (bytes === null) return "Size unavailable";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(0) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

function jobErrorForCode(code?: string | null): { message: string; action: string } {
  if (!code) {
    return {
      message: "Something went wrong while processing your download.",
      action: "Please try again.",
    };
  }
  const error = parseJobErrorCode(code);
  return { message: error.message, action: error.action };
}

const platforms = [
  { id: "youtube", name: "YouTube", icon: siYoutube, color: "#ff0033" },
  { id: "tiktok", name: "TikTok", icon: siTiktok, color: "currentColor" },
  { id: "instagram", name: "Instagram", icon: siInstagram, color: "#e4405f" },
  { id: "facebook", name: "Facebook", icon: siFacebook, color: "#0866ff" },
  { id: "x", name: "X", icon: siX, color: "currentColor" },
] as const;

function PlatformIcon({ platform }: { platform: (typeof platforms)[number] }) {
  const path = platform.icon.path;
  return (
    <svg className={"platform-logo platform-logo-" + platform.id} viewBox="0 0 24 24" role="img" aria-label={platform.name} focusable="false" xmlns="http://www.w3.org/2000/svg" style={{ color: platform.color }}>
      {platform.id === "tiktok" && <>
        <path d={path} fill="#25F4EE" transform="translate(-0.65 0.25)" aria-hidden="true" />
        <path d={path} fill="#FE2C55" transform="translate(0.65 -0.25)" aria-hidden="true" />
      </>}
      <path fill="currentColor" d={path} />
    </svg>
  );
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
  const [searchData, setSearchData] = useState<SearchPayload | null>(null);
  const [selectedFormatId, setSelectedFormatId] = useState<string | null>(null);
  const [downloadJob, setDownloadJob] = useState<DownloadJobPayload | null>(null);
  const [downloadError, setDownloadError] = useState("");
  const autoDownloadedJob = useRef<string | null>(null);
  const [bulkMode, setBulkMode] = useState(false);
  const [bulkInput, setBulkInput] = useState("");
  const [bulkItems, setBulkItems] = useState<BulkItem[]>([]);
  const [bulkSearching, setBulkSearching] = useState(false);
  const [bulkError, setBulkError] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const light = theme === "light";
  const detectedPlatform = platforms.find((item) => item.id === detected);
  const selectedPlatform = platforms.find((item) => item.id === platform)!;
  const downloadJobActive = !!downloadJob && (downloadJob.status === "queued" || downloadJob.status === "processing");
  const bulkJobActive = downloadJobActive;

  useEffect(() => {
    const requestedPlatform = new URLSearchParams(window.location.search).get("platform");
    if (requestedPlatform && platforms.some((item) => item.id === requestedPlatform)) {
      setPlatform(requestedPlatform as PlatformId);
    }
  }, []);

  function resetResult() {
    setResult("idle"); setDetected(null); setApiMessage(""); setSearchData(null);
    setSelectedFormatId(null); setDownloadJob(null); setDownloadError("");
  }

  useEffect(() => {
    if (!downloadJob || downloadJob.status !== "completed" || !downloadJob.download_url || autoDownloadedJob.current === downloadJob.job_id) return;
    autoDownloadedJob.current = downloadJob.job_id;
    const anchor = document.createElement("a");
    anchor.href = downloadJob.download_url;
    anchor.download = downloadJob.file_name || "video";
    anchor.rel = "noreferrer";
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
  }, [downloadJob]);

  const activeJobId = downloadJob?.job_id;
  const activeJobStatus = downloadJob?.status;
  const [retryCount, setRetryCount] = useState(0);
  useEffect(() => {
    if (!activeJobId || activeJobStatus === "completed" || activeJobStatus === "failed" || activeJobStatus === "expired") return;
    let active = true;
    let consecutiveErrors = 0;
    const poll = async () => {
      if (!active) return;
      try {
        const response = await fetch("/api/jobs/" + encodeURIComponent(activeJobId), { cache: "no-store" });
        const payload = (await response.json()) as DownloadJobPayload;
        if (!response.ok) {
          consecutiveErrors += 1;
          if (active) {
            const parsed = await parseResponseError(response).catch(() => null);
            setDownloadError(parsed?.userError.message || "Could not check download progress.");
          }
          if (consecutiveErrors >= 8) {
            if (active) setDownloadError("Could not reach the download service. Search again to create a new download.");
            return;
          }
          return;
        }
        consecutiveErrors = 0;
        if (active) { setDownloadJob(payload); setDownloadError(""); setRetryCount(0); }
      } catch {
        consecutiveErrors += 1;
        if (active) {
          const userError = networkError();
          setDownloadError(userError.message);
        }
        if (consecutiveErrors >= 8) {
          if (active) setDownloadError("Could not reach the download service. Search again to create a new download.");
          return;
        }
      }
    };
    void poll();
    const timer = window.setInterval(() => void poll(), 2000);
    return () => { active = false; window.clearInterval(timer); };
  }, [activeJobId, activeJobStatus, retryCount]);
  async function searchLink() {
    const value = url.trim();
    if (!value) { setResult("invalid"); setApiMessage("Paste a media link before searching."); return; }
    setResult("checking"); setDetected(null); setApiMessage("");
    try {
      const response = await fetch("/api/inspect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: value }) });
      const payload = (await response.json()) as {
        platform?: PlatformId;
        platform_name?: string;
        integration_status?: string;
        message?: string;
        detail?: string;
      };
      if (!response.ok) {
        setResult(response.status === 422 ? "invalid" : "error");
        setApiMessage(detailMessage(payload.detail) || "The request could not be completed. Try again.");
        return;
      }
      if (payload.platform && platforms.some((item) => item.id === payload.platform)) {
        setDetected(payload.platform);
        if (payload.platform !== platform) {
          setResult("invalid");
          setApiMessage("This link belongs to " + platforms.find((item) => item.id === payload.platform)?.name + ". Change the platform selector and search again.");
          return;
        }
        if (payload.integration_status !== "available") {
          setResult("unavailable");
          setApiMessage(payload.message || "This platform's permitted integration is not enabled yet.");
          return;
        }

        const searchResponse = await fetch("/api/search", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ url: value }),
        });
        const searchPayload = (await searchResponse.json()) as SearchPayload & { detail?: string };
        if (!searchResponse.ok) {
          setResult(searchResponse.status === 503 ? "unavailable" : "error");
          setApiMessage(detailMessage(searchPayload.detail) || "Video details could not be retrieved.");
          return;
        }
        setSearchData(searchPayload);
        setSelectedFormatId(searchPayload.formats[0]?.format_id || null);
        setDownloadJob(null);
        setDownloadError("");
        setResult("ready");
        return;
      }
      setResult("error"); setApiMessage("The API returned an unexpected response.");
    } catch {
      const userError = networkError();
      setResult("error");
      setApiMessage(userError.message);
    }
  }
  async function startDownload() {
    if (!selectedFormatId || !searchData) {
      setDownloadError("Choose an available format first.");
      return;
    }
    setDownloadError("");
    setDownloadJob(null);
    try {
      const response = await fetch("/api/downloads", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url.trim(), format_id: selectedFormatId }),
      });
      const payload = (await response.json()) as DownloadJobPayload;
      if (!response.ok) {
        setDownloadError(detailMessage(payload.detail) || "Could not create the download job.");
        return;
      }
      setDownloadJob(payload);
    } catch {
      const userError = networkError();
      setDownloadError(userError.message);
    }
  }

  async function searchBulkLinks() {
    const links = [...new Set(bulkInput.split(/\r?\n/).map((item) => item.trim()).filter(Boolean))];
    if (links.length < 1 || links.length > 8) { setBulkError("Add between 1 and 8 media links, one per line."); return; }
    setBulkSearching(true); setBulkError(""); setBulkItems([]); setDownloadJob(null);
    try {
      const results = await Promise.all(links.map(async (link, index): Promise<BulkItem> => {
        const inspectResponse = await fetch("/api/inspect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: link }) });
        const inspected = await inspectResponse.json() as { platform?: PlatformId; integration_status?: string; detail?: unknown; message?: string };
        if (!inspectResponse.ok || !inspected.platform) throw new Error(detailMessage(inspected.detail) || "One of the links is not supported.");
        if (inspected.integration_status !== "available") throw new Error(inspected.message || "A selected platform does not currently have an enabled download integration.");
        const searchResponse = await fetch("/api/search", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: link }) });
        const searched = await searchResponse.json() as SearchPayload & { detail?: unknown };
        if (!searchResponse.ok) throw new Error(detailMessage(searched.detail) || "Could not retrieve one video's details.");
        if (!searched.formats.length) throw new Error("One video has no available download formats.");
        return { key: String(index) + "-" + link, url: link, metadata: searched.metadata, formats: searched.formats, selectedFormatId: searched.formats[0].format_id };
      }));
      setBulkItems(results);
    } catch (error) { setBulkError(error instanceof Error ? error.message : "Could not inspect all links. Please try again."); }
    finally { setBulkSearching(false); }
  }

  async function startBulkDownload() {
    if (!bulkItems.length || bulkItems.some((item) => !item.selectedFormatId)) { setBulkError("Choose a download option for every item first."); return; }
    setBulkError(""); setDownloadJob(null);
    try {
      const response = await fetch("/api/bulk-downloads", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ items: bulkItems.map((item) => ({ url: item.url, format_id: item.selectedFormatId })) }) });
      const payload = await response.json() as DownloadJobPayload;
      if (!response.ok) { setBulkError(detailMessage(payload.detail) || "Could not create the bulk download."); return; }
      setDownloadJob(payload);
    } catch {
      const userError = networkError();
      setBulkError(userError.message);
    }
  }
  async function pasteLink() {
    try {
      const value = await navigator.clipboard.readText();
      if (value) { setUrl(value.trim()); resetResult(); document.getElementById("video-url")?.focus(); }
    } catch { setApiMessage("Clipboard access is unavailable. Paste your link directly into the field."); }
  }

  const downloadJobFailed = downloadJob?.status === "failed" && downloadJob.error_code
    ? jobErrorForCode(downloadJob.error_code)
    : null;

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
            <h1 id="hero-title">Download Media<br /><span>in Seconds.</span></h1>
            <p className="hero-description">Paste a link or add up to eight media posts. Choose an available download for each one.</p>
          </div>
          <section className="download-tool" aria-label="Media link downloader">
            <div className="download-mode-switch"><button type="button" className={!bulkMode ? "is-active" : ""} disabled={downloadJobActive} onClick={() => { setBulkMode(false); setBulkError(""); }}>Single link</button><button type="button" className={bulkMode ? "is-active" : ""} disabled={downloadJobActive} onClick={() => { setBulkMode(true); setBulkError(""); }}>Bulk</button></div>
            {!bulkMode && <form className={"url-form " + (result === "invalid" ? "form-invalid" : "")} onSubmit={(event) => { event.preventDefault(); void searchLink(); }}>
              <Link2 className="url-leading-icon" size={19} aria-hidden="true" />
              <label className="sr-only" htmlFor="video-url">Video link</label>
              <input id="video-url" type="url" disabled={downloadJobActive} inputMode="url" autoComplete="url" spellCheck={false} placeholder="Paste video or photo post link here..." value={url} onChange={(event) => { setUrl(event.target.value); resetResult(); }} aria-invalid={result === "invalid"} aria-describedby="search-feedback" />
              <button className="paste-button" type="button" disabled={downloadJobActive} onClick={() => url ? (setUrl(""), resetResult()) : void pasteLink()} aria-label={url ? "Clear link" : "Paste from clipboard"}>{url ? <CloseIcon size={16} /> : <Clipboard size={16} />}<span>{url ? "Clear" : "Paste"}</span></button>
              <span className="form-divider" />
              <div className="platform-select-wrap">
                <button
                  className="platform-select-trigger"
                  type="button"
                  disabled={downloadJobActive}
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
              <button className="search-button" type="submit" disabled={result === "checking" || downloadJobActive}>{result === "checking" ? "Checking" : "Search"}<Search size={17} /></button>
            </form>}
            {bulkMode && <div className="bulk-tool">
              <label htmlFor="bulk-video-links">Video links <span>One link per line · maximum 8</span></label>
              <textarea id="bulk-video-links" value={bulkInput} disabled={bulkJobActive} onChange={(event) => setBulkInput(event.target.value)} placeholder="Paste media links here, one per line..." rows={5} />
              <button className="search-button bulk-search-button" type="button" onClick={() => void searchBulkLinks()} disabled={bulkSearching || bulkJobActive}>{bulkSearching ? "Checking videos…" : "Find videos"}<Search size={17} /></button>
              {bulkError && <p className="bulk-error" role="alert">{bulkError}</p>}
              {bulkItems.length > 0 && <div className="bulk-item-list">
                {bulkItems.map((item, index) => <article className="bulk-item-card" key={item.key}>
                  {item.metadata.thumbnail_url && <>
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={item.metadata.thumbnail_url} alt="" referrerPolicy="no-referrer" style={{ aspectRatio: item.metadata.thumbnail_width && item.metadata.thumbnail_height ? `${item.metadata.thumbnail_width} / ${item.metadata.thumbnail_height}` : "16 / 9" }} />
                  </>}
                  <div className="bulk-item-details">
                    <div className="bulk-item-heading"><strong>{item.metadata.title}</strong><button type="button" onClick={() => setBulkItems((current) => current.filter((entry) => entry.key !== item.key))} disabled={bulkJobActive}>Remove</button></div>
                    <span>{platforms.find((entry) => entry.id === item.metadata.platform)?.name || item.metadata.platform} · {formatDuration(item.metadata.duration_seconds)}</span>
                    {downloadJob && (downloadJob.status === "queued" || downloadJob.status === "processing") && <small className="bulk-item-progress">Processing{(downloadJob.progress_items?.[index] || 0) > 0 ? " · " + downloadJob.progress_items?.[index] + "%" : ""}</small>}
                    <label htmlFor={"bulk-format-" + index}>Download option</label>
                    <select id={"bulk-format-" + index} value={item.selectedFormatId || ""} disabled={bulkJobActive} onChange={(event) => setBulkItems((current) => current.map((entry) => entry.key === item.key ? { ...entry, selectedFormatId: event.target.value } : entry))}>
                      {item.formats.map((format) => <option key={format.format_id} value={format.format_id}>{!format.has_video && !format.has_audio ? "Photos" : format.has_video && format.height ? format.height + "p" : format.has_video ? "Video" : "Audio"} · {format.container.toUpperCase()} · {!format.has_video && !format.has_audio ? "Image collection" : format.has_audio ? "Audio included" : "Video only"} · {formatFileSize(format.file_size_bytes)}</option>)}
                    </select>
                  </div>
                </article>)}
                <button className="download-action-button bulk-download-button" type="button" onClick={() => void startBulkDownload()} disabled={!!downloadJob && downloadJob.status !== "failed" && downloadJob.status !== "expired"}>Download all as ZIP <Download size={15} /></button>
              </div>}
              {downloadJob && bulkItems.length > 0 && <div className="download-job-status" role="status" aria-live="polite">
                {(downloadJob.status === "queued" || downloadJob.status === "processing") && "Processing"}
                {downloadJob.status === "completed" && "Your ZIP download is starting."}
                {downloadJob.status === "failed" && downloadJobFailed && <span>{downloadJobFailed.message} {downloadJobFailed.action}</span>}
              </div>}
            </div>}
            {!bulkMode && <div className="feedback-row" id="search-feedback" role="status" aria-live="polite">
              {result === "idle" && <span>By continuing, you confirm you have the right to access this content.</span>}
              {result === "checking" && <span className="feedback-progress"><span className="progress-dot" /> Checking your link…</span>}
              {(result === "invalid" || result === "error") && <span className="feedback-error">{apiMessage}</span>}
              {result === "unavailable" && detectedPlatform && <div className="availability-message"><PlatformIcon platform={detectedPlatform} /><div><strong>{detectedPlatform.name} link recognized</strong><span>{apiMessage}</span></div><span className="status-tag">Coming later</span></div>}
              {result === "ready" && searchData && <div className="search-result-card">
                {searchData.metadata.thumbnail_url && <>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img className="search-result-thumb" src={searchData.metadata.thumbnail_url} alt="" referrerPolicy="no-referrer" style={{ aspectRatio: searchData.metadata.thumbnail_width && searchData.metadata.thumbnail_height ? `${searchData.metadata.thumbnail_width} / ${searchData.metadata.thumbnail_height}` : "16 / 9" }} />
                </>}
                <div className="search-result-details">
                  <strong>{searchData.metadata.title}</strong>
                  <span>{searchData.metadata.creator_name || "Creator unavailable"} · {formatDuration(searchData.metadata.duration_seconds)}</span>
                  <div className="search-format-list">
                    {searchData.formats.map((item) => <button
                      className={"search-format-item search-format-button " + (selectedFormatId === item.format_id ? "is-selected" : "")}
                      type="button"
                      key={item.format_id}
                      onClick={() => { setSelectedFormatId(item.format_id); setDownloadError(""); }}
                      aria-pressed={selectedFormatId === item.format_id}
                    >
                      <strong>{!item.has_video && !item.has_audio ? "Photos" : item.has_video && item.height ? item.height + "p" : item.has_video ? "Video" : "Audio"}</strong>
                      <span>{item.container.toUpperCase()} · {!item.has_video && !item.has_audio ? "Image collection" : item.has_audio ? "Audio included" : "Video only"} · {formatFileSize(item.file_size_bytes)}</span>
                    </button>)}
                    {searchData.formats.length === 0 && <span>No formats are currently available from this source.</span>}
                  </div>
                  <button className="download-action-button" type="button" onClick={() => void startDownload()} disabled={!selectedFormatId || (!!downloadJob && downloadJob.status !== "failed" && downloadJob.status !== "expired")}>Download selected format <Download size={15} /></button>
                  {downloadJob && <div className="download-job-status-wrap" role="status" aria-live="polite">
                    <div className="download-job-status">
                      {downloadJob.status === "queued" && "Waiting for a download worker…"}
                      {downloadJob.status === "processing" && (typeof downloadJob.progress_percent === "number" && downloadJob.progress_percent > 0 ? "Downloading · " + downloadJob.progress_percent + "%" : "Connecting to source and preparing download…")}
                      {downloadJob.status === "completed" && "Your download is starting."}
                      {downloadJob.status === "failed" && downloadJobFailed && <span>{downloadJobFailed.message} {downloadJobFailed.action}</span>}
                      {downloadJob.status === "expired" && "This download job has expired. Search again to create a new one."}
                    </div>
                    {(downloadJob.status === "queued" || downloadJob.status === "processing") && <div className={"download-progress-track " + (((downloadJob.progress_percent || 0) <= 0) ? "is-indeterminate" : "")} role="progressbar" aria-label="Download progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={downloadJob.progress_percent || 0}>
                      <span style={{ width: (downloadJob.progress_percent || 0) + "%" }} />
                    </div>}
                  </div>}
                  {downloadError && <span className="search-result-note">{downloadError}</span>}
                </div>
              </div>}
            </div>}
          </section>
          <div className="hero-platforms" aria-label="Supported platforms">
            <div className="hero-platform-track">
              {platforms.map((item) => <span className="hero-platform" key={item.id} title={item.name} aria-label={item.name}>
                <PlatformIcon platform={item} />
              </span>)}
            </div>
          </div>
        </section>

        <section className="benefits" aria-label="Awrlod benefits">
          <article className="benefit"><Zap size={23} strokeWidth={1.7} /><h2>Easy to use</h2><p>Check a video or photo post in just a few steps.</p></article>
          <article className="benefit"><Check size={23} strokeWidth={1.7} /><h2>No account</h2><p>No sign-up, profile, or saved download history.</p></article>
          <article className="benefit"><LockKeyhole size={23} strokeWidth={1.7} /><h2>Privacy-minded</h2><p>Designed around temporary processing, not a personal media library.</p></article>
        </section>

        <section className="content-section" id="how-it-works">
          <div className="section-heading"><div><span className="section-kicker">HOW IT WORKS</span><h2>Three steps. That’s it.</h2></div><p></p></div>
          <div className="steps-grid">
            <article className="step"><span className="step-number">01</span><div><h3>Copy a media link</h3><p>Copy the video’s link using the platform’s Share option.</p></div></article>
            <article className="step"><span className="step-number">02</span><div><h3>Select its platform</h3><p>Choose the platform the video comes from, then select Search.</p></div></article>
            <article className="step"><span className="step-number">03</span><div><h3>See whether it’s available</h3><p>Choose an available quality and download. Add up to eight links to receive one ZIP file.</p></div></article>
          </div>
        </section>

        <section className="content-section" id="formats">
          <div className="section-heading"><div><span className="section-kicker">FORMATS & QUALITY</span><h2>Choose from what’s really there.</h2></div><p></p></div>
          <div className="format-grid">
            <article className="format-item"><span className="format-label">VIDEO QUALITY</span><h3>Videos and photo posts</h3><p>Choose a video resolution or download a photo post as an image collection.</p></article>
            <article className="format-item"><span className="format-label">FILE FORMAT</span><h3>Clear format choices</h3><p>Videos keep their available formats. Photo posts are delivered together in a ZIP archive.</p></article>
            <article className="format-item"><span className="format-label">MEDIA PROCESSING</span><h3>Keep the original quality</h3><p>When a source provides separate audio and video, Awrlod can combine them while preserving the available quality.</p></article>
          </div>
        </section>

        <section className="privacy-band" id="privacy">
          <div className="privacy-title"><span className="section-kicker">BUILT WITH PRIVACY IN MIND</span><h2>Your links aren’t a library.</h2></div>
          <p>You can check links without creating an account. Awrlod is designed not to keep a personal library of your activity.</p>
          <ul><li><Check size={15} /> No sign-up or profile</li><li><Check size={15} /> No persistent download history</li></ul>
        </section>

        <section className="content-section faq-section" id="faq">
          <div className="section-heading"><div><span className="section-kicker">FREQUENTLY ASKED QUESTIONS</span><h2>Good to know.</h2></div><p></p></div>
          <div className="faq-list">
            <details><summary>What is Awrlod?</summary><p>Awrlod is a simple media link tool. Paste a link to check its source and whether downloading is currently available.</p></details>
            <details><summary>How do I use Awrlod?</summary><p>Copy a video or photo post link, paste it into the box, choose the platform and select Search. If downloading is supported for that post, the available options will appear here.</p></details>
            <details><summary>Can I download videos right now?</summary><p>Downloading is available only for platforms explicitly enabled by the deployment. When a source is enabled, Awrlod shows the formats it actually provides.</p></details>
            <details><summary>Which platforms can I use?</summary><p>Awrlod currently recognizes links from YouTube, TikTok, Instagram, Facebook and X. Link recognition does not mean that video downloads are available for that platform.</p></details>
            <details><summary>Can I choose the video quality?</summary><p>When downloads become available, you’ll be able to choose from the qualities actually provided for that video. If 1080p or 4K isn&apos;t available, it won&apos;t be offered.</p></details>
            <details><summary>Do I need to create an account?</summary><p>No. You can use Awrlod without signing up or creating a profile.</p></details>
            <details><summary>Where will my video be saved?</summary><p>Completed downloads start automatically and are saved using your browser’s normal download settings. Bulk downloads arrive as one ZIP file.</p></details>
            <details><summary>Why isn&apos;t my link working?</summary><p>Check that the link is complete and that the video is publicly accessible. Some links may be private, restricted, removed or from a source Awrlod cannot currently process.</p></details>
            <details><summary>Is Awrlod free?</summary><p>Awrlod is currently being developed. We’ll publish clear pricing information if that changes.</p></details>
            <details><summary>Can I download any video I find online?</summary><p>No. Only download videos you own or have permission to save, and follow the platform’s terms and applicable laws. A public link does not automatically give you permission to download or reuse a video.</p></details>
            <details><summary>Does Awrlod keep my downloads?</summary><p>Awrlod is designed without user accounts or a permanent download history. Temporary media files are intended to be deleted after delivery or when the associated job expires.</p></details>
          </div>
        </section>

        <footer className="site-footer">
          <div className="footer-cta">
            <div><span className="footer-heading">READY WHEN YOU ARE</span><h2>Have a media link ready?</h2><p>Check what’s available in a few seconds.</p></div>
            <a className="footer-cta-button" href="#download">Start downloading <span aria-hidden="true">↗</span></a>
          </div>
          <div className="footer-main">
            <div className="footer-identity">
              <a className="brand footer-brand" href="#top" aria-label="Awrlod home"><BrandMark /><span>awrlod</span></a>
              <p>Simple video links. Clear choices.<br />No account. No clutter.</p>
              
            </div>
            <div className="footer-nav-group">
              <span className="footer-heading">EXPLORE</span>
              <nav className="footer-links" aria-label="Explore Awrlod">
                <a href="#download">Video downloader</a>
                <a href="#how-it-works">How it works</a>
                <a href="#formats">Formats &amp; quality</a>
                <a href="#faq">FAQ</a>
                <Link href="/youtube-video-downloader">YouTube downloader</Link>
                <Link href="/tiktok-video-downloader">TikTok downloader</Link>
                <Link href="/instagram-video-downloader">Instagram downloader</Link>
                <Link href="/facebook-video-downloader">Facebook downloader</Link>
                <Link href="/x-video-downloader">X video downloader</Link>
              </nav>
            </div>
            <div className="footer-nav-group">
              <span className="footer-heading">INFO &amp; LEGAL</span>
              <nav className="footer-links" aria-label="Information and legal">
                <Link href="/about">About Awrlod</Link>
                <Link href="/support">Help &amp; support</Link>
                <Link href="/privacy">Privacy policy</Link>
                <Link href="/terms">Terms of service</Link>
                <Link href="/sitemap">Sitemap</Link>
              </nav>
            </div>
          </div>
          <div className="footer-bottom">
            <span>© {new Date().getFullYear()} Awrlod. All rights reserved.</span>
            <span className="footer-disclaimer">Only download content you own or have permission to save.</span>
            <a href="#top" className="back-to-top">Back to top ↑</a>
          </div>
        </footer>
      </div>
    </main>
  );
}
