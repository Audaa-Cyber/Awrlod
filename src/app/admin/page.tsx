"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import {
  Activity, BarChart3, Check, ChevronDown,
  CircleHelp, Clock3, Download, Gauge, HardDrive, LayoutDashboard, LockKeyhole,
  LogOut, RefreshCw, Search, ShieldCheck, Wifi, X,
} from "lucide-react";

type Analytics = {
  window_days: number;
  generated_at: string;
  summary: {
    page_views: number;
    searches: number;
    downloads: number;
    download_failures: number;
    success_rate: number;
    average_processing_seconds: number;
    delivered_bytes: number;
    delivered_files: number;
  };
  daily: { date: string; visits: number; searches: number; downloads: number; failures: number }[];
  platforms: { name: string; downloads_and_searches: number }[];
  quality: { name: string; downloads: number }[];
  formats: { name: string; downloads: number }[];
  operations: {
    jobs: { queued: number; processing: number; completed: number; failed: number; expired: number };
    workers_online: number;
    temporary_storage_bytes: number;
    temporary_storage_files: number;
    storage_path_configured: boolean;
    job_database_configured: boolean;
  };
  privacy: { mode: string; event_level_records: boolean; raw_urls_stored_in_analytics: boolean; ip_addresses_stored_in_analytics: boolean };
};

type Section = "overview" | "analytics" | "operations" | "privacy" | "settings";

const nav: { id: Section; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "analytics", label: "Analytics", icon: BarChart3 },
  { id: "operations", label: "Operations", icon: Activity },
  { id: "privacy", label: "Privacy & security", icon: ShieldCheck },
  { id: "settings", label: "Configuration", icon: Gauge },
];

function number(value: number) {
  return new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 }).format(value);
}
function bytes(value: number) {
  if (!value) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.min(Math.floor(Math.log(value) / Math.log(1024)), units.length - 1);
  return (value / Math.pow(1024, i)).toFixed(i > 1 ? 1 : 0) + " " + units[i];
}
function shortDate(value: string) {
  return new Date(value + "T00:00:00Z").toLocaleDateString("en", { month: "short", day: "numeric", timeZone: "UTC" });
}
function LineChart({ data }: { data: Analytics["daily"] }) {
  const width = 720, height = 220, left = 34, right = 12, top = 14, bottom = 28;
  const max = Math.max(1, ...data.flatMap((d) => [d.visits, d.downloads]));
  const x = (i: number) => left + (data.length <= 1 ? 0 : i * (width - left - right) / (data.length - 1));
  const y = (v: number) => height - bottom - (v / max) * (height - top - bottom);
  const path = (key: "visits" | "downloads") => data.map((d, i) => (i ? "L" : "M") + x(i) + " " + y(d[key])).join(" ");
  const labels = [0, Math.floor((data.length - 1) / 2), data.length - 1].filter((v, i, a) => a.indexOf(v) === i);
  return <svg className="admin-line-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Daily page views and downloads">
    {[0, .25, .5, .75, 1].map((v) => <g key={v}><line x1={left} x2={width - right} y1={y(max * v)} y2={y(max * v)} className="chart-grid" /><text x={left - 9} y={y(max * v) + 4} textAnchor="end" className="chart-axis">{Math.round(max * v)}</text></g>)}
    <path d={path("visits")} className="chart-line chart-line-visits" />
    <path d={path("downloads")} className="chart-line chart-line-downloads" />
    {labels.map((i) => <text key={i} x={x(i)} y={height - 5} textAnchor={i === 0 ? "start" : i === data.length - 1 ? "end" : "middle"} className="chart-axis">{shortDate(data[i].date)}</text>)}
  </svg>;
}
function BarChart({ data }: { data: Analytics["daily"] }) {
  const max = Math.max(1, ...data.map((d) => d.downloads));
  const shown = data.filter((_, i) => data.length <= 14 || i % Math.ceil(data.length / 14) === 0 || i === data.length - 1);
  return <div className="admin-bars" role="img" aria-label="Daily successful downloads">
    {shown.map((d) => <div className="admin-bar-item" key={d.date} title={shortDate(d.date) + ": " + d.downloads + " downloads"}>
      <div className="admin-bar-track"><span style={{ height: Math.max(d.downloads ? 4 : 0, d.downloads / max * 100) + "%" }} /></div>
      <span className="admin-bar-label">{shortDate(d.date).split(" ")[1]}</span>
    </div>)}
  </div>;
}
function Donut({ items }: { items: Analytics["platforms"] }) {
  const total = items.reduce((sum, item) => sum + item.downloads_and_searches, 0);
  const colors = ["#f5f5f5", "#9a9a9a", "#696969", "#444", "#242424"];
  let current = 0;
  const gradient = total ? items.map((item, i) => {
    const start = current;
    current += item.downloads_and_searches / total * 100;
    return colors[i % colors.length] + " " + start + "% " + current + "%";
  }).join(", ") : "#292929 0% 100%";
  return <div className="admin-donut-wrap">
    <div className="admin-donut" style={{ background: "conic-gradient(" + gradient + ")" }}>
      <div><strong>{number(total)}</strong><span>events</span></div>
    </div>
    <div className="admin-donut-legend">{items.length ? items.map((item, i) => <div key={item.name}><i style={{ background: colors[i % colors.length] }} /><span>{item.name}</span><strong>{total ? Math.round(item.downloads_and_searches / total * 100) : 0}%</strong></div>) : <p>No platform data yet.</p>}</div>
  </div>;
}

export default function AdminPage() {
  const [authenticated, setAuthenticated] = useState(false);
  const [checking, setChecking] = useState(true);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState("");
  const [busy, setBusy] = useState(false);
  const [section, setSection] = useState<Section>("overview");
  const [days, setDays] = useState(30);
  const [data, setData] = useState<Analytics | null>(null);
  const [error, setError] = useState("");
  const [updatedAt, setUpdatedAt] = useState("");

  const loadData = useCallback(async (windowDays = days) => {
    setError("");
    try {
      const response = await fetch("/api/admin/analytics?days=" + windowDays, { cache: "no-store" });
      if (response.status === 401) { setAuthenticated(false); return; }
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Could not load analytics.");
      setData(payload);
      setUpdatedAt(new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load analytics.");
    }
  }, [days]);

  useEffect(() => {
    let alive = true;
    fetch("/api/admin/session", { cache: "no-store" })
      .then(async (response) => {
        if (!alive) return;
        if (response.ok) {
          setAuthenticated(true);
        }
      })
      .catch(() => undefined)
      .finally(() => { if (alive) setChecking(false); });
    return () => { alive = false; };
  }, []);

  useEffect(() => {
    if (authenticated) void loadData(days);
  }, [authenticated, days, loadData]);

  useEffect(() => {
    if (!authenticated) return;
    const interval = window.setInterval(() => void loadData(days), 30000);
    return () => window.clearInterval(interval);
  }, [authenticated, days, loadData]);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setLoginError("");
    try {
      const response = await fetch("/api/admin/login", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Sign-in failed.");
      setPassword("");
      setAuthenticated(true);
      await loadData(days);
    } catch (e) {
      setLoginError(e instanceof Error ? e.message : "Sign-in failed.");
    } finally { setBusy(false); }
  }

  async function signOut() {
    await fetch("/api/admin/logout", { method: "POST" }).catch(() => undefined);
    setAuthenticated(false); setData(null); setPassword("");
  }

  const summary = data?.summary;
  if (checking) return <main className="admin-auth-screen"><div className="admin-auth-card"><span className="admin-brand-mark">A</span><p>Checking administrator session…</p></div></main>;

  if (!authenticated) return <main className="admin-auth-screen">
    <form className="admin-auth-card" onSubmit={signIn}>
      <span className="admin-brand-mark">A</span>
      <div className="admin-eyebrow">AWRLOD / PRIVATE WORKSPACE</div>
      <h1>Admin sign in</h1>
      <p>This area is restricted to authorized Awrlod administrators.</p>
      <label>Administrator username<input autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} required /></label>
      <label>Password<input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
      {loginError && <div className="admin-login-error" role="alert"><X size={15} />{loginError}</div>}
      <button className="admin-primary-button" type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in securely"}<LockKeyhole size={15} /></button>
      <div className="admin-auth-foot"><ShieldCheck size={14} /> Protected administrator access</div>
    </form>
  </main>;

  return <main className="admin-app">
    <aside className="admin-sidebar">
      <Link className="admin-brand" href="/"><span className="admin-brand-mark">A</span><span>awrlod<small>ADMIN CONSOLE</small></span></Link>
      <div className="admin-sidebar-label">WORKSPACE</div>
      <nav className="admin-side-nav" aria-label="Admin navigation">
        {nav.map(({ id, label, icon: Icon }) => <button key={id} className={section === id ? "active" : ""} onClick={() => setSection(id)}><Icon size={17} strokeWidth={1.8} />{label}{section === id && <span className="admin-nav-active" />}</button>)}
      </nav>
      <div className="admin-sidebar-bottom">
        <div className="admin-secure-status"><span /><div><strong>Private workspace</strong><small>Session protected</small></div></div>
        <button className="admin-signout" onClick={signOut}><LogOut size={16} />Sign out</button>
        <Link href="/" className="admin-back-link">← Back to public website</Link>
      </div>
    </aside>

    <section className="admin-main">
      <header className="admin-topbar">
        <div className="admin-breadcrumb">Awrlod <span>/</span> {nav.find((item) => item.id === section)?.label}</div>
        <div className="admin-top-actions">
          <span className="admin-live-indicator"><i />System overview</span>
          <button className="admin-icon-button" aria-label="Refresh analytics" onClick={() => void loadData(days)}><RefreshCw size={16} /></button>
          <div className="admin-avatar" title="Administrator">AD</div>
        </div>
      </header>

      <div className="admin-content">
        <div className="admin-page-heading">
          <div><div className="admin-eyebrow">CONTROL CENTER / {section.toUpperCase()}</div><h1>{section === "overview" ? "Overview" : nav.find((item) => item.id === section)?.label}</h1><p>{section === "overview" ? "A clear view of product activity and service health." : section === "analytics" ? "Understand usage patterns without tracking individual visitors." : section === "operations" ? "Monitor the download pipeline and temporary resources." : section === "privacy" ? "Verify the privacy boundaries built into Awrlod." : "Review the environment configuration required by the service."}</p></div>
          <div className="admin-heading-actions"><label className="admin-range-label">REPORTING PERIOD<select value={days} onChange={(e) => setDays(Number(e.target.value))}><option value={7}>Last 7 days</option><option value={30}>Last 30 days</option><option value={90}>Last 90 days</option></select><ChevronDown size={14} /></label><button className="admin-refresh-button" onClick={() => void loadData(days)}><RefreshCw size={14} /> Refresh</button></div>
        </div>

        {error && <div className="admin-error-banner" role="alert">{error}</div>}
        {!data && !error && <div className="admin-loading">Loading aggregate analytics…</div>}

        {data && (section === "overview" || section === "analytics") && <>
          <div className="admin-stat-grid">
            <article className="admin-stat-card"><div className="admin-stat-top"><span>Page views</span><Activity size={16} /></div><strong>{number(summary!.page_views)}</strong><small>Recorded page loads</small></article>
            <article className="admin-stat-card"><div className="admin-stat-top"><span>Searches</span><Search size={16} /></div><strong>{number(summary!.searches)}</strong><small>Successful and failed checks</small></article>
            <article className="admin-stat-card"><div className="admin-stat-top"><span>Successful downloads</span><Download size={16} /></div><strong>{number(summary!.downloads)}</strong><small>{number(summary!.download_failures)} terminal processing failures</small></article>
            <article className="admin-stat-card"><div className="admin-stat-top"><span>Processing success rate</span><Gauge size={16} /></div><strong>{summary!.success_rate.toFixed(1)}<em>%</em></strong><small>Completed / all terminal jobs</small></article>
            <article className="admin-stat-card"><div className="admin-stat-top"><span>Avg. processing time</span><Clock3 size={16} /></div><strong>{summary!.average_processing_seconds.toFixed(1)}<em>s</em></strong><small>Across completed and failed jobs</small></article>
            <article className="admin-stat-card"><div className="admin-stat-top"><span>Delivered volume</span><HardDrive size={16} /></div><strong>{bytes(summary!.delivered_bytes)}</strong><small>{number(summary!.delivered_files)} completed file responses</small></article>
          </div>

          <div className="admin-chart-grid">
            <article className="admin-panel admin-panel-wide"><div className="admin-panel-heading"><div><h2>Activity over time</h2><p>Daily page views and completed downloads</p></div><div className="admin-chart-legend"><span><i className="legend-views" />Page views</span><span><i className="legend-downloads" />Downloads</span></div></div><LineChart data={data.daily} /></article>
            <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Platform activity</h2><p>Search and processing events combined</p></div></div><Donut items={data.platforms} /></article>
            <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Downloads by day</h2><p>Successful deliveries</p></div></div><BarChart data={data.daily} /></article>
            <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Selected quality</h2><p>Quality on completed processing jobs</p></div></div>
              <div className="admin-quality-list">{data.quality.length ? data.quality.map((item) => <div className="admin-quality-row" key={item.name}><span>{item.name}</span><div><i style={{ width: (summary!.downloads ? item.downloads / summary!.downloads * 100 : 0) + "%" }} /></div><strong>{number(item.downloads)}</strong></div>) : <p className="admin-empty">No quality data yet.</p>}</div>
            </article>
            <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Prepared formats</h2><p>Observed file extensions for completed single jobs</p></div></div>
              <div className="admin-quality-list">{data.formats.length ? data.formats.map((item) => <div className="admin-quality-row" key={item.name}><span>{item.name}</span><div><i style={{ width: (data.formats.reduce((sum, entry) => sum + entry.downloads, 0) ? item.downloads / data.formats.reduce((sum, entry) => sum + entry.downloads, 0) * 100 : 0) + "%" }} /></div><strong>{number(item.downloads)}</strong></div>) : <p className="admin-empty">No format data yet. Format tracking begins with new successful single downloads.</p>}</div>
            </article>
          </div>
        </>}

        {data && section === "operations" && <div className="admin-operations-grid">
          <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Download queue</h2><p>Current job states from the local job store</p></div><Activity size={17} /></div><div className="admin-operation-stats">{Object.entries(data.operations.jobs).map(([key, value]) => <div key={key}><span>{key}</span><strong>{number(value)}</strong></div>)}</div></article>
          <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Temporary storage</h2><p>Files currently present in the configured media directory</p></div><HardDrive size={17} /></div><div className="admin-storage-value">{bytes(data.operations.temporary_storage_bytes)}</div><p className="admin-muted">{number(data.operations.temporary_storage_files)} temporary files detected</p><div className="admin-config-check"><span className={data.operations.storage_path_configured ? "ok" : "warn"}>{data.operations.storage_path_configured ? "Configured" : "Default path"}</span><span>Storage path</span></div></article>
          <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Service signals</h2><p>Configuration presence, not an external uptime probe</p></div><Wifi size={17} /></div><div className="admin-health-row"><span>Job database</span><strong className={data.operations.job_database_configured ? "health-ok" : "health-warn"}>{data.operations.job_database_configured ? "Configured" : "Using default"}</strong></div><div className="admin-health-row"><span>Aggregate metrics</span><strong className="health-ok">Available</strong></div><div className="admin-health-row"><span>Active workers</span><strong className={data.operations.workers_online > 0 ? "health-ok" : "health-warn"}>{data.operations.workers_online > 0 ? number(data.operations.workers_online) + " online" : "No heartbeat"}</strong></div></article>
          <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Operational notes</h2><p>What this dashboard can and cannot verify</p></div><CircleHelp size={17} /></div><ul className="admin-notes"><li>Queue counts are read from the configured job database.</li><li>Storage is measured by scanning the temporary media directory.</li><li>Worker health requires a heartbeat signal and is not inferred from queue activity.</li><li>Use infrastructure monitoring for CPU, memory, network and uptime.</li></ul></article>
        </div>}

        {data && section === "privacy" && <div className="admin-privacy-grid">
          <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Analytics privacy status</h2><p>Backend aggregate-only storage contract</p></div><ShieldCheck size={18} /></div><div className="admin-privacy-status"><Check size={18} /><div><strong>Aggregate-only analytics</strong><span>Metrics are stored as daily counters, not visitor-level events.</span></div></div>{([
              { label: "Event-level records", present: data.privacy.event_level_records },
              { label: "Raw video URLs in analytics", present: data.privacy.raw_urls_stored_in_analytics },
              { label: "IP addresses in analytics", present: data.privacy.ip_addresses_stored_in_analytics },
            ] as { label: string; present: boolean }[]).map(({ label, present }) => <div className="admin-privacy-row" key={label}><span>{label}</span><strong className={present ? "health-warn" : "health-ok"}>{present ? "Present" : "Not stored"}</strong></div>)}</article>
          <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Data boundaries</h2><p>Keep product insights separate from security processing</p></div></div><ul className="admin-notes"><li>No names, emails, accounts, or advertising profiles are collected by the downloader.</li><li>Submitted URLs and provider video identifiers are not analytics dimensions.</li><li>Temporary job data exists only to process and deliver the requested file, then expires.</li><li>Short-lived quota and security controls are not visitor analytics.</li><li>Page views are page-load counts, not unique people or verified daily visitors.</li></ul></article>
        </div>}

        {data && section === "settings" && <div className="admin-settings-grid">
          <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Administrator access</h2><p>Credentials are supplied through server environment variables.</p></div><LockKeyhole size={18} /></div><div className="admin-setting-row"><span>Admin username</span><strong>Environment configured</strong></div><div className="admin-setting-row"><span>Session signing secret</span><strong>Required · 32+ characters</strong></div><div className="admin-setting-row"><span>Session lifetime</span><strong>8 hours</strong></div></article>
          <article className="admin-panel"><div className="admin-panel-heading"><div><h2>Analytics retention</h2><p>Daily aggregate counters</p></div><BarChart3 size={18} /></div><div className="admin-setting-row"><span>Retention period</span><strong>90 days</strong></div><div className="admin-setting-row"><span>Reporting windows</span><strong>7 / 30 / 90 days</strong></div><div className="admin-setting-row"><span>Storage model</span><strong>SQLite · single node</strong></div></article>
          <article className="admin-panel admin-settings-note"><ShieldCheck size={20} /><div><h2>Configuration is intentionally read-only</h2><p>Secrets and production infrastructure settings should be changed in the deployment environment, not exposed as editable dashboard fields. This prevents credentials from being returned to the browser or accidentally overwritten.</p></div></article>
        </div>}

        <footer className="admin-footer"><span>Awrlod Admin Console · Private operational workspace</span><span>Updated {updatedAt || "—"} · Reporting dates use UTC</span></footer>
      </div>
    </section>
  </main>;
}
