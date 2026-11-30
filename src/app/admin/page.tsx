"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { detailMessage } from "@/lib/errors";
import {
  Activity, BarChart3, Check, ChevronDown,
  CircleHelp, Clock3, Download, Gauge, Globe, HardDrive, LayoutDashboard, LockKeyhole,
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
  geography?: {
    countries_reached: number;
    cities_reached: number;
    total_visitors: number;
    top_country: { code: string; visitors: number; downloads: number; searches: number };
    top_city: { city: string; country: string; visitors: number; downloads: number; searches: number };
    countries: { code: string; visitors: number; downloads: number; searches: number }[];
    cities: { country: string; city: string; visitors: number; downloads: number; searches: number }[];
  };
};

type Section = "overview" | "analytics" | "operations" | "privacy" | "settings" | "geography";

const nav: { id: Section; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "analytics", label: "Analytics", icon: BarChart3 },
  { id: "geography", label: "Geography", icon: Globe },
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

/* ---------- Geographic Analytics Components ---------- */

type GeoCountry = { code: string; visitors: number; downloads: number; searches: number };
type GeoCity = { country: string; city: string; visitors: number; downloads: number; searches: number };

function GeoKPICard({ label, value, sub, delta }: { label: string; value: number | string; sub: string; delta: number }) {
  const up = delta > 0;
  return (
    <article className="admin-metric-card">
      <div className="admin-metric-header">
        <span className="admin-metric-label">{label}</span>
        <span className={`admin-delta ${up ? "up" : "neutral"}`}>{delta > 0 ? "+" + delta.toFixed(1) + "%" : delta.toFixed(1) + "%"}</span>
      </div>
      <div className="admin-metric-value">{typeof value === "number" ? number(value) : value}</div>
      <div className="admin-metric-sub">{sub}</div>
    </article>
  );
}

/* Equirectangular projection: the 1000×500 viewBox maps lon [-180,180] and lat [90,-90] exactly,
   so country centroids line up with the landmass outlines below. */
const mapX = (lon: number) => ((lon + 180) * 1000) / 360;
const mapY = (lat: number) => ((90 - lat) * 500) / 180;

/* Coarse continent silhouettes ([lon, lat] rings) — deliberately simplified, no external assets. */
const LAND_MASSES: [number, number][][] = [
  // North America + Central America
  [[-168,65],[-166,68],[-156,71],[-140,70],[-128,70],[-115,69],[-100,69],[-88,72],[-80,73],[-70,68],[-62,60],[-56,52],[-64,46],[-70,43],[-74,39],[-76,35],[-81,25],[-84,30],[-90,29],[-97,26],[-95,18],[-90,14],[-84,10],[-78,8],[-83,15],[-92,18],[-99,20],[-105,22],[-112,26],[-118,31],[-124,40],[-124,48],[-132,55],[-145,60],[-158,58],[-166,62]],
  // Greenland
  [[-45,60],[-30,66],[-22,70],[-20,76],[-28,82],[-40,84],[-55,82],[-62,76],[-58,68],[-50,62]],
  // South America
  [[-81,8],[-75,11],[-66,11],[-60,8],[-52,4],[-44,-2],[-35,-6],[-38,-14],[-48,-25],[-56,-34],[-62,-40],[-66,-46],[-69,-53],[-74,-52],[-73,-44],[-71,-34],[-70,-24],[-76,-14],[-80,-4],[-81,8]],
  // Africa
  [[-17,15],[-16,22],[-10,30],[-2,35],[10,37],[20,32],[32,31],[35,28],[43,12],[51,12],[41,-1],[40,-15],[35,-24],[27,-34],[18,-35],[12,-18],[9,-1],[2,5],[-8,5],[-13,9],[-17,15]],
  // Europe + Scandinavia
  [[-10,36],[-9,43],[-2,43],[0,49],[2,51],[6,53],[8,55],[5,58],[5,62],[10,64],[14,67],[20,70],[26,71],[30,69],[30,62],[28,58],[24,56],[20,55],[24,50],[28,46],[30,45],[28,41],[23,40],[24,35],[18,40],[13,38],[12,45],[7,44],[3,43],[-2,36]],
  // Asia
  [[30,45],[38,45],[45,44],[50,46],[55,52],[62,55],[70,55],[80,55],[90,56],[100,56],[110,55],[120,53],[130,48],[140,50],[145,44],[142,38],[132,35],[126,30],[122,25],[115,22],[108,20],[100,13],[103,1],[98,8],[97,16],[94,20],[90,22],[87,21],[80,15],[77,8],[73,15],[70,21],[66,25],[60,25],[57,25],[50,29],[48,30],[45,38],[40,42],[35,40]],
  // Australia
  [[113,-22],[114,-30],[118,-34],[124,-33],[130,-32],[136,-35],[140,-38],[146,-39],[150,-37],[153,-28],[146,-19],[142,-11],[136,-12],[130,-11],[125,-14],[118,-20]],
  // Antarctica (simplified strip)
  [[-180,-72],[-150,-74],[-120,-73],[-90,-72],[-60,-63],[-30,-70],[0,-70],[30,-68],[60,-67],[90,-66],[120,-66],[150,-70],[180,-72],[180,-90],[-180,-90]],
  // Islands
  [[-6,50],[-2,51],[1,52],[-1,55],[-3,58],[-6,57],[-8,54],[-6,50]],
  [[-10,51],[-6,52],[-6,55],[-10,54]],
  [[-24,64],[-14,65],[-16,67],[-22,66]],
  [[130,32],[135,34],[140,36],[142,40],[145,44],[141,45],[138,37],[133,33]],
  [[43,-13],[49,-15],[50,-20],[47,-25],[44,-22],[43,-16]],
  [[172,-34],[178,-37],[176,-41],[170,-46],[166,-45],[170,-40],[172,-34]],
  [[95,5],[105,-6],[115,-8],[125,-9],[135,-4],[130,2],[120,0],[110,2],[100,4]],
  [[80,6],[82,7],[81,9],[80,8]],
  [[120,6],[126,8],[126,18],[121,19],[120,12]],
  [[-85,22],[-77,23],[-74,20],[-80,21]],
];

const LAND_PATH = LAND_MASSES.map((shape) =>
  shape.map(([lon, lat], i) => `${i === 0 ? "M" : "L"}${mapX(lon).toFixed(1)} ${mapY(lat).toFixed(1)}`).join(" ") + "Z",
).join(" ");

const COUNTRY_CENTROIDS: Record<string, { lon: number; lat: number }> = {
  US: { lon: -98.6, lat: 39.8 }, CA: { lon: -106.3, lat: 56.1 }, MX: { lon: -102.6, lat: 23.6 },
  BR: { lon: -52.9, lat: -10.8 }, AR: { lon: -64.0, lat: -34.0 }, CL: { lon: -70.6, lat: -33.4 },
  CO: { lon: -74.3, lat: 4.6 }, PE: { lon: -75.0, lat: -9.2 }, VE: { lon: -66.6, lat: 6.4 },
  GB: { lon: -2.0, lat: 54.0 }, IE: { lon: -8.2, lat: 53.4 }, FR: { lon: 2.4, lat: 46.6 },
  DE: { lon: 10.4, lat: 51.2 }, ES: { lon: -3.7, lat: 40.4 }, IT: { lon: 12.6, lat: 41.9 },
  NL: { lon: 5.3, lat: 52.1 }, BE: { lon: 4.5, lat: 50.5 }, CH: { lon: 8.2, lat: 46.8 },
  AT: { lon: 14.6, lat: 47.5 }, PL: { lon: 19.1, lat: 51.9 }, CZ: { lon: 15.5, lat: 49.8 },
  SE: { lon: 18.6, lat: 60.1 }, NO: { lon: 8.5, lat: 60.5 }, FI: { lon: 25.7, lat: 61.9 },
  DK: { lon: 9.5, lat: 56.3 }, PT: { lon: -8.2, lat: 39.4 }, GR: { lon: 21.8, lat: 39.1 },
  RO: { lon: 24.9, lat: 45.9 }, HU: { lon: 19.5, lat: 47.2 }, UA: { lon: 31.2, lat: 48.4 },
  RU: { lon: 90.0, lat: 61.5 }, TR: { lon: 35.2, lat: 39.0 }, IL: { lon: 34.9, lat: 31.0 },
  IR: { lon: 53.7, lat: 32.4 }, SA: { lon: 45.1, lat: 23.9 }, AE: { lon: 53.8, lat: 23.4 },
  EG: { lon: 30.8, lat: 26.8 }, NG: { lon: 8.7, lat: 9.1 }, ZA: { lon: 22.9, lat: -30.6 },
  KE: { lon: 37.9, lat: -0.02 }, MA: { lon: -7.1, lat: 31.8 }, ET: { lon: 40.5, lat: 9.1 },
  IN: { lon: 78.9, lat: 20.6 }, PK: { lon: 69.3, lat: 30.4 }, BD: { lon: 90.4, lat: 23.7 },
  CN: { lon: 104.2, lat: 35.9 }, JP: { lon: 138.3, lat: 36.2 }, KR: { lon: 127.8, lat: 35.9 },
  ID: { lon: 113.9, lat: -0.8 }, TH: { lon: 100.9, lat: 15.9 }, VN: { lon: 108.3, lat: 14.1 },
  PH: { lon: 121.8, lat: 12.9 }, SG: { lon: 103.8, lat: 1.35 }, MY: { lon: 101.9, lat: 4.2 },
  AU: { lon: 133.8, lat: -25.3 }, NZ: { lon: 174.9, lat: -40.9 },
};

function WorldMap({ countries, highlightCode, view, onSelect }: {
  countries: GeoCountry[];
  highlightCode?: string;
  view: "dots" | "heat";
  onSelect?: (code: string) => void;
}) {
  const maxVisitors = Math.max(1, ...countries.map((c) => c.visitors));
  const plotted = countries.filter((c) => COUNTRY_CENTROIDS[c.code]);
  const hasData = plotted.length > 0;

  return (
    <article className="admin-panel admin-panel-wide">
      <div className="admin-panel-heading">
        <div>
          <h2>World activity</h2>
          <p>{view === "heat" ? "Heatmap view · Intensity reflects visitor volume" : "Dot map view · Dot size reflects visitor volume"}</p>
        </div>
        <span className="admin-geo-count">{hasData ? `${plotted.length} ${plotted.length === 1 ? "country" : "countries"}` : "No activity yet"}</span>
      </div>
      <div className="admin-map-wrap">
        <svg className="admin-world-map" viewBox="0 0 1000 500" preserveAspectRatio="xMidYMid meet" role="img" aria-label="World map showing visitor activity by country">
          <defs>
            <radialGradient id="geoHeatGradient">
              <stop offset="0%" stopColor="#4fd1c5" stopOpacity="0.85" />
              <stop offset="55%" stopColor="#4fd1c5" stopOpacity="0.35" />
              <stop offset="100%" stopColor="#4fd1c5" stopOpacity="0" />
            </radialGradient>
          </defs>
          <g className="admin-map-graticule" aria-hidden="true">
            {[-120, -60, 0, 60, 120].map((lon) => <line key={`lon-${lon}`} x1={mapX(lon)} y1={0} x2={mapX(lon)} y2={500} />)}
            {[-60, -30, 0, 30, 60].map((lat) => <line key={`lat-${lat}`} x1={0} y1={mapY(lat)} x2={1000} y2={mapY(lat)} />)}
          </g>
          <path className="admin-map-land" d={LAND_PATH} />

          {view === "heat" && plotted.map((country) => {
            const pos = COUNTRY_CENTROIDS[country.code];
            const ratio = country.visitors / maxVisitors;
            const radius = 16 + ratio * 56;
            return (
              <circle
                key={country.code}
                cx={mapX(pos.lon)}
                cy={mapY(pos.lat)}
                r={radius}
                fill="url(#geoHeatGradient)"
                className={`admin-map-heat${highlightCode === country.code ? " is-selected" : ""}`}
                role="button"
                tabIndex={0}
                aria-label={`${country.code}, ${number(country.visitors)} visitors`}
                onClick={() => onSelect?.(country.code)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    onSelect?.(country.code);
                  }
                }}
              >
                <title>{`${country.code}: ${number(country.visitors)} visitors`}</title>
              </circle>
            );
          })}

          {view === "dots" && plotted.map((country) => {
            const pos = COUNTRY_CENTROIDS[country.code];
            const ratio = country.visitors / maxVisitors;
            const radius = 4 + ratio * 11;
            const selected = highlightCode === country.code;
            return (
              <circle
                key={country.code}
                cx={mapX(pos.lon)}
                cy={mapY(pos.lat)}
                r={radius}
                fill={selected ? "#f5f5f5" : "#4fd1c5"}
                opacity={selected ? 1 : 0.55 + ratio * 0.45}
                className={`admin-map-dot${selected ? " is-selected" : ""}`}
                role="button"
                tabIndex={0}
                aria-label={`${country.code}, ${number(country.visitors)} visitors`}
                onClick={() => onSelect?.(country.code)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    onSelect?.(country.code);
                  }
                }}
              >
                <title>{`${country.code}: ${number(country.visitors)} visitors`}</title>
              </circle>
            );
          })}
        </svg>
        {!hasData && (
          <div className="admin-map-empty">
            <Globe size={22} />
            <p>No geographic activity recorded yet</p>
            <span>Country and city totals appear here once geo tracking is enabled.</span>
          </div>
        )}
        <div className="admin-map-legend">
          <span className="admin-legend-dot" style={{ background: "#4fd1c5" }} />
          <span>{view === "heat" ? "Low to high visitor density" : "Visitors"}</span>
          <span className="admin-legend-max">{hasData ? `${number(maxVisitors)} max` : "—"}</span>
        </div>
      </div>
    </article>
  );
}

function TopLocationsTable({ countries, cities }: { countries: GeoCountry[]; cities: GeoCity[] }) {
  const rows = countries.map((c, i) => {
    const city = cities.find((ci) => ci.country === c.code);
    return {
      country: c.code,
      city: city?.city || "—",
      visitors: c.visitors,
      searches: c.searches,
      downloads: c.downloads,
      rank: i + 1,
    };
  }).slice(0, 8);

  return (
    <article className="admin-panel">
      <div className="admin-panel-heading">
        <div>
          <h2>Top locations</h2>
          <p>Visitor and download activity by country and top city</p>
        </div>
      </div>
      <div className="admin-table-wrap">
        <table className="admin-locations-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Country / City</th>
              <th>Visitors</th>
              <th>Searches</th>
              <th>Downloads</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.country + "-" + row.city} className="admin-table-row hover:admin-table-row-hover">
                <td>{row.rank}</td>
                <td>{row.country} / {row.city}</td>
                <td>{number(row.visitors)}</td>
                <td>{number(row.searches)}</td>
                <td>{number(row.downloads)}</td>
              </tr>
            ))}
            {rows.length === 0 && <tr><td colSpan={4} className="admin-table-empty">No country activity recorded yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </article>
  );
}

function CountryDrilldown({ countries, cities, selectedCode }: { countries: GeoCountry[]; cities: GeoCity[]; selectedCode?: string }) {
  const selected = countries.find((c) => c.code === selectedCode);
  const cityRows = cities.filter((c) => c.country === selectedCode).slice(0, 8);

  if (!selected) return null;

  return (
    <article className="admin-panel">
      <div className="admin-panel-heading">
        <div>
          <h2>Country detail: {selected.code}</h2>
          <p>City-level breakdown for {selected.code}</p>
        </div>
      </div>
      <div className="admin-drilldown-stats">
        <div className="admin-drilldown-stat">
          <span>Visitors</span><strong>{number(selected.visitors)}</strong>
        </div>
        <div className="admin-drilldown-stat">
          <span>Searches</span><strong>{number(selected.searches)}</strong>
        </div>
        <div className="admin-drilldown-stat">
          <span>Downloads</span><strong>{number(selected.downloads)}</strong>
        </div>
        <div className="admin-drilldown-stat">
          <span>Cities</span><strong>{cityRows.length}</strong>
        </div>
      </div>
      <div className="admin-table-wrap">
        <table className="admin-locations-table">
          <thead>
            <tr><th>City</th><th>Visitors</th><th>Searches</th><th>Downloads</th></tr>
          </thead>
          <tbody>
            {cityRows.map((c) => (
              <tr key={c.city} className="admin-table-row hover:admin-table-row-hover">
                <td>{c.city}</td>
                <td>{number(c.visitors)}</td>
                <td>{number(c.searches)}</td>
                <td>{number(c.downloads)}</td>
              </tr>
            ))}
            {cityRows.length === 0 && <tr><td colSpan={3} className="admin-table-empty">No city-level data available.</td></tr>}
          </tbody>
        </table>
      </div>
    </article>
  );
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
      if (!response.ok) throw new Error(detailMessage(payload.detail) || "Could not load analytics.");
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
      if (!response.ok) throw new Error(detailMessage(payload.detail) || "Sign-in failed.");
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
  const geography = data?.geography;
  const countries = geography?.countries ?? [];
  const cities = geography?.cities ?? [];
  const [selectedCountry, setSelectedCountry] = useState<string | undefined>(undefined);
  const [mapView, setMapView] = useState<"dots" | "heat">("dots");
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

        {/* GEOGRAPHY SECTION */}
        {data && section === "geography" && geography && <>
          <div className="admin-geo-kpi-grid">
            <GeoKPICard label="Countries reached" value={geography.countries_reached} sub="Unique countries with activity" delta={0} />
            <GeoKPICard label="Cities reached" value={geography.cities_reached} sub="Unique cities with activity" delta={0} />
            <GeoKPICard label="Top country" value={geography.top_country.code} sub={geography.top_country.visitors + " visitors · " + number(geography.top_country.downloads) + " downloads"} delta={0} />
            <GeoKPICard label="Top city" value={geography.top_city.city} sub={geography.top_city.country + " · " + geography.top_city.visitors + " visitors"} delta={0} />
          </div>

          <div className="admin-geo-controls">
            <span className="admin-geo-label">Map view</span>
            <div className="admin-geo-toggle">
              <button className={mapView === "dots" ? "active" : ""} onClick={() => setMapView("dots")}>Dots</button>
              <button className={mapView === "heat" ? "active" : ""} onClick={() => setMapView("heat")}>Heatmap</button>
            </div>
            <span className="admin-geo-label">Selected: {selectedCountry || "None"}</span>
            <button className="admin-geo-reset" onClick={() => setSelectedCountry(undefined)}>Reset selection</button>
          </div>

          <div className="admin-geo-content">
            <div className="admin-geo-map-column">
              <WorldMap
                countries={countries}
                highlightCode={selectedCountry}
                view={mapView}
                onSelect={(code) => setSelectedCountry((current) => (current === code ? undefined : code))}
              />
              {selectedCountry && <CountryDrilldown countries={countries} cities={cities} selectedCode={selectedCountry} />}
            </div>
            <div className="admin-geo-table-column">
              <TopLocationsTable countries={countries} cities={cities} />
            </div>
          </div>
        </>}

        <footer className="admin-footer"><span>Awrlod Admin Console · Private operational workspace</span><span>Updated {updatedAt || "—"} · Reporting dates use UTC</span></footer>
      </div>
    </section>
  </main>;
}
