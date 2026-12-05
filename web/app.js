/* Sensei front end. No build step, no dependencies. */
"use strict";

const TOKEN = document.querySelector('meta[name="sensei-token"]').content;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const attr = (o) => esc(JSON.stringify(o));

/* ================================================================ icons */
const ICONS = {
  router: ['<rect x="2" y="14" width="20" height="8" rx="2"/>', "M6.01 18H6", "M10.01 18H10", "M15 10v4", "M17.84 7.17a4 4 0 0 0-5.66 0", "M20.66 4.34a8 8 0 0 0-11.31 0"],
  network: ["M5 12.55a11 11 0 0 1 14.08 0", "M1.42 9a16 16 0 0 1 21.16 0", "M8.53 16.11a6 6 0 0 1 6.95 0", "M12 20h.01"],
  tv: ['<rect x="2" y="7" width="20" height="15" rx="2"/>', "M17 2l-5 5-5-5"],
  streamer: ["M2 8V6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-6", "M2 12a9 9 0 0 1 8 8", "M2 16a5 5 0 0 1 4 4", "M2 20h.01"],
  speaker: ['<rect x="4" y="2" width="16" height="20" rx="2"/>', '<circle cx="12" cy="14" r="4"/>', "M12 6h.01"],
  camera: ["M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z", '<circle cx="12" cy="13" r="3"/>'],
  printer: ["M6 9V2h12v7", "M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2", '<rect x="6" y="14" width="12" height="8"/>'],
  computer: ["M20 16V7a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v9m16 0H4m16 0 1.28 2.55a1 1 0 0 1-.9 1.45H3.62a1 1 0 0 1-.9-1.45L4 16"],
  phone: ['<rect x="5" y="2" width="14" height="20" rx="2"/>', "M12 18h.01"],
  tablet: ['<rect x="4" y="2" width="16" height="20" rx="2"/>', "M12 18h.01"],
  wearable: ['<circle cx="12" cy="12" r="6"/>', "M12 10v2l1 1", "M16.13 7.66l-.81-4.05a2 2 0 0 0-2-1.61h-2.68a2 2 0 0 0-2 1.61l-.78 4.05", "M7.88 16.36l.8 4a2 2 0 0 0 2 1.61h2.72a2 2 0 0 0 2-1.61l.81-4.05"],
  smarthome: ["M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z", "M9 22V12h6v10"],
  plug: ["M12 22v-5", "M9 8V2", "M15 8V2", "M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8z"],
  game: ["M6 12h4", "M8 10v4", "M15 13h.01", "M18 11h.01", '<rect x="2" y="6" width="20" height="12" rx="2"/>'],
  nas: ['<rect x="2" y="2" width="20" height="8" rx="2"/>', '<rect x="2" y="14" width="20" height="8" rx="2"/>', "M6 6h.01", "M6 18h.01"],
  server: ['<rect x="2" y="2" width="20" height="8" rx="2"/>', '<rect x="2" y="14" width="20" height="8" rx="2"/>', "M6 6h.01", "M6 18h.01"],
  unknown: ['<circle cx="12" cy="12" r="10"/>', "M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3", "M12 17h.01"],
  dashboard: ['<rect x="3" y="3" width="7" height="9" rx="1.5"/>', '<rect x="14" y="3" width="7" height="5" rx="1.5"/>', '<rect x="14" y="12" width="7" height="9" rx="1.5"/>', '<rect x="3" y="16" width="7" height="5" rx="1.5"/>'],
  list: ["M8 6h13", "M8 12h13", "M8 18h13", "M3 6h.01", "M3 12h.01", "M3 18h.01"],
  map: ['<circle cx="18" cy="5" r="3"/>', '<circle cx="6" cy="12" r="3"/>', '<circle cx="18" cy="19" r="3"/>', "M8.59 13.51l6.83 3.98", "M15.41 6.51l-6.82 3.98"],
  shield: ["M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"],
  shieldok: ["M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z", "M9 12l2 2 4-4"],
  activity: ["M22 12h-4l-3 9L9 3l-3 9H2"],
  settings: ["M4 21v-7", "M4 10V3", "M12 21v-9", "M12 8V3", "M20 21v-5", "M20 12V3", "M1 14h6", "M9 8h6", "M17 16h6"],
  search: ['<circle cx="11" cy="11" r="8"/>', "M21 21l-4.35-4.35"],
  refresh: ["M23 4v6h-6", "M1 20v-6h6", "M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"],
  power: ["M18.36 6.64a9 9 0 1 1-12.73 0", "M12 2v10"],
  vol: ["M11 5L6 9H2v6h4l5 4V5z", "M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07"],
  volx: ["M11 5L6 9H2v6h4l5 4V5z", "M23 9l-6 6", "M17 9l6 6"],
  plus: ["M12 5v14", "M5 12h14"], minus: ["M5 12h14"],
  play: ["M6 4l14 8-14 8V4z"], pause: ['<rect x="6" y="4" width="4" height="16" rx="1"/>', '<rect x="14" y="4" width="4" height="16" rx="1"/>'],
  next: ["M5 4l10 8-10 8V4z", "M19 5v14"], prev: ["M19 20L9 12l10-8v16z", "M5 19V5"], stop: ['<rect x="5" y="5" width="14" height="14" rx="2"/>'],
  ff: ["M13 19l9-7-9-7v14z", "M2 19l9-7-9-7v14z"], rew: ["M11 19l-9-7 9-7v14z", "M22 19l-9-7 9-7v14z"],
  up: ["M18 15l-6-6-6 6"], down: ["M6 9l6 6 6-6"], left: ["M15 18l-6-6 6-6"], right: ["M9 18l6-6-6-6"],
  back: ["M9 14L4 9l5-5", "M4 9h10.5a5.5 5.5 0 0 1 0 11H11"], home: ["M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"],
  x: ["M18 6L6 18", "M6 6l12 12"], edit: ["M12 20h9", "M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"],
  ext: ["M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6", "M15 3h6v6", "M10 14L21 3"],
  copy: ['<rect x="9" y="9" width="13" height="13" rx="2"/>', "M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"],
  trash: ["M3 6h18", "M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6", "M10 11v6", "M14 11v6", "M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"],
  globe: ['<circle cx="12" cy="12" r="10"/>', "M2 12h20", "M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"],
  sun: ['<circle cx="12" cy="12" r="4"/>', "M12 2v2", "M12 20v2", "M4.93 4.93l1.41 1.41", "M17.66 17.66l1.41 1.41", "M2 12h2", "M20 12h2", "M6.34 17.66l-1.41 1.41", "M19.07 4.93l-1.41 1.41"],
  moon: ["M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"],
  bell: ["M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9", "M13.73 21a2 2 0 0 1-3.46 0"],
  download: ["M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4", "M7 10l5 5 5-5", "M12 15V3"],
  zap: ["M13 2L3 14h9l-1 8 10-12h-9l1-8z"],
  scan: ["M3 7V5a2 2 0 0 1 2-2h2", "M17 3h2a2 2 0 0 1 2 2v2", "M21 17v2a2 2 0 0 1-2 2h-2", "M7 21H5a2 2 0 0 1-2-2v-2", "M7 12h10"],
  terminal: ["M4 17l6-6-6-6", "M12 19h8"],
  link: ["M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71", "M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"],
  check: ["M20 6L9 17l-5-5"], alert: ["M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z", "M12 9v4", "M12 17h.01"],
  cloud: ["M18 10h-1.26A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z"], grid: ['<rect x="3" y="3" width="7" height="7" rx="1"/>', '<rect x="14" y="3" width="7" height="7" rx="1"/>', '<rect x="14" y="14" width="7" height="7" rx="1"/>', '<rect x="3" y="14" width="7" height="7" rx="1"/>'],
  input: ["M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4", "M10 17l5-5-5-5", "M15 12H3"],
  image: ['<rect x="3" y="3" width="18" height="18" rx="2"/>', '<circle cx="8.5" cy="8.5" r="1.5"/>', "M21 15l-5-5L5 21"],
  keyboard: ['<rect x="2" y="4" width="20" height="16" rx="2"/>', "M6 8h.01M10 8h.01M14 8h.01M18 8h.01M8 12h.01M12 12h.01M16 12h.01M7 16h10"],
  menu: ["M3 12h18", "M3 6h18", "M3 18h18"], tag: ["M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z", "M7 7h.01"],
  lock: ['<rect x="3" y="11" width="18" height="11" rx="2"/>', "M7 11V7a5 5 0 0 1 10 0v4"],
  info: ['<circle cx="12" cy="12" r="10"/>', "M12 16v-4", "M12 8h.01"], clock: ['<circle cx="12" cy="12" r="10"/>', "M12 6v6l4 2"],
  wake: ["M12 2v4", "M12 18v4", "M4.93 4.93l2.83 2.83", "M16.24 16.24l2.83 2.83", "M2 12h4", "M18 12h4", "M4.93 19.07l2.83-2.83", "M16.24 7.76l2.83-2.83"],
  logo: ['<circle cx="12" cy="12" r="2.6" fill="currentColor"/>', '<circle cx="5.5" cy="6.5" r="1.8"/>', '<circle cx="18.5" cy="6.5" r="1.8"/>', '<circle cx="12" cy="20" r="1.8"/>', "M7 7.8l3.4 2.9M17 7.8l-3.4 2.9M12 14.6v3.6"],
  eye: ["M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z", '<circle cx="12" cy="12" r="3"/>'],
  file: ["M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z", "M14 2v6h6"],
};
function ic(name, size = 16, sw = 2) {
  const parts = (ICONS[name] || ICONS.unknown).map((p) => (p.startsWith("<") ? p : `<path d="${p}"/>`)).join("");
  return `<svg class="i" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round">${parts}</svg>`;
}

const TYPE_COLOR = {
  router: "#8b5cf6", network: "#a78bfa", tv: "#3b82f6", streamer: "#06b6d4", speaker: "#f59e0b", camera: "#f43f5e",
  printer: "#64748b", computer: "#6366f1", phone: "#10b981", tablet: "#14b8a6", wearable: "#ec4899", smarthome: "#f97316",
  plug: "#eab308", game: "#84cc16", nas: "#0ea5e9", server: "#0ea5e9", unknown: "#94a3b8",
};
const TYPE_ORDER = ["router", "network", "computer", "phone", "tablet", "wearable", "tv", "streamer", "speaker", "camera", "smarthome", "plug", "printer", "game", "nas", "server", "unknown"];
const SVC_NAMES = {
  "_airplay._tcp": "AirPlay", "_raop._tcp": "AirPlay audio", "_googlecast._tcp": "Google Cast", "_spotify-connect._tcp": "Spotify Connect",
  "_ipp._tcp": "IPP printing", "_ipps._tcp": "IPP printing (TLS)", "_uscan._tcp": "Scanner (eSCL)", "_uscans._tcp": "Scanner (eSCL, TLS)",
  "_printer._tcp": "LPD printing", "_pdl-datastream._tcp": "Raw printing", "_http._tcp": "Web", "_http-alt._tcp": "Web (alt)",
  "_companion-link._tcp": "Apple Continuity", "_sonos._tcp": "Sonos", "_hap._tcp": "HomeKit", "_matter._tcp": "Matter",
  "_ssh._tcp": "SSH", "_smb._tcp": "File sharing", "_sftp-ssh._tcp": "SFTP", "_rfb._tcp": "Screen sharing",
  "_samsungmsf._tcp": "Samsung Smart View", "_privet._tcp": "Cloud print", "_scanner._tcp": "Scanner", "_asquic._udp": "AirPlay (QUIC)",
  "_occam._udp": "Google Home mesh", "_openclaw-gw._tcp": "OpenClaw gateway", "_device-info._tcp": "Device info",
};
const ADAPTER_META = {
  samsung: { label: "Samsung TV remote", icon: "tv" }, sonos: { label: "Sonos", icon: "speaker" }, airplay: { label: "AirPlay", icon: "streamer" },
  dlna: { label: "Cast media (DLNA)", icon: "play" }, roku: { label: "Roku remote", icon: "streamer" }, chromecast: { label: "Google Cast", icon: "streamer" },
  printer: { label: "Printer & scanner", icon: "printer" }, router: { label: "Router", icon: "router" }, kasa: { label: "Smart plug", icon: "plug" },
  thismac: { label: "This computer", icon: "computer", dynamicLabel: true },
};
const RISKY = new Set([21, 23, 2323, 3389, 3306, 5432, 6379, 27017, 9200, 11211, 5555, 5900, 1883]);

/* ================================================================ state */
let S = { devices: [], events: [], findings: [], settings: {}, network: {}, router: {}, posture: {}, scan: {}, types: {} };
const ui = {
  page: "dashboard",
  filter: { type: "all", status: "all", q: "", view: localStorage.getItem("nm-view") || "table", sort: "ip", dir: 1 },
  drawer: null, // {id, tab}
  secCat: "all",
  actKind: "all",
  map: null,
  connected: false,
};
const byId = (id) => S.devices.find((d) => d.id === id);

async function api(path, { method = "GET", body, raw, headers = {} } = {}) {
  const h = { "X-Sensei-Token": TOKEN, ...headers };
  let b = body;
  if (body !== undefined && !raw) { h["Content-Type"] = "application/json"; b = JSON.stringify(body); }
  const r = await fetch("/api/" + path, { method, headers: h, body: b });
  const ct = r.headers.get("content-type") || "";
  const data = ct.includes("json") ? await r.json() : await r.text();
  if (!r.ok) throw new Error((data && data.error) || r.statusText);
  return data;
}

let refreshTimer = null;
function scheduleRefresh(delay = 250) {
  clearTimeout(refreshTimer);
  refreshTimer = setTimeout(refresh, delay);
}
async function refresh() {
  try {
    S = await api("state");
    applyTheme();
    renderChrome();
    renderPage(true);
    if (ui.drawer) renderDrawer(false);
  } catch (e) { console.error(e); }
}

/* ================================================================ helpers */
function ago(ts) {
  if (!ts) return "never";
  const s = Date.now() / 1000 - ts;
  if (s < 45) return "just now";
  if (s < 3600) return `${Math.round(s / 60)}m ago`;
  if (s < 86400) return `${Math.round(s / 3600)}h ago`;
  return `${Math.round(s / 86400)}d ago`;
}
const fmtTime = (ts) => new Date(ts * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
const fmtClock = (ts) => new Date(ts * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
function dur(s) {
  s = Math.round(s || 0);
  const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
  return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m`;
}
const ipNum = (ip) => (ip || "0.0.0.0").split(".").reduce((a, x) => a * 256 + +x, 0);
const typeLabel = (t) => (S.types && S.types[t]) || t;
function latClass(l) { return l == null ? "" : l < 20 ? "good" : l < 80 ? "mid" : "slow"; }
function devIcon(d, size = "") {
  const c = TYPE_COLOR[d.type] || TYPE_COLOR.unknown;
  return `<div class="dev-ic ${size}" style="background:${c}1f;color:${c}">${ic(d.type, size ? 26 : 17)}<span class="st ${d.online ? "on" : ""}"></span></div>`;
}
function portChips(ports, max = 6) {
  if (!ports || !ports.length) return '<span class="muted small">—</span>';
  const shown = ports.slice(0, max).map((p) => `<span class="port ${RISKY.has(p) ? "risk" : ""}">${p}</span>`).join("");
  return shown + (ports.length > max ? `<span class="muted small"> +${ports.length - max}</span>` : "");
}
function findingsFor(id) { return S.findings.filter((f) => f.device === id); }
function sevCounts() {
  const c = { high: 0, medium: 0, low: 0, info: 0 };
  S.findings.forEach((f) => c[f.severity]++);
  return c;
}
async function copyText(t) {
  try { await navigator.clipboard.writeText(t); toast("Copied to clipboard", "ok"); } catch { toast("Couldn't copy", "error"); }
}

/* ================================================================ toasts & modals */
function toast(msg, kind = "info", ms = 3800) {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  const icon = { ok: "check", error: "alert", warn: "alert", info: "info" }[kind];
  el.innerHTML = `${ic(icon, 17)}<div>${esc(msg)}</div>`;
  $("#toasts").appendChild(el);
  setTimeout(() => { el.style.transition = "opacity .3s"; el.style.opacity = 0; setTimeout(() => el.remove(), 300); }, ms);
}
function confirmDialog(title, text, { ok = "Continue", danger = false } = {}) {
  return new Promise((resolve) => {
    const root = $("#modal-root");
    root.innerHTML = `<div class="modal-scrim"><div class="modal"><h3>${esc(title)}</h3><p>${esc(text)}</p>
      <div class="acts"><button class="btn" id="m-cancel">Cancel</button><button class="btn ${danger ? "danger" : "primary"}" id="m-ok">${esc(ok)}</button></div></div></div>`;
    const done = (v) => { root.innerHTML = ""; document.removeEventListener("keydown", key); resolve(v); };
    const key = (e) => { if (e.key === "Escape") done(false); if (e.key === "Enter") done(true); };
    document.addEventListener("keydown", key);
    $("#m-cancel").onclick = () => done(false);
    $("#m-ok").onclick = () => done(true);
    $(".modal-scrim").onclick = (e) => { if (e.target.classList.contains("modal-scrim")) done(false); };
    $("#m-ok").focus();
  });
}

/* ================================================================ chrome */
const PAGES = [
  { id: "dashboard", label: "Dashboard", icon: "dashboard" },
  { id: "devices", label: "Devices", icon: "list" },
  { id: "map", label: "Network map", icon: "map" },
  { id: "security", label: "Security", icon: "shield" },
  { id: "activity", label: "Activity", icon: "activity" },
  { id: "settings", label: "Settings", icon: "settings" },
];
function applyTheme() {
  const t = S.settings.theme || localStorage.getItem("nm-theme") || "dark";
  document.documentElement.dataset.theme = t;
  $("#theme-btn").innerHTML = ic(t === "dark" ? "sun" : "moon", 17);
}
function renderChrome() {
  $("#brand-mark").innerHTML = ic("logo", 20);
  const online = S.devices.filter((d) => d.online).length;
  const c = sevCounts();
  const badges = {
    devices: `<span class="badge">${online}</span>`,
    security: c.high + c.medium ? `<span class="badge ${c.high ? "high" : "medium"}">${c.high + c.medium}</span>` : `<span class="badge ok">${ic("check", 11, 3)}</span>`,
  };
  $("#nav").innerHTML = PAGES.map((p) => `<a class="nav-item ${ui.page === p.id ? "active" : ""}" href="#/${p.id}">${ic(p.icon, 17)}<span>${p.label}</span>${badges[p.id] || ""}</a>`).join("");
  const n = S.network || {};
  $("#net-card").innerHTML = `
    <div class="row"><span>Network</span><b>${esc(n.ssid || n.cidr || "—")}</b></div>
    <div class="row"><span>${esc(hostLabel())}</span><b>${esc(n.ip || "—")}</b></div>
    <div class="row"><span>Gateway</span><b>${esc(n.gateway || "—")}</b></div>
    <div class="row"><span>Public IP</span><b>${esc(S.router.externalIp || "—")}</b></div>`;
  const mon = S.settings.monitoring;
  $("#live").innerHTML = ui.connected
    ? `<span class="dot ok ${mon ? "pulse" : ""}"></span> ${mon ? "Live monitoring" : "Connected"} <span class="muted" style="margin-left:auto">${S.lastScan ? ago(S.lastScan) : ""}</span>`
    : `<span class="dot warn"></span> Reconnecting…`;
  $("#search-btn").innerHTML = `${ic("search", 15)}<span>Search devices, actions…</span><kbd>⌘K</kbd>`;
  renderScanUI();
}
function renderScanUI() {
  const sc = S.scan || {};
  const btn = $("#scan-btn");
  btn.innerHTML = sc.running ? `${ic("refresh", 15).replace('class="i"', 'class="i spin"')} ${esc(sc.label || "Scanning")}… ${sc.progress || 0}%` : `${ic("scan", 15)} Scan network`;
  btn.disabled = !!sc.running;
  const p = $("#progress");
  p.style.width = (sc.running ? sc.progress || 3 : 100) + "%";
  p.style.opacity = sc.running ? 1 : 0;
}

/* ================================================================ router */
function parseHash() {
  const h = location.hash.replace(/^#\/?/, "").split("/");
  const page = PAGES.some((p) => p.id === h[0]) ? h[0] : "dashboard";
  return { page, dev: h[1] === "d" ? h[2] : null, tab: h[3] };
}
function onHash() {
  const { page, dev, tab } = parseHash();
  const pageChanged = page !== ui.page;
  ui.page = page;
  if (dev) {
    if (!ui.drawer || ui.drawer.id !== dev) openDrawer(dev, tab || "overview", false);
  } else if (ui.drawer) closeDrawer(false);
  renderChrome();
  if (pageChanged || !$("#view").dataset.page) renderPage(false);
}
function go(page) { location.hash = `#/${page}`; }

/* ================================================================ pages */
const PAGE_RENDER = {};
function renderPage(soft) {
  const p = PAGES.find((x) => x.id === ui.page);
  $("#page-title").textContent = p.label;
  $("#page-sub").textContent = pageSubtitle();
  const view = $("#view");
  // Preserve focus + caret across re-renders (e.g. typing in the filter box).
  const active = document.activeElement;
  const focusId = active && view.contains(active) ? active.id : null;
  const caret = focusId && active.selectionStart != null ? active.selectionStart : null;
  const scroll = view.scrollTop;
  if (ui.page === "map" && soft && ui.map) { updateMap(); return; }
  view.dataset.page = ui.page;
  view.innerHTML = PAGE_RENDER[ui.page]();
  if (ui.page === "map") initMap();
  if (soft) view.scrollTop = scroll;
  if (focusId) {
    const el = document.getElementById(focusId);
    if (el) { el.focus(); if (caret != null && el.setSelectionRange) el.setSelectionRange(caret, caret); }
  }
}
function pageSubtitle() {
  const on = S.devices.filter((d) => d.online).length;
  switch (ui.page) {
    case "dashboard": return `${on} of ${S.devices.length} devices online · last scan ${ago(S.lastScan)}`;
    case "devices": return `Everything Sensei has seen on ${S.network.cidr || "your network"}`;
    case "map": return "Logical view of your network, grouped by device type";
    case "security": return `${S.findings.length} findings · score ${S.score ?? "—"}/100`;
    case "activity": return "Joins, departures, scans and actions";
    case "settings": return "Monitoring, data and exports";
  }
  return "";
}

/* ---------------------------------------------------------------- dashboard */
function ring(score, size = 92, stroke = 9) {
  const r = (size - stroke) / 2, c = 2 * Math.PI * r, off = c * (1 - score / 100);
  const col = score >= 85 ? "var(--ok)" : score >= 60 ? "var(--warn)" : "var(--bad)";
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">
    <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="var(--panel-2)" stroke-width="${stroke}"/>
    <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${col}" stroke-width="${stroke}" stroke-linecap="round"
      stroke-dasharray="${c}" stroke-dashoffset="${off}" transform="rotate(-90 ${size / 2} ${size / 2})" style="transition:stroke-dashoffset .6s"/>
    <text x="50%" y="52%" text-anchor="middle" dominant-baseline="middle" fill="var(--text)" font-size="${size / 3.6}" font-weight="700">${score}</text></svg>`;
}
function sparkline(values, { w = 300, h = 46, color = "#7c8cff", fill = true } = {}) {
  const v = values.filter((x) => x != null);
  if (v.length < 4) return "";
  const max = Math.max(...v) * 1.15 || 1, min = 0;
  const pts = values.map((x, i) => [(i / (values.length - 1)) * w, x == null ? null : h - ((x - min) / (max - min)) * (h - 4) - 2]);
  let d = "", started = false;
  pts.forEach(([x, y]) => { if (y == null) { started = false; return; } d += `${started ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`; started = true; });
  const gid = "g" + Math.random().toString(36).slice(2, 8);
  const first = pts.find((p) => p[1] != null), last = [...pts].reverse().find((p) => p[1] != null);
  const area = fill ? `<path d="${d}L${last[0]},${h}L${first[0]},${h}Z" fill="url(#${gid})"/>` : "";
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"><defs><linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${color}" stop-opacity=".35"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient></defs>${area}<path d="${d}" fill="none" stroke="${color}" stroke-width="1.8" vector-effect="non-scaling-stroke"/></svg>`;
}
function onlineSeries() {
  // Devices online per sample time, from per-device history.
  const buckets = new Map();
  S.devices.forEach((d) => (d.history || []).forEach(([t, on]) => {
    const k = Math.round(t / 300) * 300;
    if (!buckets.has(k)) buckets.set(k, new Set());
    if (on) buckets.get(k).add(d.id);
  }));
  return [...buckets.entries()].sort((a, b) => a[0] - b[0]).slice(-48).map(([, s]) => s.size);
}

PAGE_RENDER.dashboard = () => {
  const devs = S.devices, online = devs.filter((d) => d.online);
  if (!devs.length) {
    return `<div class="card empty" style="padding:70px">${ic("scan", 40, 1.5)}<h2 style="margin:6px 0">${S.scan.running ? "Scanning your network…" : "No devices yet"}</h2>
      <p class="muted">${S.scan.running ? esc(S.scan.label || "") + " · " + (S.scan.progress || 0) + "%" : "Run a scan to discover everything on your network."}</p>
      ${S.scan.running ? "" : `<button class="btn primary lg" data-act="scan">${ic("scan", 16)} Scan network</button>`}</div>`;
  }
  const newToday = devs.filter((d) => Date.now() / 1000 - (d.firstSeen || 0) < 86400 && S.events.some((e) => e.kind === "device_new" && e.device === d.id));
  const c = sevCounts();
  const gw = devs.find((d) => d.type === "router" && d.ip === S.network.gateway);
  const gwLat = gw ? (gw.history || []).slice(-60).map((h) => h[2]) : [];
  const types = {};
  devs.forEach((d) => (types[d.type] = (types[d.type] || 0) + 1));
  const banners = [];
  if (S.network.arpAvailable === false) {
    banners.push(`<div class="banner">${ic("alert", 18)}<div><b>MAC addresses unavailable.</b> On macOS, start Sensei with <code>/usr/bin/python3 sensei.py</code> (or <code>start.command</code>) so the ARP table is readable. On Linux/Windows, ensure Sensei can read the neighbor/ARP table.</div></div>`);
  }
  if (S.network.mdnsAvailable === false) {
    banners.push(`<div class="banner">${ic("info", 18)}<div><b>mDNS / Bonjour unavailable.</b> Device names from AirPlay, printers and similar services will be limited. On Linux install Avahi (<code>avahi-browse</code>); on Windows install Bonjour (Apple Bonjour Print Services) for best results. UPnP, ARP and port scans still work.</div></div>`);
  }
  const banner = banners.join("");

  const quick = devs.filter((d) => d.online && (d.adapters || []).some((a) => ["samsung", "sonos", "kasa", "airplay", "printer", "roku"].includes(a)));
  return `${banner}
  <div class="grid g4">
    <div class="card kpi"><div class="lbl2">${ic("list", 14)} Devices online</div><div class="val">${online.length}<small> / ${devs.length}</small></div>
      <div class="foot">${newToday.length ? `<span class="badge warn">${newToday.length} new today</span>` : "No new devices today"}</div>${sparkline(onlineSeries(), { color: "#22d3ee" })}</div>
    <div class="card kpi" style="flex-direction:row;align-items:center;gap:16px;cursor:pointer" data-act="nav" data-page="security">${ring(S.score ?? 100)}
      <div><div class="lbl2">${ic("shield", 14)} Security score</div><div class="val" style="font-size:24px">Grade ${esc(S.grade || "—")}</div>
      <div class="foot row wrap" style="gap:5px">${c.high ? `<span class="badge high">${c.high} high</span>` : ""}${c.medium ? `<span class="badge medium">${c.medium} medium</span>` : ""}${c.low ? `<span class="badge low">${c.low} low</span>` : ""}${!c.high && !c.medium && !c.low ? '<span class="badge ok">All clear</span>' : ""}</div></div></div>
    <div class="card kpi"><div class="lbl2">${ic("globe", 14)} Internet</div><div class="val" style="font-size:22px">${esc(S.router.externalIp || "—")}</div>
      <div class="foot">${S.router.status ? `<span class="badge ${S.router.status === "Connected" ? "ok" : "warn"}">${esc(S.router.status)}</span> · router up ${dur(S.router.uptime)}` : "Router doesn't report WAN status"}</div></div>
    <div class="card kpi"><div class="lbl2">${ic("activity", 14)} Gateway latency</div><div class="val">${gw && gw.latency != null ? gw.latency : "—"}<small> ms</small></div>
      <div class="foot">${esc(S.network.gateway || "")}</div>${sparkline(gwLat, { color: "#7c8cff" })}</div>
  </div>

  ${quick.length ? `<div class="card mt"><div class="card-h">${ic("zap", 16)}<h3>Quick controls</h3><span class="sub">Devices Sensei can control</span></div>
    <div class="quick">${quick.map(quickCard).join("")}</div></div>` : ""}

  <div class="grid g-dash mt">
    <div class="card"><div class="card-h">${ic("grid", 16)}<h3>Device types</h3><span class="sub">${devs.length} known</span>
      <div class="right"><button class="btn sm ghost" data-act="nav" data-page="map">${ic("map", 14)} Map</button></div></div>
      <div class="type-grid">${TYPE_ORDER.filter((t) => types[t]).map((t) => `<div class="type-tile" data-act="filter-type" data-type="${t}">
        <div class="dev-ic" style="background:${TYPE_COLOR[t]}1f;color:${TYPE_COLOR[t]}">${ic(t, 17)}</div><div><div class="n">${types[t]}</div><div class="t">${esc(typeLabel(t))}</div></div></div>`).join("")}</div>
    </div>
    <div class="card"><div class="card-h">${ic("shield", 16)}<h3>Top findings</h3><div class="right"><a href="#/security" class="small">View all</a></div></div>
      ${S.findings.filter((f) => f.severity !== "info").slice(0, 4).map((f) => `<div class="feed-item"><div class="feed-ic ${f.severity === "high" ? "error" : f.severity === "medium" ? "warn" : ""}">${ic("alert", 14)}</div>
        <div class="feed-msg"><div>${esc(f.title)}</div><div class="small muted">${esc(f.fix).slice(0, 90)}</div></div><span class="badge ${f.severity}">${f.severity}</span></div>`).join("") || `<div class="empty">${ic("shieldok", 30)}<div>Nothing to fix</div></div>`}
    </div>
  </div>
  <div class="grid g2 mt">
    <div class="card"><div class="card-h">${ic("activity", 16)}<h3>Recent activity</h3><div class="right"><a href="#/activity" class="small">View all</a></div></div>
      <div class="feed">${feedItems(S.events.slice(-7).reverse())}</div></div>
    <div class="card"><div class="card-h">${ic("clock", 16)}<h3>Slowest responders</h3><span class="sub">ping latency</span></div>
      ${online.filter((d) => d.latency != null).sort((a, b) => b.latency - a.latency).slice(0, 6).map((d) => `<div class="feed-item" style="align-items:center;cursor:pointer" data-act="open" data-id="${d.id}">
        ${devIcon(d)}<div class="feed-msg"><div>${esc(d.name)}</div><div class="small muted">${esc(d.ip)}</div></div>
        <div class="bar" style="max-width:120px"><i style="width:${Math.min(100, d.latency / 3)}%"></i></div><span class="lat ${latClass(d.latency)}" style="width:62px;text-align:right">${d.latency} ms</span></div>`).join("") || '<div class="empty">No latency data yet</div>'}
    </div>
  </div>`;
};

function quickCard(d) {
  const a = d.adapters || [];
  let acts = "";
  if (a.includes("kasa")) acts = `<button class="btn sm" data-act="quick" data-id="${d.id}" data-key="kasa" data-action="power" data-params='${attr({ on: true })}'>${ic("power", 13)} On</button>
    <button class="btn sm" data-act="quick" data-id="${d.id}" data-key="kasa" data-action="power" data-params='${attr({ on: false })}'>Off</button>`;
  else if (a.includes("sonos")) acts = `<button class="btn sm" data-act="quick" data-id="${d.id}" data-key="sonos" data-action="play">${ic("play", 13)}</button>
    <button class="btn sm" data-act="quick" data-id="${d.id}" data-key="sonos" data-action="pause">${ic("pause", 13)}</button>
    <button class="btn sm" data-act="quick" data-id="${d.id}" data-key="sonos" data-action="next">${ic("next", 13)}</button>`;
  else if (a.includes("samsung")) acts = `<button class="btn sm" data-act="quick" data-id="${d.id}" data-key="samsung" data-action="key" data-params='${attr({ key: "voldown" })}'>${ic("minus", 13)}</button>
    <button class="btn sm" data-act="quick" data-id="${d.id}" data-key="samsung" data-action="key" data-params='${attr({ key: "mute" })}'>${ic("volx", 13)}</button>
    <button class="btn sm" data-act="quick" data-id="${d.id}" data-key="samsung" data-action="key" data-params='${attr({ key: "volup" })}'>${ic("plus", 13)}</button>
    <button class="btn sm danger" data-act="quick" data-id="${d.id}" data-key="samsung" data-action="key" data-params='${attr({ key: "power" })}' data-confirm="Turn the TV off?">${ic("power", 13)}</button>`;
  else acts = `<button class="btn sm" data-act="open" data-id="${d.id}" data-tab="controls">${ic("zap", 13)} Open controls</button>`;
  return `<div class="quick-card"><div class="top" data-act="open" data-id="${d.id}" data-tab="controls">${devIcon(d)}<div><div class="nm">${esc(d.name)}</div><div class="small muted">${esc(typeLabel(d.type))} · ${esc(d.ip)}</div></div></div><div class="acts">${acts}</div></div>`;
}

const EV_ICON = { device_new: ["alert", "warn"], device_offline: ["power", ""], device_online: ["check", "ok"], scan: ["scan", ""], action: ["zap", "ok"], error: ["alert", "error"], device_ip: ["link", ""], tool: ["terminal", ""], device_forget: ["trash", ""] };
function feedItems(evs) {
  if (!evs.length) return '<div class="empty">Nothing yet</div>';
  return evs.map((e) => {
    const [icn, cls] = EV_ICON[e.kind] || ["info", ""];
    const d = e.device && byId(e.device);
    return `<div class="feed-item"><div class="feed-ic ${e.level === "error" ? "error" : e.level === "warn" ? "warn" : cls}">${ic(icn, 14)}</div>
      <div class="feed-msg">${esc(e.message)}${d ? ` <a href="#/${ui.page}/d/${d.id}" class="small">open</a>` : ""}</div><div class="feed-time" title="${fmtTime(e.ts)}">${ago(e.ts)}</div></div>`;
  }).join("");
}

/* ---------------------------------------------------------------- devices */
function filteredDevices() {
  const f = ui.filter, q = f.q.trim().toLowerCase();
  let list = S.devices.filter((d) => (f.type === "all" || d.type === f.type) && (f.status === "all" || (f.status === "online") === !!d.online));
  if (q) list = list.filter((d) => [d.name, d.ip, d.mac, d.vendor, d.hostname, d.type, typeLabel(d.type), d.classification?.model, d.classification?.manufacturer, ...(d.tags || [])]
    .some((x) => String(x || "").toLowerCase().includes(q)));
  const key = {
    ip: (d) => ipNum(d.ip), name: (d) => (d.name || "").toLowerCase(), type: (d) => TYPE_ORDER.indexOf(d.type),
    latency: (d) => d.latency ?? 1e9, seen: (d) => -(d.lastSeen || 0), vendor: (d) => (d.vendor || d.classification?.manufacturer || "~").toLowerCase(),
  }[f.sort];
  return list.sort((a, b) => (key(a) > key(b) ? 1 : key(a) < key(b) ? -1 : 0) * f.dir);
}
PAGE_RENDER.devices = () => {
  const f = ui.filter;
  const counts = {};
  S.devices.forEach((d) => (counts[d.type] = (counts[d.type] || 0) + 1));
  const list = filteredDevices();
  const th = (k, label) => `<th data-act="sort" data-k="${k}">${label}${f.sort === k ? (f.dir > 0 ? " ↑" : " ↓") : ""}</th>`;
  const rows = list.map((d) => `<tr class="click ${d.online ? "" : "off"}" data-act="open" data-id="${d.id}">
      <td><div class="row">${devIcon(d)}<div style="min-width:0"><div class="nm">${esc(d.name)} ${(d.tags || []).map((t) => `<span class="tag">${esc(t)}</span>`).join(" ")}</div>
        <div class="sub">${esc(d.classification?.model || d.hostname || "")}</div></div></div></td>
      <td>${esc(typeLabel(d.type))}${d.classification?.confidence && d.classification.confidence < 50 && !d.typeOverride ? ' <span class="muted small">?</span>' : ""}</td>
      <td class="mono">${esc(d.ip)}</td>
      <td><div class="small">${esc(d.vendor || d.classification?.manufacturer || "")}</div><div class="sub mono">${esc(d.mac || "")}${d.randomMac ? ' <span class="badge" title="Private Wi-Fi address">private</span>' : ""}</div></td>
      <td>${portChips(d.ports, 4)}</td>
      <td><span class="lat ${latClass(d.latency)}">${d.online && d.latency != null ? d.latency + " ms" : d.online ? "—" : "offline"}</span></td>
      <td class="small muted">${ago(d.lastSeen)}</td>
      <td>${(d.adapters || []).filter((a) => a !== "thismac").length ? `<span class="badge accent">${ic("zap", 11)} ${(d.adapters || []).length}</span>` : ""}${findingsFor(d.id).some((x) => x.severity === "high" || x.severity === "medium") ? ` <span class="badge high">${ic("alert", 11)}</span>` : ""}</td>
    </tr>`).join("");
  const cards = list.map((d) => `<div class="dev-card ${d.online ? "" : "off"}" data-act="open" data-id="${d.id}">
      <div class="row">${devIcon(d)}<div style="min-width:0;flex:1"><div class="nm" style="font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(d.name)}</div>
      <div class="small muted">${esc(typeLabel(d.type))}</div></div>${(d.adapters || []).length ? `<span class="badge accent">${ic("zap", 11)}</span>` : ""}</div>
      <div class="row small"><span class="mono">${esc(d.ip)}</span><span class="sp"></span><span class="lat ${latClass(d.latency)}">${d.online ? (d.latency != null ? d.latency + " ms" : "online") : "offline"}</span></div>
      <div class="small muted" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(d.vendor || d.classification?.manufacturer || d.hostname || "Unknown maker")}</div>
      <div>${portChips(d.ports, 5)}</div></div>`).join("");
  return `
    <div class="toolbar">
      <div class="search" style="cursor:auto;width:280px">${ic("search", 15)}<input id="dev-q" class="tag-input" style="flex:1" placeholder="Filter by name, IP, MAC, maker, tag…" value="${esc(f.q)}" data-input="dev-q"></div>
      <div class="seg">${["all", "online", "offline"].map((s) => `<button class="${f.status === s ? "on" : ""}" data-act="status" data-s="${s}">${s[0].toUpperCase() + s.slice(1)}</button>`).join("")}</div>
      <span class="sp"></span>
      <a class="btn sm ghost" href="/api/export.json?t=${TOKEN}" download>${ic("download", 14)} JSON</a>
      <div class="seg"><button class="${f.view === "table" ? "on" : ""}" data-act="view" data-v="table">${ic("list", 14)}</button><button class="${f.view === "grid" ? "on" : ""}" data-act="view" data-v="grid">${ic("grid", 14)}</button></div>
    </div>
    <div class="row wrap mb" style="gap:6px">
      <span class="chip ${f.type === "all" ? "on" : ""}" data-act="filter-type" data-type="all">All <span class="n">${S.devices.length}</span></span>
      ${TYPE_ORDER.filter((t) => counts[t]).map((t) => `<span class="chip ${f.type === t ? "on" : ""}" data-act="filter-type" data-type="${t}"><span style="color:${TYPE_COLOR[t]}">${ic(t, 13)}</span>${esc(typeLabel(t))} <span class="n">${counts[t]}</span></span>`).join("")}
    </div>
    ${!list.length ? `<div class="card empty">${ic("search", 32, 1.5)}<div>No devices match</div></div>` : f.view === "grid" ? `<div class="dev-grid">${cards}</div>` :
      `<div class="card" style="padding:0;overflow:hidden"><table class="tbl"><thead><tr>${th("name", "Device")}${th("type", "Type")}${th("ip", "IP")}${th("vendor", "Maker / MAC")}<th>Ports</th>${th("latency", "Latency")}${th("seen", "Seen")}<th></th></tr></thead><tbody>${rows}</tbody></table></div>`}`;
};

function hostLabel() {
  return (S.posture && S.posture.label) || (S.network && S.network.hostLabel) || "This computer";
}

/* ---------------------------------------------------------------- security */
PAGE_RENDER.security = () => {
  const c = sevCounts();
  const hl = hostLabel();
  const cats = [["all", "All"], ["device", "Devices"], ["router", "Router"], ["host", hl], ["network", "Network"], ["inventory", "Inventory"]];
  const list = S.findings.filter((f) => ui.secCat === "all" || f.category === ui.secCat || (ui.secCat === "host" && f.category === "mac"));
  const p = S.posture || {};
  const checkRows = (p.checks && p.checks.length)
    ? p.checks.map((ch) => [ch.key, ch.label, ch.ok, p.fixFirewall || ""])
    : [
        ["firewall", "Firewall", p.firewall, p.fixFirewall || ""],
        ["stealth", "Stealth mode", p.stealth, ""],
        ["filevault", "FileVault", p.filevault, ""],
        ["sip", "SIP", p.sip, ""],
        ["gatekeeper", "Gatekeeper", p.gatekeeper, ""],
      ].filter(([, , ok]) => ok !== null && ok !== undefined);
  const exposed = (p.listening || []).filter((l) => l.exposed);
  return `<div class="grid" style="grid-template-columns:320px 1fr;align-items:start">
    <div>
      <div class="card"><div class="ring-wrap">${ring(S.score ?? 100, 110, 10)}<div><div class="muted small">Security score</div><div style="font-size:28px;font-weight:700">Grade ${esc(S.grade || "—")}</div>
        <div class="row wrap mt-s" style="gap:5px"><span class="badge high">${c.high} high</span><span class="badge medium">${c.medium} med</span><span class="badge low">${c.low} low</span><span class="badge">${c.info} info</span></div></div></div>
        <p class="small muted" style="margin:14px 0 0">The score drops 15 points per high, 7 per medium and 2 per low finding. Sensei checks open ports, router port forwards, DNS, new and unidentified devices, and this computer's basic protections. It can't look inside other devices for malware.</p></div>
      <div class="card mt"><div class="card-h">${ic("computer", 16)}<h3>${esc(hl)}</h3><span class="sub">${p.updated ? ago(p.updated) : ""}</span></div>
        ${checkRows.map(([k, name, ok, fix]) => {
          const known = ok === true || ok === false;
          const icon = !known ? `<span class="muted">${ic("info", 17)}</span>` : ok ? `<span class="ok-i">${ic("check", 17, 2.5)}</span>` : `<span class="bad-i">${ic("x", 17, 2.5)}</span>`;
          const hint = !known ? "Not checked on this platform" : ok ? "On" : (fix || "Off");
          const copy = (!ok && fix && (fix.startsWith("sudo") || fix.startsWith("csrutil"))) ? `<button class="btn sm" data-act="copy" data-text="${esc(fix)}" title="${esc(fix)}">${ic("copy", 13)} Copy fix</button>` : "";
          return `<div class="check">${icon}<div style="flex:1"><div>${esc(name)}</div><div class="small muted">${esc(hint)}</div></div>${copy}</div>`;
        }).join("")}
        ${exposed.length ? `<hr class="sep"><div class="lbl" style="font-size:11px;color:var(--text-3);font-weight:600;letter-spacing:.05em;text-transform:uppercase;margin-bottom:6px">Open to the network</div>
          ${exposed.map((l) => `<div class="row small" style="padding:4px 0"><span class="port ${RISKY.has(l.port) ? "risk" : ""}">${l.port}</span><span>${esc(l.process)}</span><span class="muted">${esc(l.service)}</span></div>`).join("")}` : ""}
      </div>
    </div>
    <div>
      <div class="row wrap mb" style="gap:6px">${cats.map(([k, l]) => { const n = k === "all" ? S.findings.length : S.findings.filter((f) => f.category === k || (k === "host" && f.category === "mac")).length; return `<span class="chip ${ui.secCat === k ? "on" : ""}" data-act="sec-cat" data-k="${k}">${esc(l)} <span class="n">${n}</span></span>`; }).join("")}</div>
      ${list.map(findingCard).join("") || `<div class="card empty">${ic("shieldok", 40, 1.5)}<h3>Nothing here</h3><div>No findings in this category.</div></div>`}
    </div></div>`;
};
function findingCard(f) {
  const d = f.device && byId(f.device);
  const isCmd = /^(sudo |csrutil )/.test(f.fix);
  let action = "";
  if (f.action?.kind === "ack") action = `<button class="btn sm" data-act="ack" data-id="${f.device}">${ic("check", 13)} ${esc(f.action.label)}</button>`;
  if (f.action?.kind === "adapter") action = `<button class="btn sm ${f.action.danger ? "danger" : ""}" data-act="finding-action" data-f="${esc(f.id)}">${ic("trash", 13)} ${esc(f.action.label)}</button>`;
  return `<div class="finding ${f.severity}"><div class="stripe"></div><div class="body">
    <div class="t"><span class="badge ${f.severity}">${f.severity}</span>${esc(f.title)}</div>
    <div class="d">${esc(f.detail)}</div>
    ${isCmd ? `<div class="pre mt-s">${esc(f.fix)}<button class="btn sm ghost cp" data-act="copy" data-text="${esc(f.fix)}">${ic("copy", 13)}</button></div>` : `<div class="fix"><b>Fix:</b> ${esc(f.fix)}</div>`}
    <div class="acts">${d && !(ui.drawer && ui.drawer.id === d.id) ? `<button class="btn sm ghost" data-act="open" data-id="${d.id}"><span style="color:${TYPE_COLOR[d.type]}">${ic(d.type, 14)}</span> View ${esc(d.name)}</button>` : ""}${action}</div>
  </div></div>`;
}

/* ---------------------------------------------------------------- activity */
PAGE_RENDER.activity = () => {
  const kinds = [["all", "All"], ["device_new", "New devices"], ["device_offline", "Offline"], ["device_online", "Online"], ["action", "Actions"], ["scan", "Scans"], ["error", "Errors"]];
  const evs = S.events.filter((e) => ui.actKind === "all" || e.kind === ui.actKind).slice().reverse();
  const groups = {};
  evs.forEach((e) => { const k = new Date(e.ts * 1000).toDateString(); (groups[k] = groups[k] || []).push(e); });
  return `<div class="row wrap mb" style="gap:6px">${kinds.map(([k, l]) => `<span class="chip ${ui.actKind === k ? "on" : ""}" data-act="act-kind" data-k="${k}">${l}</span>`).join("")}</div>
    ${Object.entries(groups).map(([day, list]) => `<div class="card mb"><div class="card-h"><h3>${esc(day === new Date().toDateString() ? "Today" : day)}</h3><span class="sub">${list.length} events</span></div>
      <div class="feed">${list.map((e) => { const [icn, cls] = EV_ICON[e.kind] || ["info", ""]; const d = e.device && byId(e.device);
        return `<div class="feed-item"><div class="feed-ic ${e.level === "error" ? "error" : e.level === "warn" ? "warn" : cls}">${ic(icn, 14)}</div>
        <div class="feed-msg">${esc(e.message)}${d ? ` · <a href="#/activity/d/${d.id}">${esc(d.name)}</a>` : ""}</div><div class="feed-time">${fmtClock(e.ts)}</div></div>`; }).join("")}</div></div>`).join("") || `<div class="card empty">No events</div>`}`;
};

/* ---------------------------------------------------------------- settings */
PAGE_RENDER.settings = () => {
  const s = S.settings;
  const sw = (k) => `<div class="switch ${s[k] ? "on" : ""}" data-act="setting-toggle" data-k="${k}"></div>`;
  const notif = "Notification" in window ? Notification.permission : "unsupported";
  return `<div class="grid g2" style="align-items:start">
    <div class="card"><div class="card-h">${ic("activity", 16)}<h3>Monitoring</h3></div>
      <div class="check"><div style="flex:1"><div>Background monitoring</div><div class="small muted">Re-scan on a schedule and track who's online while Sensei is running</div></div>${sw("monitoring")}</div>
      <div class="check"><div style="flex:1"><div>Full scan every</div><div class="small muted">Discovery, names, services and ports</div></div>
        <select class="input" style="width:130px" data-change="setting" data-k="scanIntervalMin">${[5, 10, 15, 30, 60].map((m) => `<option value="${m}" ${+s.scanIntervalMin === m ? "selected" : ""}>${m} minutes</option>`).join("")}</select></div>
      <div class="check"><div style="flex:1"><div>Presence checks every</div><div class="small muted">Quick pings for latency and online status</div></div>
        <select class="input" style="width:130px" data-change="setting" data-k="presenceIntervalSec">${[30, 60, 120, 300].map((m) => `<option value="${m}" ${+s.presenceIntervalSec === m ? "selected" : ""}>${m < 60 ? m + " seconds" : m / 60 + " minute" + (m > 60 ? "s" : "")}</option>`).join("")}</select></div>
      <div class="check"><div style="flex:1"><div>Light port fingerprint</div><div class="small muted">Check ~35 common ports on each device during scans</div></div>${sw("quickPorts")}</div>
      <div class="check"><div style="flex:1"><div>Alert on new devices</div><div class="small muted">Browser notification: ${esc(notif)}</div></div>
        ${notif === "default" ? `<button class="btn sm" data-act="notif-perm">Allow</button>` : ""}${sw("notifyNewDevices")}</div>
    </div>
    <div class="card"><div class="card-h">${ic("download", 16)}<h3>Reports & data</h3></div>
      <div class="check"><div style="flex:1"><div>Network report</div><div class="small muted">Devices and findings as a shareable HTML page</div></div><a class="btn sm" href="/api/report.html?t=${TOKEN}">${ic("download", 13)} HTML</a></div>
      <div class="check"><div style="flex:1"><div>Raw export</div><div class="small muted">Everything Sensei knows, as JSON</div></div><a class="btn sm" href="/api/export.json?t=${TOKEN}">${ic("download", 13)} JSON</a></div>
      <div class="check"><div style="flex:1"><div>Vendor database</div><div class="small muted" id="vendor-db">Maps hardware addresses to makers. Update downloads the official IEEE list (~6 MB).</div></div><button class="btn sm" data-act="vendor-update">${ic("refresh", 13)} Update</button></div>
      <div class="check"><div style="flex:1"><div>Shared media</div><div class="small muted">${S.shares && S.shares.length ? S.shares.map((x) => esc(x.file)).join(", ") + " shared on your LAN" : "Nothing shared. Local files you cast are served to the LAN only while shared."}</div></div>
        ${S.shares && S.shares.length ? `<button class="btn sm" data-act="media-stop">Stop sharing</button>` : ""}</div>
      <div class="check"><div style="flex:1"><div>Reset Sensei</div><div class="small muted">Forget all devices, names, tags and history, then re-scan</div></div><button class="btn sm danger" data-act="reset">Reset</button></div>
    </div>
    <div class="card" style="grid-column:1/-1"><div class="card-h">${ic("info", 16)}<h3>How Sensei works</h3></div>
      <div class="small muted" style="columns:2;column-gap:32px">
      <p><b style="color:var(--text)">Discovery.</b> A ping sweep of ${esc(S.network.cidr || "your subnet")}, the ARP table (hardware addresses), reverse DNS from your router, Bonjour/mDNS service browsing, UPnP/SSDP device descriptions, and a light TCP port check. Device type is inferred from all of that; the evidence is shown on each device.</p>
      <p><b style="color:var(--text)">Control.</b> Samsung TVs (secure WebSocket on port 8002, needs one-time approval on the TV), Sonos (UPnP), AirPlay 1 receivers, DLNA renderers, Roku, TP-Link Kasa plugs, IPP printers and eSCL scanners, and your router's UPnP port forwards. Cloud-only devices (Blink, myQ, Nest, Echo) are identified but can't be controlled locally.</p>
      <p><b style="color:var(--text)">Privacy.</b> Sensei listens only on 127.0.0.1 by default and every API call needs this session's token. Nothing leaves your network except the optional vendor database download. Runtime data lives in <code>data/</code> (gitignored); copy <code>config.example.json</code> to <code>config.json</code> to tune scans and adapters.</p>
      <p><b style="color:var(--text)">Limits.</b> Sensei sees what devices advertise; it can't inspect them for malware. Admin changes to this computer need your password, so Sensei shows the command instead of running it. mDNS is best-effort on Linux (Avahi) and Windows (Bonjour).</p></div></div>
  </div>`;
};

/* ================================================================ map */
PAGE_RENDER.map = () => `<div class="map-wrap" id="map-wrap"><svg id="map-svg"></svg>
  <div class="map-ctrls"><button class="btn icon" data-act="map-zoom" data-z="0.8">${ic("plus", 16)}</button><button class="btn icon" data-act="map-zoom" data-z="1.25">${ic("minus", 16)}</button><button class="btn icon" data-act="map-reset">${ic("refresh", 15)}</button></div>
  <div class="map-legend" id="map-legend"></div></div>`;

function mapLayout() {
  const devs = S.devices.slice();
  const gw = devs.find((d) => d.ip === S.network.gateway) || devs.find((d) => d.type === "router");
  const ext = devs.filter((d) => d !== gw && d.type === "network");
  const rest = devs.filter((d) => d !== gw && d.type !== "network").sort((a, b) => TYPE_ORDER.indexOf(a.type) - TYPE_ORDER.indexOf(b.type) || ipNum(a.ip) - ipNum(b.ip));
  const groups = [];
  rest.forEach((d) => { const g = groups[groups.length - 1]; if (g && g.type === d.type) g.items.push(d); else groups.push({ type: d.type, items: [d] }); });
  const gap = 1.4; // slots of empty space between groups
  const slots = rest.length + groups.length * gap;
  const R = Math.max(300, (slots * 52) / (2 * Math.PI));
  const pos = new Map();
  if (gw) pos.set(gw.id, [0, 0]);
  ext.forEach((d, i) => { const a = -Math.PI / 2 + ((i + 0.5) / ext.length) * Math.PI * 2; pos.set(d.id, [Math.cos(a) * 150, Math.sin(a) * 150]); });
  let slot = 0;
  const labels = [];
  groups.forEach((g) => {
    const start = slot;
    g.items.forEach((d) => { const a = -Math.PI / 2 + (slot / slots) * Math.PI * 2; pos.set(d.id, [Math.cos(a) * R, Math.sin(a) * R]); slot++; });
    const mid = -Math.PI / 2 + ((start + slot - 1) / 2 / slots) * Math.PI * 2;
    labels.push({ type: g.type, n: g.items.length, x: Math.cos(mid) * (R + 62), y: Math.sin(mid) * (R + 62) });
    slot += gap;
  });
  return { gw, ext, rest, pos, labels, R };
}
function initMap() {
  ui.map = { vb: null, layout: null };
  updateMap(true);
  const svg = $("#map-svg");
  let drag = null;
  svg.addEventListener("pointerdown", (e) => { if (e.target.closest(".map-node")) return; drag = { x: e.clientX, y: e.clientY, vb: [...ui.map.vb] }; svg.classList.add("drag"); svg.setPointerCapture(e.pointerId); });
  svg.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const k = ui.map.vb[2] / svg.clientWidth;
    ui.map.vb[0] = drag.vb[0] - (e.clientX - drag.x) * k; ui.map.vb[1] = drag.vb[1] - (e.clientY - drag.y) * k;
    svg.setAttribute("viewBox", ui.map.vb.join(" "));
  });
  svg.addEventListener("pointerup", () => { drag = null; svg.classList.remove("drag"); });
  svg.addEventListener("wheel", (e) => {
    e.preventDefault();
    const r = svg.getBoundingClientRect();
    zoomMap(e.deltaY > 0 ? 1.1 : 0.9, (e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height);
  }, { passive: false });
  svg.addEventListener("mousemove", (e) => {
    const n = e.target.closest(".map-node"), tip = $("#tooltip");
    if (!n) { tip.classList.remove("show"); return; }
    const d = byId(n.dataset.id);
    if (!d) return;
    const fs = findingsFor(d.id).filter((f) => f.severity !== "info");
    tip.innerHTML = `<b>${esc(d.name)}</b><div class="muted">${esc(typeLabel(d.type))} · ${esc(d.ip)}</div><div class="muted">${esc(d.vendor || d.classification?.manufacturer || "")}</div>
      <div>${d.online ? `<span style="color:var(--ok)">● online</span>${d.latency != null ? " · " + d.latency + " ms" : ""}` : '<span class="muted">● offline</span>'}</div>${fs.length ? `<div style="color:var(--warn)">${fs.length} finding${fs.length > 1 ? "s" : ""}</div>` : ""}`;
    tip.style.left = e.clientX + 14 + "px"; tip.style.top = e.clientY + 14 + "px";
    tip.classList.add("show");
  });
  svg.addEventListener("mouseleave", () => $("#tooltip").classList.remove("show"));
}
function zoomMap(f, fx = 0.5, fy = 0.5) {
  const vb = ui.map.vb, svg = $("#map-svg");
  const nw = vb[2] * f, nh = vb[3] * f;
  vb[0] += (vb[2] - nw) * fx; vb[1] += (vb[3] - nh) * fy; vb[2] = nw; vb[3] = nh;
  svg.setAttribute("viewBox", vb.join(" "));
}
function updateMap(reset) {
  const svg = $("#map-svg");
  if (!svg) return;
  const L = mapLayout();
  const ext = L.R + 150;
  if (reset || !ui.map.vb) {
    const aspect = svg.clientWidth / Math.max(1, svg.clientHeight);
    const h = ext * 2, w = Math.max(h * aspect, h);
    ui.map.vb = [-w / 2, -h / 2 + 30, w, h]; // nudge down so the legend doesn't cover the ring
  }
  svg.setAttribute("viewBox", ui.map.vb.join(" "));
  const P = (d) => L.pos.get(d.id) || [0, 0];
  const now = Date.now() / 1000;
  const node = (d, r = 21) => {
    const [x, y] = P(d), c = TYPE_COLOR[d.type] || TYPE_COLOR.unknown;
    const isNew = now - (d.firstSeen || 0) < 86400 && S.events.some((e) => e.kind === "device_new" && e.device === d.id);
    const bad = findingsFor(d.id).some((f) => f.severity === "high" || f.severity === "medium");
    const label = d.name.length > 18 ? d.name.slice(0, 17) + "…" : d.name;
    return `<g class="map-node" data-act="open" data-id="${d.id}" transform="translate(${x.toFixed(1)},${y.toFixed(1)})" opacity="${d.online ? 1 : 0.4}">
      ${isNew ? `<circle r="22" fill="none" stroke="${c}" stroke-width="2" class="newpulse"/>` : ""}
      <circle class="halo" r="${r + 4}" fill="${c}" opacity=".12"/>
      <circle r="${r}" fill="var(--panel-solid)" stroke="${c}" stroke-width="2"/>
      <g transform="translate(-10,-10)" style="color:${c}">${ic(d.type, 20)}</g>
      ${bad ? `<circle cx="${r * 0.72}" cy="${-r * 0.72}" r="5.5" fill="var(--bad)" stroke="var(--panel-solid)" stroke-width="2"/>` : ""}
      <text y="${r + 15}" text-anchor="middle" font-size="11" fill="var(--text-2)">${esc(label)}</text></g>`;
  };
  const gwp = L.gw ? P(L.gw) : [0, 0];
  const edges = [
    ...L.ext.map((d) => { const [x, y] = P(d); return `<line x1="${gwp[0]}" y1="${gwp[1]}" x2="${x}" y2="${y}" stroke="${TYPE_COLOR.network}" stroke-width="2" stroke-dasharray="5 4" opacity=".7"/>`; }),
    ...L.rest.map((d) => { const [x, y] = P(d); const mx = x * 0.55, my = y * 0.55; return `<path d="M${gwp[0]},${gwp[1]} Q${mx * 1.02},${my * 0.98} ${x},${y}" fill="none" stroke="${TYPE_COLOR[d.type] || "#888"}" stroke-width="1" opacity="${d.online ? 0.22 : 0.08}"/>`; }),
  ];
  const internet = L.gw ? `<g transform="translate(0,-${Math.min(105, L.R * 0.34)})"><line x1="0" y1="18" x2="0" y2="${Math.min(105, L.R * 0.34) - 30}" stroke="var(--accent)" stroke-width="2" opacity=".6"/>
    <circle r="18" fill="var(--panel-solid)" stroke="var(--accent)" stroke-width="2"/><g transform="translate(-9,-9)" style="color:var(--accent)">${ic("cloud", 18)}</g>
    <text y="-26" text-anchor="middle" font-size="11" fill="var(--text-2)">Internet${S.router.externalIp ? " · " + esc(S.router.externalIp) : ""}</text></g>` : "";
  svg.innerHTML = `<circle r="${L.R}" fill="none" stroke="var(--border)" stroke-dasharray="2 6"/><circle r="150" fill="none" stroke="var(--border)" stroke-dasharray="2 6"/>
    ${edges.join("")}${internet}
    ${L.labels.map((l) => `<text x="${l.x}" y="${l.y}" text-anchor="middle" dominant-baseline="middle" font-size="12" font-weight="600" fill="${TYPE_COLOR[l.type]}">${esc(typeLabel(l.type))} · ${l.n}</text>`).join("")}
    ${L.ext.map((d) => node(d, 22)).join("")}${L.rest.map((d) => node(d)).join("")}${L.gw ? node(L.gw, 30) : ""}`;
  $("#map-legend").innerHTML = TYPE_ORDER.filter((t) => S.devices.some((d) => d.type === t)).map((t) => `<span><i style="background:${TYPE_COLOR[t]}"></i>${esc(typeLabel(t))}</span>`).join("") +
    `<span><i style="background:var(--bad)"></i>Has findings</span><span class="muted">Scroll to zoom · drag to pan</span>`;
}

/* ================================================================ drawer */
function openDrawer(id, tab = "overview", push = true) {
  const d = byId(id);
  if (!d) return;
  stopPolls();
  ui.drawer = { id, tab };
  $("#drawer").classList.add("show");
  $("#scrim").classList.add("show");
  if (push) history.replaceState(null, "", `#/${ui.page}/d/${id}/${tab}`);
  renderDrawer(true);
}
function closeDrawer(push = true) {
  stopPolls();
  ui.drawer = null;
  $("#drawer").classList.remove("show");
  $("#scrim").classList.remove("show");
  if (push) history.replaceState(null, "", `#/${ui.page}`);
}
function setTab(tab) {
  stopPolls();
  ui.drawer.tab = tab;
  history.replaceState(null, "", `#/${ui.page}/d/${ui.drawer.id}/${tab}`);
  renderDrawer(true);
}
function renderDrawer(full) {
  const d = byId(ui.drawer.id);
  if (!d) { closeDrawer(); return; }
  const tab = ui.drawer.tab;
  const cls = d.classification || {};
  const webPorts = (d.http || []).filter((h) => h.status);
  const tabs = [["overview", "Overview", "info"], ["controls", "Controls", "zap"], ["ports", "Ports", "lock"], ["services", "Services", "globe"], ["activity", "Activity", "activity"], ["tools", "Tools", "terminal"]];
  const nCtl = (d.adapters || []).length;
  const head = `<div class="drawer-h">
    <div class="row" style="align-items:flex-start;gap:14px">${devIcon(d, "lg")}
      <div style="flex:1;min-width:0"><div class="title"><span id="d-name">${esc(d.name)}</span><button class="btn icon ghost sm edit" data-act="rename" title="Rename">${ic("edit", 14)}</button></div>
        <div class="meta">${esc(typeLabel(d.type))}${cls.manufacturer ? " · " + esc(cls.manufacturer) : ""}${cls.model ? " · " + esc(cls.model) : ""}</div>
        <div class="row wrap mt-s" style="gap:6px">${d.online ? `<span class="badge ok">● Online${d.latency != null ? " · " + d.latency + " ms" : ""}</span>` : `<span class="badge">Offline · seen ${ago(d.lastSeen)}</span>`}
          <span class="badge copy mono" data-act="copy" data-text="${esc(d.ip)}">${esc(d.ip)}</span>${d.mac ? `<span class="badge copy mono" data-act="copy" data-text="${esc(d.mac)}">${esc(d.mac)}</span>` : ""}
          ${webPorts.slice(0, 2).map((h) => `<a class="badge accent" href="${esc(h.url)}" target="_blank" rel="noopener">${ic("ext", 11)} ${h.port === 80 || h.port === 443 ? "Web UI" : ":" + h.port}</a>`).join("")}</div></div>
      <button class="btn icon ghost" data-act="close-drawer">${ic("x", 18)}</button></div>
    <div class="tabs">${tabs.map(([k, l, i]) => `<div class="tab ${tab === k ? "on" : ""}" data-act="tab" data-tab="${k}">${ic(i, 14)} ${l}${k === "controls" && nCtl ? ` <span class="badge accent">${nCtl}</span>` : ""}${k === "ports" && d.ports?.length ? ` <span class="badge">${d.ports.length}</span>` : ""}</div>`).join("")}</div></div>`;
  const drawer = $("#drawer");
  if (full || !$(".drawer-body", drawer)) {
    drawer.innerHTML = head + `<div class="drawer-body" id="drawer-body"></div>`;
    renderTab(d, tab);
  } else {
    // Soft refresh: header always; tab body only for passive tabs.
    const body = $("#drawer-body");
    const scroll = body.scrollTop;
    drawer.firstElementChild.outerHTML = head;
    if (["overview", "ports", "services", "activity"].includes(tab) && !body.contains(document.activeElement)) { renderTab(d, tab); body.scrollTop = scroll; }
  }
}
function renderTab(d, tab) {
  const body = $("#drawer-body");
  body.innerHTML = (TAB[tab] || TAB.overview)(d);
  if (tab === "controls") loadControls(d);
}
const TAB = {};
TAB.overview = (d) => {
  const cls = d.classification || {};
  const fs = findingsFor(d.id);
  const kv = [
    ["IP address", `<span class="mono">${esc(d.ip)}</span>`], ["MAC address", d.mac ? `<span class="mono">${esc(d.mac)}</span>${d.randomMac ? ' <span class="badge" title="Phones, tablets and watches use a private, randomized address per Wi-Fi network">private address</span>' : ""}` : '<span class="muted">unknown</span>'],
    ["Maker", esc(d.vendor || cls.manufacturer || "—")], ["Model", esc(cls.model || "—")], ["Hostname", esc(d.fqdn || d.hostname || "—")],
    ["First seen", d.firstSeen ? fmtTime(d.firstSeen) : "—"], ["Last seen", d.lastSeen ? `${fmtTime(d.lastSeen)} (${ago(d.lastSeen)})` : "—"],
  ];
  return `${fs.length ? fs.map(findingCard).join("") : ""}
    <div class="kv">${kv.map(([k, v]) => `<div class="k">${k}</div><div class="v">${v}</div>`).join("")}</div>
    <hr class="sep">
    <label class="lbl">Device type</label>
    <div class="field"><select class="input" data-change="dev-type">${["", ...TYPE_ORDER].map((t) => `<option value="${t}" ${(d.typeOverride || "") === t ? "selected" : ""}>${t ? esc(typeLabel(t)) : `Automatic (${esc(typeLabel(cls.type || "unknown"))})`}</option>`).join("")}</select></div>
    <div class="mt-s small muted">Why Sensei thinks so:</div>
    <div class="ev-list mt-s">${(cls.evidence || []).map((e) => `<div class="ev-row"><span class="badge" style="color:${TYPE_COLOR[e.type]}">${esc(typeLabel(e.type))}</span><span>${esc(e.why)}</span><span class="sp"></span><div class="bar" style="max-width:80px"><i style="width:${e.confidence}%"></i></div></div>`).join("") || '<span class="muted small">No strong signals. Try a deep port scan from the Tools tab.</span>'}</div>
    <hr class="sep">
    <label class="lbl">Tags</label>
    <div class="tags input" style="padding:6px 8px">${(d.tags || []).map((t) => `<span class="tag">${esc(t)}<span class="x" data-act="tag-del" data-t="${esc(t)}">×</span></span>`).join("")}<input class="tag-input" id="tag-in" placeholder="Add tag + Enter" data-key="tag-add"></div>
    <label class="lbl mt">Notes</label>
    <textarea class="input" id="notes" placeholder="Anything worth remembering about this device" data-blur="notes">${esc(d.notes || "")}</textarea>
    <hr class="sep">
    <div class="row wrap">${!d.acknowledged ? `<button class="btn sm" data-act="ack" data-id="${d.id}">${ic("check", 13)} Mark as known</button>` : `<span class="badge ok">${ic("check", 11)} Known device</span>`}
      <span class="sp"></span><button class="btn sm danger" data-act="forget">${ic("trash", 13)} Forget device</button></div>`;
};
TAB.ports = (d) => {
  const ports = d.ports || [];
  const names = {};
  (d.http || []).forEach((h) => (names[h.port] = `${h.status} ${h.server || ""} ${h.title ? "· " + h.title : ""}`));
  return `<div class="row mb"><div class="small muted">${d.deepScanned ? `Deep scan ${ago(d.deepScanned)}` : "From the light fingerprint during scans (~35 common ports)."}</div><span class="sp"></span>
    <button class="btn sm primary" data-act="tool" data-tool="portscan">${ic("scan", 13)} Deep scan (1–1024 + common)</button></div>
    ${ports.length ? `<table class="tbl"><thead><tr><th>Port</th><th>Service</th><th>Notes</th><th></th></tr></thead><tbody>${ports.map((p) => `<tr><td><span class="port ${RISKY.has(p) ? "risk" : ""}">${p}</span></td>
      <td>${esc(PORT_NAMES[p] || "")}</td><td class="small muted">${esc(names[p] || (p === 22 && d.sshBanner ? d.sshBanner : ""))}${RISKY.has(p) ? ' <span class="badge high">risky</span>' : ""}</td>
      <td>${[80, 443, 8080, 8443, 3000, 5000, 8000, 8081, 8083, 9000].includes(p) ? `<a class="btn sm ghost" target="_blank" rel="noopener" href="${p === 443 || p === 8443 ? "https" : "http"}://${esc(d.ip)}:${p}/">${ic("ext", 12)}</a>` : ""}</td></tr>`).join("")}</tbody></table>`
      : `<div class="empty">${ic("lock", 30, 1.5)}<div>No open ports found</div><div class="small">Many phones and smart devices accept no incoming connections. That's good.</div></div>`}
    <div id="tool-out" class="mt"></div>`;
};
const PORT_NAMES = { 21: "FTP", 22: "SSH", 23: "Telnet", 53: "DNS", 80: "HTTP", 139: "NetBIOS", 443: "HTTPS", 445: "SMB file sharing", 548: "AFP", 554: "RTSP video", 631: "IPP printing", 1400: "Sonos", 1883: "MQTT", 3000: "Web (dev)", 3306: "MySQL", 3389: "Remote Desktop", 5000: "AirPlay / UPnP", 5432: "PostgreSQL", 5900: "VNC", 6379: "Redis", 7000: "AirPlay", 8001: "Samsung TV API", 8002: "Samsung TV API (TLS)", 8008: "Google Cast", 8009: "Google Cast", 8060: "Roku", 8080: "HTTP alt", 8443: "HTTPS alt", 9100: "Raw printing", 9197: "DLNA renderer", 9999: "Kasa", 27017: "MongoDB", 62078: "Apple device sync", 41641: "Tailscale", 18789: "OpenClaw", 8081: "HTTP alt", 8083: "HTTP alt", 7676: "Samsung UPnP", 7678: "Samsung UPnP" };
TAB.services = (d) => {
  const sv = d.services || [];
  const up = d.upnpSummary || [];
  return `<div class="card-h"><h3>Bonjour services</h3><span class="sub">${sv.length}</span></div>
    ${sv.length ? sv.map((s) => `<details class="card" style="padding:10px 14px;margin-bottom:8px"><summary style="cursor:pointer" class="row"><b>${esc(SVC_NAMES[s.type] || s.type)}</b><span class="muted small">${esc(s.name)}</span><span class="sp"></span><span class="port">${s.port ?? ""}</span></summary>
      <div class="kv small mt-s"><div class="k">Type</div><div class="v mono">${esc(s.type)}</div><div class="k">Host</div><div class="v mono">${esc(s.host)}</div>
      ${Object.entries(s.txt || {}).slice(0, 30).map(([k, v]) => `<div class="k mono">${esc(k)}</div><div class="v mono">${esc(v === true ? "✓" : v)}</div>`).join("")}</div></details>`).join("") : '<div class="muted small mb">None advertised.</div>'}
    <div class="card-h mt"><h3>UPnP</h3><span class="sub">${up.length}</span></div>
    ${up.length ? up.map((u) => `<div class="card" style="padding:12px 14px;margin-bottom:8px"><div class="kv small">${Object.entries(u).filter(([, v]) => v).map(([k, v]) => `<div class="k">${esc(k)}</div><div class="v ${k === "location" ? "mono" : ""}">${k.toLowerCase().includes("url") || k === "location" ? `<a href="${esc(v)}" target="_blank" rel="noopener">${esc(v)}</a>` : esc(v)}</div>`).join("")}</div></div>`).join("") : '<div class="muted small mb">No UPnP description.</div>'}
    ${(d.upnpServer || []).length ? `<div class="small muted">Server: ${d.upnpServer.map(esc).join(" · ")}</div>` : ""}
    ${(d.http || []).length ? `<div class="card-h mt"><h3>Web servers</h3></div>${d.http.map((h) => `<div class="row small" style="padding:4px 0"><span class="port">${h.port}</span><span>${h.status}</span><span class="muted">${esc(h.server)}</span><span>${esc(h.title)}</span><span class="sp"></span><a href="${esc(h.url)}" target="_blank" rel="noopener">${ic("ext", 12)}</a></div>`).join("")}` : ""}
    ${d.sshBanner ? `<div class="card-h mt"><h3>SSH</h3></div><div class="pre">${esc(d.sshBanner)}</div>` : ""}`;
};
TAB.activity = (d) => {
  const h = d.history || [];
  const lat = h.map((x) => x[2]);
  const strip = h.slice(-120).map((x) => `<i title="${fmtTime(x[0])}" style="flex:1;height:22px;border-radius:2px;background:${x[1] ? "var(--ok)" : "var(--panel-2)"};opacity:${x[1] ? 0.85 : 1}"></i>`).join("");
  const evs = S.events.filter((e) => e.device === d.id).slice(-30).reverse();
  const vals = lat.filter((x) => x != null);
  return `<div class="card"><div class="card-h">${ic("activity", 15)}<h3>Latency</h3><span class="sub">${vals.length ? `avg ${(vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(1)} ms · max ${Math.max(...vals)} ms` : "no samples"}</span></div>
    <div style="height:120px;position:relative">${sparkline(lat, { w: 560, h: 120, color: "#22d3ee" }).replace('class="spark"', 'style="width:100%;height:100%"') || '<div class="empty">Not enough data yet</div>'}</div></div>
    <div class="card mt"><div class="card-h">${ic("clock", 15)}<h3>Presence</h3><span class="sub">${h.length ? `since ${fmtTime(h[Math.max(0, h.length - 120)][0])}` : ""}</span></div>
    <div style="display:flex;gap:2px">${strip || '<span class="muted">No samples</span>'}</div><div class="row small muted mt-s"><span>older</span><span class="sp"></span><span>now</span></div></div>
    <div class="card mt"><div class="card-h">${ic("list", 15)}<h3>Events</h3></div><div class="feed">${feedItems(evs)}</div></div>`;
};
TAB.tools = (d) => `
  <div class="grid g2">
    <button class="btn" data-act="tool" data-tool="ping">${ic("activity", 15)} Ping ×10</button>
    <button class="btn" data-act="tool" data-tool="traceroute">${ic("map", 15)} Traceroute</button>
    <button class="btn" data-act="tool" data-tool="portscan">${ic("scan", 15)} Deep port scan</button>
    <button class="btn" data-act="tool" data-tool="wol" ${d.mac ? "" : "disabled"}>${ic("wake", 15)} Wake-on-LAN</button>
  </div>
  <div class="field mt"><input class="input" id="http-port" placeholder="Port" style="max-width:90px" value="${(d.ports || []).find((p) => [80, 8080, 443, 3000, 5000].includes(p)) || 80}">
    <button class="btn" data-act="tool" data-tool="http">${ic("globe", 15)} HTTP check</button><a class="btn ghost" data-act="open-web">${ic("ext", 14)} Open in browser</a></div>
  <div id="tool-out" class="mt"></div>`;

async function runTool(tool) {
  const d = byId(ui.drawer.id);
  const out = $("#tool-out");
  if (tool === "wol") {
    await api("tools/wol", { method: "POST", body: { mac: d.mac } });
    return toast(`Wake-on-LAN packet sent to ${d.mac}`, "ok");
  }
  const label = { ping: "Pinging", traceroute: "Tracing route", portscan: "Scanning ~1,100 ports (about 15 seconds)", http: "Requesting" }[tool];
  out.innerHTML = `<div class="card"><div class="row">${ic("refresh", 15).replace('class="i"', 'class="i spin"')} ${label}…</div></div>`;
  try {
    const body = { ip: d.ip };
    if (tool === "ping") body.count = 10;
    if (tool === "http") body.port = +$("#http-port").value || 80;
    const r = await api(`tools/${tool}`, { method: "POST", body });
    if (tool === "ping") out.innerHTML = `<div class="card"><div class="card-h"><h3>Ping ${esc(d.ip)}</h3><span class="sub">${r.received}/${r.sent} replies · ${r.loss}% loss</span></div>
      <div class="grid g3"><div><div class="muted small">min</div><b>${r.min ?? "—"} ms</b></div><div><div class="muted small">avg</div><b>${r.avg ?? "—"} ms</b></div><div><div class="muted small">max</div><b>${r.max ?? "—"} ms</b></div></div>
      <div style="height:70px" class="mt">${sparkline(r.samples, { w: 500, h: 70, color: "#7c8cff" }).replace('class="spark"', 'style="width:100%;height:100%"')}</div></div>`;
    if (tool === "traceroute") out.innerHTML = `<div class="card"><div class="card-h"><h3>Route to ${esc(d.ip)}</h3><span class="sub">${r.hops.length} hops</span></div>
      ${r.hops.map((h) => `<div class="row small" style="padding:3px 0"><span class="badge">${h.hop}</span><span class="mono">${esc(h.ip || "*")}</span><span class="sp"></span><span class="lat ${latClass(h.ms)}">${h.ms != null ? h.ms + " ms" : ""}</span></div>`).join("")}</div>`;
    if (tool === "portscan") {
      out.innerHTML = `<div class="card"><div class="card-h"><h3>Open ports</h3><span class="sub">${r.open.length} found</span></div>
        ${r.open.map((p) => `<div class="row small" style="padding:3px 0"><span class="port ${RISKY.has(p.port) ? "risk" : ""}">${p.port}</span><span>${esc(p.service || PORT_NAMES[p.port] || "")}</span></div>`).join("") || '<div class="muted">No open ports</div>'}</div>`;
      scheduleRefresh(100);
    }
    if (tool === "http") out.innerHTML = r.error ? `<div class="card muted">${esc(r.error)}</div>` : `<div class="card"><div class="kv small"><div class="k">URL</div><div class="v"><a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.url)}</a></div>
      <div class="k">Status</div><div class="v">${r.status}</div><div class="k">Server</div><div class="v">${esc(r.server || "—")}</div><div class="k">Title</div><div class="v">${esc(r.title || "—")}</div></div></div>`;
  } catch (e) {
    out.innerHTML = `<div class="card" style="color:var(--bad)">${esc(e.message)}</div>`;
  }
}

/* ================================================================ controls */
const polls = [];
function stopPolls() { while (polls.length) clearInterval(polls.pop()); }
TAB.controls = (d) => {
  const ad = d.adapters || [];
  if (!ad.length) return `<div class="empty">${ic("zap", 36, 1.5)}<h3 style="margin:6px 0">No local controls</h3>
    <div>${["camera", "smarthome", "phone", "wearable", "tablet"].includes(d.type) ? "This kind of device is controlled through its maker's cloud app, not over your local network." : "Sensei doesn't recognise a control protocol on this device. A deep port scan from the Tools tab may reveal more."}</div></div>`;
  return ad.map((k) => `<div class="ctl" id="ctl-${k}"><div class="ctl-h">${ic(ADAPTER_META[k]?.icon || "zap", 16)}<h4>${esc(ADAPTER_META[k]?.label || k)}</h4><span class="sp"></span>
    <button class="btn sm ghost" data-act="ctl-reload" data-key="${k}">${ic("refresh", 13)}</button></div><div class="ctl-b" id="ctlb-${k}"><div class="skeleton" style="width:60%"></div><div class="skeleton mt-s" style="width:40%"></div></div></div>`).join("");
};
const CTX = {};
async function loadControls(d) {
  for (const k of d.adapters || []) loadAdapter(k);
  const live = (d.adapters || []).filter((k) => ["sonos", "airplay", "dlna"].includes(k));
  if (live.length) polls.push(setInterval(() => { if (ui.drawer?.tab === "controls" && !document.hidden) live.forEach((k) => loadAdapter(k, true)); }, 5000));
}
async function loadAdapter(k, quiet = false) {
  const id = ui.drawer?.id;
  const box = $(`#ctlb-${k}`);
  if (!box || !id) return;
  try {
    const info = await api(`device/${id}/adapter/${k}`);
    if (ui.drawer?.id !== id) return;
    CTX[k] = info;
    // Don't clobber a control the user is interacting with.
    if (quiet && box.contains(document.activeElement)) return;
    box.innerHTML = (CTL[k] || (() => `<pre class="pre">${esc(JSON.stringify(info, null, 2))}</pre>`))(info, byId(id));
  } catch (e) {
    if (!quiet) box.innerHTML = `<div class="row" style="color:var(--bad)">${ic("alert", 16)} ${esc(e.message)}</div>`;
  }
}
async function doAction(k, action, params = {}, { confirm, reload = 700, label, raw, headers, id } = {}) {
  id = id || ui.drawer?.id;
  if (confirm && !(await confirmDialog(confirm, label || "This will change the device.", { ok: "Yes, do it", danger: /off|delete|remove|reboot/i.test(confirm) }))) return null;
  try {
    const r = await api(`device/${id}/adapter/${k}/${action}`, { method: "POST", body: raw || params, raw: !!raw, headers });
    if (r && r.note) toast(r.note, "info", 6000);
    if (reload && ui.drawer?.id === id) setTimeout(() => loadAdapter(k, true), reload);
    return r || {};
  } catch (e) {
    toast(e.message, "error", 7000);
    return null;
  }
}
const btn = (k, action, content, { params, cls = "", confirm, title } = {}) =>
  `<button class="${cls || "btn sm"}" data-act="ctl" data-key="${k}" data-action="${action}" ${params ? `data-params='${attr(params)}'` : ""} ${confirm ? `data-confirm="${esc(confirm)}"` : ""} ${title ? `title="${esc(title)}"` : ""}>${content}</button>`;
const rk = (k, key, icon, label, extra = "") => `<button class="rk ${extra}" data-act="ctl" data-key="${k}" data-action="key" data-params='${attr({ key })}'>${icon ? ic(icon, 16) : ""}<span>${label}</span></button>`;
const fmtSec = (s) => { s = Math.round(s || 0); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };
const hms = (t) => { if (!t || t === "NOT_IMPLEMENTED") return 0; const p = t.split(":").map(Number); return p.length === 3 ? p[0] * 3600 + p[1] * 60 + p[2] : 0; };

const CTL = {};
CTL.samsung = (i, d) => {
  const k = "samsung";
  if (!i.online) return `<div class="row wrap"><span class="badge">TV is off or in standby</span><span class="sp"></span>${btn(k, "power_on", `${ic("power", 14)} Turn on (Wake-on-LAN)`, { cls: "btn primary" })}</div>
    <p class="small muted">Wake-on-LAN over Wi-Fi only works if the TV's network standby is enabled.</p>`;
  const pair = i.paired ? `<span class="badge ok">${ic("check", 11)} Paired</span>` : `<span class="badge warn">Not paired</span>`;
  const apps = (i.apps || []).length ? `<div class="app-tiles mt-s">${i.apps.map((a) => `<div class="app-tile" data-act="ctl" data-key="samsung" data-action="launch" data-params='${attr({ appId: a.appId, appType: a.app_type, name: a.name })}' title="${esc(a.name)}">${esc(a.name)}</div>`).join("")}</div>` : "";
  return `<div class="row wrap mb">${pair}<span class="badge">${esc(i.model || "")}</span><span class="badge">${esc(i.resolution || "")}</span><span class="badge">${esc(i.network || "")}</span><span class="sp"></span>
      ${i.paired ? btn(k, "unpair", "Forget pairing", { cls: "btn sm ghost" }) : btn(k, "pair", `${ic("link", 14)} Pair with TV`, { cls: "btn sm primary" })}</div>
    ${!i.paired ? `<div class="banner" style="border-color:rgba(124,140,255,.35);background:rgba(124,140,255,.08)">${ic("info", 18)}<div>The first command shows a prompt on the TV. Press <b>Allow</b> with the TV's remote within 30 seconds. Sensei remembers it afterwards.</div></div>` : ""}
    <div class="row" style="align-items:flex-start;gap:24px;flex-wrap:wrap">
      <div>
        <div class="dpad">
          <button class="u" data-act="ctl" data-key="samsung" data-action="key" data-params='${attr({ key: "up" })}'>${ic("up", 22)}</button>
          <button class="l" data-act="ctl" data-key="samsung" data-action="key" data-params='${attr({ key: "left" })}'>${ic("left", 22)}</button>
          <button class="ok" data-act="ctl" data-key="samsung" data-action="key" data-params='${attr({ key: "enter" })}'>OK</button>
          <button class="r" data-act="ctl" data-key="samsung" data-action="key" data-params='${attr({ key: "right" })}'>${ic("right", 22)}</button>
          <button class="d" data-act="ctl" data-key="samsung" data-action="key" data-params='${attr({ key: "down" })}'>${ic("down", 22)}</button>
        </div>
        <div class="remote mt-s">${rk(k, "back", "back", "Back")}${rk(k, "home", "home", "Home")}${rk(k, "menu", "menu", "Menu")}</div>
      </div>
      <div style="flex:1;min-width:220px">
        <div class="remote">${rk(k, "power", "power", "Power", "power")}${rk(k, "source", "input", "Source")}${rk(k, "info", "info", "Info")}
          ${rk(k, "volup", "plus", "Vol +")}${rk(k, "mute", "volx", "Mute")}${rk(k, "chup", "up", "Ch +")}
          ${rk(k, "voldown", "minus", "Vol −")}${rk(k, "exit", "x", "Exit")}${rk(k, "chdown", "down", "Ch −")}</div>
        <div class="remote mt-s" style="grid-template-columns:repeat(5,1fr);max-width:none">${rk(k, "rewind", "rew", "")}${rk(k, "play", "play", "")}${rk(k, "pause", "pause", "")}${rk(k, "stop", "stop", "")}${rk(k, "ff", "ff", "")}</div>
        <div class="row mt-s" style="gap:6px">${["hdmi1", "hdmi2", "hdmi3", "hdmi4"].map((h) => btn(k, "key", h.toUpperCase().replace("HDMI", "HDMI "), { params: { key: h } })).join("")}</div>
      </div>
    </div>
    <hr class="sep">
    <div class="row"><b>Apps</b><span class="sp"></span>${btn(k, "apps", `${ic("refresh", 13)} ${i.apps?.length ? "Reload" : "Load apps"}`, { cls: "btn sm" })}</div>${apps}
    <hr class="sep">
    <label class="lbl">Open a web page on the TV</label>
    <div class="field"><input class="input" id="f-samsung-url" placeholder="https://…"><button class="btn" data-act="ctl-form" data-key="samsung" data-action="open_url" data-fields="url">${ic("globe", 14)} Open</button></div>
    <label class="lbl mt">Type into the TV's on-screen keyboard</label>
    <div class="field"><input class="input" id="f-samsung-text" placeholder="Search text…"><button class="btn" data-act="ctl-form" data-key="samsung" data-action="text" data-fields="text">${ic("keyboard", 14)} Send</button></div>`;
};
CTL.sonos = (i) => {
  const k = "sonos", t = i.track || {};
  const playing = i.state === "PLAYING" || i.state === "TRANSITIONING";
  const others = (i.groups || []).filter((g) => !g.members.some((m) => m.uuid === i.uuid));
  const myGroup = i.group && i.group.members.length > 1 ? i.group : null;
  return `<div class="np">${t.art ? `<img src="${esc(t.art)}" alt="">` : `<div class="art">${ic("speaker", 30, 1.5)}</div>`}
      <div style="min-width:0;flex:1"><div class="t">${esc(t.title || t.stream || (playing ? "Playing" : "Nothing playing"))}</div><div class="muted">${esc(t.artist || "")}</div><div class="small muted">${esc(t.album || "")}</div>
      <div class="row mt-s small muted"><span class="badge ${playing ? "ok" : ""}">${esc((i.state || "").toLowerCase().replace("_", " "))}</span>${t.position && t.duration && t.duration !== "0:00:00" ? `<span>${esc(t.position)} / ${esc(t.duration)}</span>` : ""}</div></div></div>
    <div class="row mt" style="justify-content:center"><div class="transport">${btn(k, "previous", ic("prev", 16), { cls: "btn" })}${btn(k, playing ? "pause" : "play", ic(playing ? "pause" : "play", 20), { cls: "btn primary" })}${btn(k, "next", ic("next", 16), { cls: "btn" })}</div></div>
    <div class="row mt">${btn(k, "mute", ic(i.mute ? "volx" : "vol", 16), { cls: "btn icon ghost", params: { on: !i.mute }, title: i.mute ? "Unmute" : "Mute" })}
      <input type="range" min="0" max="100" value="${i.volume}" data-change="ctl-range" data-key="sonos" data-action="volume" id="vol-sonos"><span class="mono" style="width:32px;text-align:right">${i.volume}</span></div>
    <hr class="sep">
    <div class="row"><b>Grouping</b><span class="sp"></span><span class="small muted">${i.isCoordinator ? "Group leader" : "Follows " + esc((i.group?.members || []).find((m) => m.uuid === i.group.coordinator)?.name || "")}</span></div>
    ${myGroup ? `<div class="row mt-s small">${myGroup.members.map((m) => `<span class="badge accent">${esc(m.name)}</span>`).join("")}<span class="sp"></span>${btn(k, "leave", "Leave group", { cls: "btn sm" })}</div>` : ""}
    <div class="row wrap mt-s" style="gap:6px">${others.map((g) => { const c = g.members.find((m) => m.uuid === g.coordinator) || g.members[0]; return btn(k, "join", `${ic("link", 13)} Join ${esc(g.members.map((m) => m.name).join(" + "))}`, { params: { coordinatorUuid: c.uuid } }); }).join("") || '<span class="small muted">No other Sonos rooms found.</span>'}</div>
    <hr class="sep">
    <label class="lbl">Play an audio URL (MP3, AAC, radio stream)</label>
    <div class="field"><input class="input" id="f-sonos-url" placeholder="https://…/stream.mp3"><button class="btn" data-act="ctl-form" data-key="sonos" data-action="play_url" data-fields="url">${ic("play", 14)} Play</button></div>
    <div class="small muted mt-s">${esc(i.model || "")} · software ${esc(i.version || "")}</div>`;
};
CTL.airplay = (i) => {
  const k = "airplay";
  const pct = i.duration ? (i.position / i.duration) * 100 : 0;
  return `<div class="row wrap mb"><span class="badge">${esc(i.model || "")}</span><span class="badge">build ${esc(i.os || "")}</span>${i.playing ? `<span class="badge ok">${i.rate ? "Playing" : "Paused"}</span>` : '<span class="badge">Idle</span>'}</div>
    ${i.playing ? `<div class="row"><span class="mono small">${fmtSec(i.position)}</span><input type="range" min="0" max="${Math.round(i.duration)}" value="${Math.round(i.position)}" data-change="ctl-range" data-key="airplay" data-action="seek" id="seek-ap"><span class="mono small">${fmtSec(i.duration)}</span></div>
      <div class="row mt-s" style="justify-content:center"><div class="transport">${btn(k, i.rate ? "pause" : "resume", ic(i.rate ? "pause" : "play", 20), { cls: "btn primary" })}${btn(k, "stop", ic("stop", 16), { cls: "btn" })}</div></div><hr class="sep">` : ""}
    <label class="lbl">Play a video URL</label>
    <div class="field"><input class="input" id="f-airplay-url" placeholder="https://…/video.mp4 (H.264 MP4 or HLS .m3u8)"><button class="btn primary" data-act="ctl-form" data-key="airplay" data-action="play_url" data-fields="url">${ic("play", 14)} Play</button></div>
    <label class="lbl mt">Play a video file from this Mac</label>
    <div class="field"><input class="input" id="f-airplay-path" placeholder="/Users/you/Movies/clip.mp4"><button class="btn" data-act="ctl-form" data-key="airplay" data-action="play_file" data-fields="path" data-confirm="Share this file on your local network while it plays?">${ic("file", 14)} Send</button></div>
    <div class="small muted mt-s">The file is served to your LAN at a private, unguessable address until you stop sharing (Settings) or quit Sensei.</div>
    <label class="lbl mt">Show a photo</label>
    <div class="field"><input type="file" accept="image/jpeg" class="input" id="f-airplay-photo"><button class="btn" data-act="airplay-photo">${ic("image", 14)} Show</button></div>`;
};
CTL.dlna = (i) => {
  const k = "dlna";
  const pos = hms(i.position), du = hms(i.duration);
  return `<div class="row wrap mb"><span class="badge ${i.state === "PLAYING" ? "ok" : ""}">${esc((i.state || "unknown").toLowerCase().replace(/_/g, " "))}</span>${du ? `<span class="small muted">${esc(i.position)} / ${esc(i.duration)}</span>` : ""}</div>
    ${i.error ? `<div class="small" style="color:var(--warn)">${esc(i.error)}</div>` : ""}
    <label class="lbl">Cast a media URL</label>
    <div class="field"><input class="input" id="f-dlna-url" placeholder="http://…/video.mp4, .mp3 or .jpg"><button class="btn primary" data-act="ctl-form" data-key="dlna" data-action="cast" data-fields="url">${ic("play", 14)} Cast</button></div>
    <div class="row mt" style="justify-content:center"><div class="transport">${btn(k, "play", ic("play", 16), { cls: "btn" })}${btn(k, "pause", ic("pause", 16), { cls: "btn" })}${btn(k, "stop", ic("stop", 16), { cls: "btn" })}</div></div>
    ${i.hasVolume && i.volume != null ? `<div class="row mt">${btn(k, "mute", ic(i.mute ? "volx" : "vol", 16), { cls: "btn icon ghost", params: { on: !i.mute } })}<input type="range" min="0" max="100" value="${i.volume}" data-change="ctl-range" data-key="dlna" data-action="volume" id="vol-dlna"><span class="mono">${i.volume}</span></div>` : ""}
    <div class="small muted mt-s">DLNA plays files the device can fetch over plain HTTP. Not all formats are supported by every TV.</div>`;
};
CTL.printer = (i) => {
  const k = "printer";
  const state = i.state || "Unknown";
  const ink = i.ink || [];
  return `<div class="row wrap mb"><span class="badge ${state === "Idle" ? "ok" : state === "Stopped" ? "bad" : "warn"}">${esc(state)}</span>${(i.reasons || []).map((r) => `<span class="badge warn">${esc(r)}</span>`).join("")}
      ${i.accepting === false ? '<span class="badge bad">Not accepting jobs</span>' : ""}<span class="sp"></span>${i.adminUrl ? `<a class="btn sm ghost" href="${esc(i.adminUrl)}" target="_blank" rel="noopener">${ic("ext", 13)} Printer web page</a>` : ""}</div>
    ${i.error ? `<div class="small" style="color:var(--warn)">${esc(i.error)}</div>` : ""}
    ${ink.length ? `<div class="ink">${ink.map((m) => `<div class="ink-row"><span>${esc(m.name)}</span><div class="ink-bar"><i style="width:${Math.max(2, m.level ?? 0)}%;background:${esc(/^#(000000|111827)$/i.test(m.color) ? "var(--text)" : m.color)}"></i></div><span class="mono ${m.level != null && m.level < 15 ? "lat slow" : ""}">${m.level != null && m.level >= 0 ? m.level + "%" : "?"}</span></div>`).join("")}</div>` : '<div class="muted small">Ink levels not reported.</div>'}
    <div class="kv small mt">${[["Model", i.makeModel], ["Firmware", i.firmware], ["Location", i.location], ["Queued jobs", i.queued], ["Status message", i.message]].filter(([, v]) => v || v === 0).map(([a, b]) => `<div class="k">${a}</div><div class="v">${esc(b)}</div>`).join("")}</div>
    ${i.canPrint ? `<div class="row mt">${btn(k, "test_page", `${ic("printer", 14)} Print test page`, { cls: "btn", confirm: "Print a one-page test with colour bars?" })}</div>` : ""}
    ${i.canScan ? `<hr class="sep"><div class="row"><b>Scanner</b><span class="badge ${i.scanner?.state === "Idle" ? "ok" : "warn"}">${esc(i.scanner?.state || "?")}</span>${i.scanner?.adf ? `<span class="small muted">Feeder: ${esc(i.scanner.adf)}</span>` : ""}</div>
      <div class="grid g4 mt-s">
        <select class="input" id="f-printer-format"><option value="pdf">PDF</option><option value="jpg">JPEG</option></select>
        <select class="input" id="f-printer-color"><option value="color">Colour</option><option value="gray">Greyscale</option><option value="bw">Black & white</option></select>
        <select class="input" id="f-printer-resolution"><option>150</option><option selected>300</option><option>600</option></select>
        <select class="input" id="f-printer-source"><option value="platen">Glass</option><option value="adf">Feeder</option></select></div>
      <div class="row mt-s"><button class="btn primary" data-act="ctl-form" data-key="printer" data-action="scan" data-fields="format,color,resolution,source" data-confirm="Start scanning? Put your document on the glass (or in the feeder) first.">${ic("scan", 14)} Scan</button><span class="small muted">Saved to sensei/data/scans</span></div>
      ${(i.scans || []).length ? `<div class="mt-s">${i.scans.map((f) => `<a class="badge accent" style="margin:2px" target="_blank" href="/api/scans/${encodeURIComponent(f)}?t=${TOKEN}">${ic("file", 11)} ${esc(f)}</a>`).join("")}</div>` : ""}` : ""}`;
};
CTL.router = (i) => {
  const k = "router";
  return `<div class="grid g3"><div><div class="muted small">Public IP</div><b class="mono">${esc(i.externalIp || "—")}</b></div><div><div class="muted small">Internet</div><b>${esc(i.status || "—")}</b></div><div><div class="muted small">Up for</div><b>${i.uptime ? dur(i.uptime) : "—"}</b></div></div>
    <hr class="sep"><div class="row"><b>Port forwards</b><span class="badge">${(i.mappings || []).length}</span><span class="sp"></span><a class="btn sm ghost" href="${esc(i.adminUrl)}" target="_blank" rel="noopener">${ic("ext", 13)} Router admin</a></div>
    ${!i.upnp ? '<div class="small muted mt-s">The router does not expose UPnP, so Sensei cannot list forwards. Check its admin page.</div>' :
      (i.mappings || []).length ? `<table class="tbl mt-s"><thead><tr><th>Outside</th><th>Goes to</th><th>Description</th><th></th></tr></thead><tbody>${i.mappings.map((m) => {
        const dv = S.devices.find((x) => x.ip === m.internalClient);
        return `<tr><td><span class="port">${esc(m.protocol)} ${m.externalPort}</span></td><td>${dv ? `<a href="#/${ui.page}/d/${dv.id}">${esc(dv.name)}</a>` : esc(m.internalClient)}:${m.internalPort}</td><td class="small muted">${esc(m.description || "")}</td>
        <td>${btn(k, "delete_mapping", ic("trash", 13), { cls: "btn sm danger", params: { protocol: m.protocol, externalPort: m.externalPort }, confirm: `Remove the ${m.protocol} ${m.externalPort} port forward?` })}</td></tr>`; }).join("")}</tbody></table>` :
      '<div class="small muted mt-s">No UPnP port forwards. Nothing on your network has opened a port to the internet automatically.</div>'}
    <div class="small muted mt">Forwards added manually in the router's admin page aren't visible over UPnP. Removed forwards may come back if the app that created them asks again.</div>`;
};
CTL.kasa = (i) => {
  const k = "kasa";
  return `<div class="row" style="gap:22px"><div class="big-power ${i.on ? "on" : ""}" data-act="ctl" data-key="kasa" data-action="power" data-params='${attr({ on: !i.on })}' ${i.on ? 'data-confirm="Turn off ' + esc(i.alias || "this plug") + '?"' : ""}>${ic("power", 40, 2)}</div>
    <div><div style="font-size:18px;font-weight:700">${esc(i.alias || "Smart plug")}</div><div class="muted">${i.on ? `On${i.onTime ? " for " + dur(i.onTime) : ""}` : "Off"}</div>
    <div class="row mt-s small"><span>Status light</span><div class="switch sm ${i.ledOn ? "on" : ""}" data-act="ctl" data-key="kasa" data-action="led" data-params='${attr({ on: !i.ledOn })}'></div></div></div></div>
    <div class="kv small mt">${[["Model", i.model], ["Firmware", i.firmware], ["Hardware", i.hardware], ["Wi-Fi signal", i.rssi != null ? i.rssi + " dBm" : null]].filter(([, v]) => v).map(([a, b]) => `<div class="k">${a}</div><div class="v">${esc(b)}</div>`).join("")}</div>
    <div class="row mt">${btn(k, "reboot", `${ic("refresh", 13)} Reboot plug`, { cls: "btn sm", confirm: "Reboot the plug? Whatever is plugged in will lose power for a few seconds." })}</div>`;
};
CTL.roku = (i) => {
  const k = "roku";
  return `<div class="row wrap mb"><span class="badge">${esc(i.model || "")}</span><span class="badge">${esc(i.power || "")}</span></div>
    <div class="remote" style="grid-template-columns:repeat(4,1fr);max-width:none">${i.keys.map((x) => `<button class="rk" data-act="ctl" data-key="roku" data-action="key" data-params='${attr({ key: x })}'>${esc(x.replace(/([a-z])([A-Z])/g, "$1 $2"))}</button>`).join("")}</div>
    <hr class="sep"><b>Apps</b><div class="app-tiles mt-s">${(i.apps || []).map((a) => `<div class="app-tile" data-act="ctl" data-key="roku" data-action="launch" data-params='${attr({ appId: a.id })}'>${esc(a.name)}</div>`).join("")}</div>`;
};
CTL.chromecast = (i) => `<div class="kv small">${[["Name", i.name], ["Model", i.model], ["Status", i.status]].map(([a, b]) => `<div class="k">${a}</div><div class="v">${esc(b || "—")}</div>`).join("")}</div><p class="small muted">${esc(i.note)}</p>`;
CTL.thismac = (i) => {
  const rows = (i.listening || []);
  const checks = (i.checks && i.checks.length)
    ? i.checks
    : [["firewall", "Firewall"], ["stealth", "Stealth"], ["filevault", "FileVault"], ["sip", "SIP"], ["gatekeeper", "Gatekeeper"]]
        .map(([k2, l]) => ({ key: k2, label: l, ok: i[k2] }))
        .filter((ch) => ch.ok !== null && ch.ok !== undefined);
  const badges = checks.map((ch) => {
    if (ch.ok !== true && ch.ok !== false) return `<span class="badge">${esc(ch.label)}</span>`;
    return `<span class="badge ${ch.ok ? "ok" : "bad"}">${ic(ch.ok ? "check" : "x", 11, 3)} ${esc(ch.label)}</span>`;
  }).join("");
  const fix = i.fixFirewall;
  return `<div class="row wrap">${badges}</div>
    <div class="card-h mt"><h3>Listening services</h3><span class="sub">${rows.filter((r) => r.exposed).length} open to the network</span></div>
    <table class="tbl"><thead><tr><th>Port</th><th>Process</th><th>Bound to</th><th></th></tr></thead><tbody>${rows.map((r) => `<tr><td><span class="port ${r.exposed && RISKY.has(r.port) ? "risk" : ""}">${r.port}</span></td>
      <td>${esc(r.process)} <span class="muted small">${esc(r.service)}</span></td><td class="mono small">${esc(r.address)}</td><td>${r.exposed ? '<span class="badge warn">network</span>' : '<span class="badge">local only</span>'}</td></tr>`).join("")}</tbody></table>
    ${i.firewall === false && fix ? `<label class="lbl mt">Turn the firewall on</label><div class="pre">${esc(fix)}${/^sudo |^csrutil /.test(fix) ? `<button class="btn sm ghost cp" data-act="copy" data-text="${esc(fix)}">${ic("copy", 13)}</button>` : ""}</div>` : ""}`;
};

/* ================================================================ command palette */
function openPalette() {
  const root = $("#modal-root");
  const items = () => {
    const q = $("#pal-q").value.trim().toLowerCase();
    const acts = [
      { label: "Scan network now", icon: "scan", run: () => startScan() },
      ...PAGES.map((p) => ({ label: `Go to ${p.label}`, icon: p.icon, run: () => go(p.id) })),
      { label: "Download network report", icon: "download", run: () => (location.href = `/api/report.html?t=${TOKEN}`) },
      { label: "Toggle light / dark theme", icon: "sun", run: toggleTheme },
    ];
    const devs = S.devices.map((d) => ({ label: d.name, sub: `${typeLabel(d.type)} · ${d.ip}`, dev: d, run: () => openDrawer(d.id) }));
    const all = [...devs, ...acts];
    return (q ? all.filter((x) => (x.label + " " + (x.sub || "") + " " + (x.dev ? [x.dev.mac, x.dev.vendor, x.dev.hostname].join(" ") : "")).toLowerCase().includes(q)) : all).slice(0, 40);
  };
  root.innerHTML = `<div class="modal-scrim" id="pal-scrim"><div class="palette"><input id="pal-q" placeholder="Search devices, IPs, MACs, or actions…" autocomplete="off"><div class="list" id="pal-list"></div></div></div>`;
  let sel = 0, list = [];
  const draw = () => {
    list = items();
    sel = Math.min(sel, Math.max(0, list.length - 1));
    $("#pal-list").innerHTML = list.map((x, i) => `<div class="it ${i === sel ? "sel" : ""}" data-i="${i}">${x.dev ? devIcon(x.dev) : `<div class="dev-ic" style="background:var(--panel-2)">${ic(x.icon, 16)}</div>`}<div>${esc(x.label)}${x.sub ? `<div class="small muted">${esc(x.sub)}</div>` : ""}</div><span class="r">${x.dev ? "device" : "action"}</span></div>`).join("") || '<div class="empty">No matches</div>';
  };
  const close = () => { root.innerHTML = ""; document.removeEventListener("keydown", key, true); };
  const run = (i) => { const x = list[i]; close(); if (x) x.run(); };
  const key = (e) => {
    if (e.key === "Escape") { e.preventDefault(); close(); }
    else if (e.key === "ArrowDown") { e.preventDefault(); sel = Math.min(sel + 1, list.length - 1); draw(); $(".it.sel")?.scrollIntoView({ block: "nearest" }); }
    else if (e.key === "ArrowUp") { e.preventDefault(); sel = Math.max(sel - 1, 0); draw(); $(".it.sel")?.scrollIntoView({ block: "nearest" }); }
    else if (e.key === "Enter") { e.preventDefault(); run(sel); }
  };
  document.addEventListener("keydown", key, true);
  $("#pal-q").addEventListener("input", () => { sel = 0; draw(); });
  $("#pal-list").addEventListener("click", (e) => { const it = e.target.closest(".it"); if (it) run(+it.dataset.i); });
  $("#pal-scrim").addEventListener("click", (e) => { if (e.target.id === "pal-scrim") close(); });
  draw();
  $("#pal-q").focus();
}

/* ================================================================ actions */
async function startScan() {
  try { const r = await api("scan", { method: "POST" }); if (!r.started) toast("A scan is already running", "info"); else { S.scan = { running: true, progress: 1, label: "Starting" }; renderScanUI(); } }
  catch (e) { toast(e.message, "error"); }
}
async function saveSetting(k, v) {
  S.settings[k] = v;
  try { await api("settings", { method: "POST", body: { [k]: v } }); } catch (e) { toast(e.message, "error"); }
}
function toggleTheme() {
  const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  localStorage.setItem("nm-theme", t);
  saveSetting("theme", t);
  applyTheme();
  if (ui.page === "map") updateMap();
}
async function updateDevice(patch, id = ui.drawer?.id) {
  try { await api(`device/${id}/update`, { method: "POST", body: patch }); scheduleRefresh(50); } catch (e) { toast(e.message, "error"); }
}

const ACTIONS = {
  scan: startScan,
  palette: openPalette,
  theme: toggleTheme,
  nav: (el) => go(el.dataset.page),
  open: (el) => openDrawer(el.dataset.id, el.dataset.tab || "overview"),
  "close-drawer": () => closeDrawer(),
  tab: (el) => setTab(el.dataset.tab),
  "filter-type": (el) => { ui.filter.type = el.dataset.type; if (ui.page !== "devices") go("devices"); else renderPage(true); },
  status: (el) => { ui.filter.status = el.dataset.s; renderPage(true); },
  view: (el) => { ui.filter.view = el.dataset.v; localStorage.setItem("nm-view", el.dataset.v); renderPage(true); },
  sort: (el) => { const k = el.dataset.k; ui.filter.dir = ui.filter.sort === k ? -ui.filter.dir : 1; ui.filter.sort = k; renderPage(true); },
  "sec-cat": (el) => { ui.secCat = el.dataset.k; renderPage(true); },
  "act-kind": (el) => { ui.actKind = el.dataset.k; renderPage(true); },
  copy: (el) => copyText(el.dataset.text),
  "setting-toggle": (el) => { const k = el.dataset.k; saveSetting(k, !S.settings[k]); el.classList.toggle("on"); },
  "notif-perm": async () => { await Notification.requestPermission(); renderPage(true); },
  "vendor-update": async (el) => {
    if (!(await confirmDialog("Update vendor database?", "Downloads the official IEEE manufacturer list (about 6 MB) from standards-oui.ieee.org. Nothing about your network is sent.", { ok: "Download" }))) return;
    el.classList.add("loading"); el.innerHTML = `${ic("refresh", 13).replace('class="i"', 'class="i spin"')} Updating…`;
    try { const r = await api("vendor-db", { method: "POST" }); toast(`Vendor database updated: ${r.entries.toLocaleString()} makers`, "ok"); } catch (e) { toast(e.message, "error"); }
    renderPage(true);
  },
  "media-stop": async () => { await api("media-stop", { method: "POST" }); toast("Stopped sharing", "ok"); scheduleRefresh(50); },
  reset: async () => {
    if (!(await confirmDialog("Reset Sensei?", "This forgets every device, name, tag, note and all history, then re-scans. It can't be undone.", { ok: "Reset everything", danger: true }))) return;
    await api("reset", { method: "POST" }); toast("Reset. Scanning…", "ok");
  },
  rename: async () => {
    const d = byId(ui.drawer.id);
    const span = $("#d-name");
    span.outerHTML = `<input class="input" id="rename-in" value="${esc(d.customName || d.name)}" style="font-size:17px;font-weight:700;max-width:340px">`;
    const inp = $("#rename-in");
    inp.focus(); inp.select();
    const finish = (save) => { if (save) updateDevice({ name: inp.value }); else renderDrawer(true); };
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter") finish(true); if (e.key === "Escape") finish(false); });
    inp.addEventListener("blur", () => finish(true), { once: true });
  },
  "tag-del": (el) => { const d = byId(ui.drawer.id); updateDevice({ tags: (d.tags || []).filter((t) => t !== el.dataset.t) }); },
  ack: (el) => { updateDevice({ acknowledged: true }, el.dataset.id); toast("Marked as known", "ok"); },
  forget: async () => {
    const d = byId(ui.drawer.id);
    if (!(await confirmDialog(`Forget ${d.name}?`, "Its name, tags, notes and history are deleted. If it's still on the network it will reappear as new on the next scan.", { ok: "Forget", danger: true }))) return;
    await api(`device/${d.id}/forget`, { method: "POST" }); closeDrawer(); scheduleRefresh(50);
  },
  tool: (el) => runTool(el.dataset.tool),
  "open-web": () => { const d = byId(ui.drawer.id); const p = +$("#http-port").value || 80; window.open(`${[443, 8443].includes(p) ? "https" : "http"}://${d.ip}:${p}/`, "_blank", "noopener"); },
  "ctl-reload": (el) => loadAdapter(el.dataset.key),
  ctl: async (el) => {
    const params = el.dataset.params ? JSON.parse(el.dataset.params) : {};
    const k = el.dataset.key, action = el.dataset.action;
    if (k === "samsung" && !CTX.samsung?.paired && !["pair", "power_on", "apps"].includes(action)) toast("Check the TV: press Allow on the pop-up", "info", 8000);
    if (action === "pair") toast("Look at the TV and press Allow (you have 45 seconds)", "info", 12000);
    el.classList.add("loading");
    const r = await doAction(k, action, params, { confirm: el.dataset.confirm, reload: action === "key" ? 0 : 700 });
    el.classList.remove("loading");
    if (!r) return;
    if (action === "apps" && r.apps) { CTX.samsung.apps = r.apps; $("#ctlb-samsung").innerHTML = CTL.samsung(CTX.samsung); }
    if (action === "pair") { toast("Paired with the TV", "ok"); loadAdapter("samsung"); }
    if (action === "scan" && r.file) toast(`Scan saved: ${r.file}`, "ok");
    if (action === "test_page") toast("Test page sent to the printer", "ok");
    if (action === "delete_mapping") { toast("Port forward removed", "ok"); scheduleRefresh(100); }
  },
  "ctl-form": async (el) => {
    const k = el.dataset.key, params = {};
    for (const f of el.dataset.fields.split(",")) {
      const inp = $(`#f-${k}-${f}`);
      params[f] = inp ? inp.value.trim() : "";
    }
    if (Object.values(params).some((v) => v === "")) return toast("Fill in the field first", "warn");
    el.classList.add("loading");
    const r = await doAction(k, el.dataset.action, params, { confirm: el.dataset.confirm, label: el.dataset.action === "scan" ? "The scanner will start right away." : undefined });
    el.classList.remove("loading");
    if (r) {
      toast(el.dataset.action === "scan" ? `Scan saved: ${r.file}` : "Sent", "ok");
      if (el.dataset.action === "scan") loadAdapter("printer");
    }
  },
  "airplay-photo": async () => {
    const f = $("#f-airplay-photo").files[0];
    if (!f) return toast("Choose a JPEG first", "warn");
    const r = await doAction("airplay", "photo", {}, { raw: f, headers: { "Content-Type": "image/jpeg" }, reload: 0 });
    if (r) toast("Photo sent", "ok");
  },
  "finding-action": async (el) => {
    const f = S.findings.find((x) => x.id === el.dataset.f);
    if (!f) return;
    const a = f.action;
    if (!(await confirmDialog(f.title, `${a.label}? ${f.fix}`, { ok: a.label, danger: !!a.danger }))) return;
    el.classList.add("loading");
    const r = await doAction(a.adapter, a.action, a.params, { id: a.device, reload: 0 });
    if (r) { toast("Done", "ok"); scheduleRefresh(100); }
    el.classList.remove("loading");
  },
  quick: async (el) => {
    const params = el.dataset.params ? JSON.parse(el.dataset.params) : {};
    el.classList.add("loading");
    const r = await doAction(el.dataset.key, el.dataset.action, params, { id: el.dataset.id, confirm: el.dataset.confirm, reload: 0 });
    el.classList.remove("loading");
    if (r) toast("Done", "ok", 1500);
  },
  "map-zoom": (el) => zoomMap(+el.dataset.z),
  "map-reset": () => updateMap(true),
};

document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-act]");
  if (!el || el.disabled) return;
  if (el.tagName === "A" && el.getAttribute("href") && !el.dataset.act) return;
  const fn = ACTIONS[el.dataset.act];
  if (fn) { e.preventDefault(); e.stopPropagation(); fn(el, e); }
});
document.addEventListener("input", (e) => {
  const el = e.target;
  if (el.dataset.input === "dev-q") { ui.filter.q = el.value; renderPage(true); }
  if (el.dataset.change === "ctl-range") { const s = el.nextElementSibling; if (s && s.classList.contains("mono")) s.textContent = el.dataset.action === "seek" ? fmtSec(el.value) : el.value; }
});
document.addEventListener("change", (e) => {
  const el = e.target;
  const ch = el.dataset.change;
  if (ch === "setting") saveSetting(el.dataset.k, +el.value);
  if (ch === "dev-type") updateDevice({ type: el.value });
  if (ch === "ctl-range") {
    const p = el.dataset.action === "seek" ? { position: +el.value } : { value: +el.value };
    doAction(el.dataset.key, el.dataset.action, p, { reload: 400 });
  }
});
document.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openPalette(); return; }
  const t = e.target;
  if (t.dataset && t.dataset.key === "tag-add" && e.key === "Enter" && t.value.trim()) {
    const d = byId(ui.drawer.id);
    updateDevice({ tags: [...(d.tags || []), t.value.trim()] });
    t.value = "";
  }
  if (e.key === "Escape" && ui.drawer && !$("#modal-root").innerHTML) closeDrawer();
  if (!["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName) && !e.metaKey && !e.ctrlKey && !$("#modal-root").innerHTML) {
    const map = { g: null, d: "dashboard", l: "devices", m: "map", s: "security", a: "activity" };
    if (e.key === "/") { e.preventDefault(); openPalette(); }
    else if (e.key === "r" && !ui.drawer) startScan();
    else if (map[e.key]) go(map[e.key]);
  }
});
document.addEventListener("focusout", (e) => {
  const t = e.target;
  if (t.dataset && t.dataset.blur === "notes" && ui.drawer) {
    const d = byId(ui.drawer.id);
    if (d && (d.notes || "") !== t.value) updateDevice({ notes: t.value });
  }
});

/* ================================================================ live updates */
function connect() {
  const es = new EventSource(`/api/stream?t=${encodeURIComponent(TOKEN)}`);
  es.addEventListener("hello", () => { ui.connected = true; renderChrome(); scheduleRefresh(0); });
  es.addEventListener("state", () => scheduleRefresh());
  es.addEventListener("scan", (e) => {
    const was = S.scan?.running;
    S.scan = JSON.parse(e.data);
    renderScanUI();
    if (ui.page === "dashboard" && !S.devices.length) renderPage(true);
    if (was && !S.scan.running) scheduleRefresh(50);
  });
  es.addEventListener("event", (e) => {
    const ev = JSON.parse(e.data);
    S.events.push(ev);
    if (ev.kind === "device_new" || ev.level === "error") toast(ev.message, ev.level === "error" ? "error" : "warn", 6000);
    if (ui.page === "activity" || ui.page === "dashboard") scheduleRefresh(400);
  });
  es.addEventListener("notify", (e) => {
    const n = JSON.parse(e.data);
    if ("Notification" in window && Notification.permission === "granted") {
      const note = new Notification(n.title, { body: n.body });
      note.onclick = () => { window.focus(); openDrawer(n.device); };
    }
  });
  es.addEventListener("presence", (e) => {
    const lat = JSON.parse(e.data);
    S.devices.forEach((d) => { if (d.id in lat && lat[d.id] != null) { d.latency = lat[d.id]; d.online = true; } });
    if (ui.page === "devices" && !document.activeElement?.closest?.("#view input")) renderPage(true);
  });
  es.onerror = () => { ui.connected = false; renderChrome(); };
}

/* ================================================================ boot */
window.addEventListener("hashchange", onHash);
window.addEventListener("resize", () => { if (ui.page === "map") updateMap(true); });
(async function boot() {
  applyTheme();
  try { S = await api("state"); } catch (e) { toast("Couldn't load state: " + e.message, "error"); }
  applyTheme();
  onHash();
  renderChrome();
  renderPage(false);
  connect();
  setInterval(() => { if (!document.hidden) renderChrome(); }, 30000);
})();
