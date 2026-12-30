/* MMAS Core State, API Client, Security Helpers, Offline Queue & SVG Charts */
"use strict";

const QUEUE_KEY = "mmas_offline_queue_v1";
const SIGNAL_KEY = "mmas_signal_quality_v1";
const LAST_SYNC_KEY = "mmas_last_sync_v1";

const NAV_META = {
  today: { label: "Today", icon: "◷" },
  attendance: { label: "Attendance", icon: "☑" },
  committee: { label: "Committee checks", icon: "✓✓" },
  funds: { label: "Fund approval", icon: "₨" },
  purchases: { label: "Purchases & shops", icon: "▤" },
  ration: { label: "Ration & stock", icon: "▥" },
  menu: { label: "Menu planner", icon: "▦" },
  meals: { label: "Log a meal", icon: "◫" },
  station_report: { label: "Station report", icon: "◪" },
  feedback: { label: "Feedback tablet", icon: "☺" },
  hq_overview: { label: "HQ overview", icon: "◈" },
  audit: { label: "Audit & findings", icon: "⛨" },
  reports: { label: "Reports & targets", icon: "◰" },
  sync: { label: "Sync status", icon: "⇅" },
};

const state = {
  meta: null,
  token: null, // Strictly in JS memory only — NEVER stored in localStorage/sessionStorage
  user: null,
  view: "signin",
  kioskMode: false,
  drawerOpen: false,
  selectedStation: "S11",
  // Cached view states
  subTabs: {
    attendance: "daily",
    committee: "corrections",
    purchases: "new",
    ration: "stock",
    reports: "targets",
    station_report: "generate",
  },
  selectedWeek: "2026-12-21",
  attDate: "2026-12-29",
  mealDate: "2026-12-29",
  mealSlot: "lunch",
  editingMealId: null,
  mealPhoto: "",
  purchasePhoto: "",
  reportProofName: "",
  reportProofData: "",
  menuResult: null,
  menuSavedStatus: null,
  menuDirty: false,
  menuParams: {
    station_id: "S11",
    week_start: "2026-12-21",
    target_calories: 2800,
    budget_per_day: 450,
    location_importance: "balanced",
    activity_profile: "standard",
    weather_mode: "normal",
    exclude_beef: false,
    exclude_mutton: false,
    excluded_allergens: [],
  },
  feedbackThankYou: false,
  feedbackMeal: "lunch",
  feedbackStation: "S11",
  ratedMeals: { breakfast: false, lunch: false, dinner: false },
  signalQuality: localStorage.getItem(SIGNAL_KEY) || "weak",
  lastSync: localStorage.getItem(LAST_SYNC_KEY) || "Yesterday 18:40",
};

function esc(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmtRs(n) {
  const num = Math.round(Number(n) || 0);
  return "Rs " + num.toLocaleString("en-PK");
}

function fmtShortDate(iso) {
  if (!iso) return "";
  try {
    const d = new Date(iso + "T00:00:00Z");
    return d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
  } catch {
    return iso;
  }
}

function shiftDate(iso, deltaDays) {
  try {
    const d = new Date((iso || "2026-12-21") + "T00:00:00Z");
    d.setUTCDate(d.getUTCDate() + deltaDays);
    return d.toISOString().slice(0, 10);
  } catch {
    return iso || "2026-12-21";
  }
}

function snapWeekMonday(iso) {
  try {
    const d = new Date((iso || "2026-12-21") + "T00:00:00Z");
    const dow = d.getUTCDay(); // 0=Sun,1=Mon..6=Sat
    const diff = dow === 0 ? -6 : 1 - dow;
    d.setUTCDate(d.getUTCDate() + diff);
    return d.toISOString().slice(0, 10);
  } catch {
    return "2026-12-21";
  }
}

function fmtWeekRange(wk) {
  if (!wk || wk === "all") return "All weeks";
  const end = shiftDate(wk, 6);
  try {
    const d1 = new Date(wk + "T00:00:00Z");
    const d2 = new Date(end + "T00:00:00Z");
    const m1 = d1.toLocaleDateString("en-GB", { month: "short", timeZone: "UTC" });
    const m2 = d2.toLocaleDateString("en-GB", { month: "short", timeZone: "UTC" });
    const y2 = d2.getUTCFullYear();
    if (d1.getUTCFullYear() === d2.getUTCFullYear() && m1 === m2) {
      return `${d1.getUTCDate()}–${d2.getUTCDate()} ${m1} ${y2}`;
    }
    return `${d1.getUTCDate()} ${m1}–${d2.getUTCDate()} ${m2} ${y2}`;
  } catch {
    return `${wk} to ${end}`;
  }
}

function setSelectedWeek(wk) {
  const prevSelected = state.selectedWeek;
  if (wk === "all") {
    state.selectedWeek = "all";
    return;
  }
  const mon = snapWeekMonday(wk);
  state.selectedWeek = mon;
  state.menuParams.week_start = mon;
  if (mon !== prevSelected) {
    state.menuResult = null;
    state.menuSavedStatus = null;
    state.menuDirty = false;
  }
  const curWk = state.meta?.current_week_start || "2026-12-28";
  const today = state.meta?.today || "2026-12-29";
  const end = shiftDate(mon, 6);
  // Keep daily pickers inside the selected week
  const targetDay = mon === curWk ? today : end;
  if (state.attDate < mon || state.attDate > end) state.attDate = targetDay;
  if (state.mealDate < mon || state.mealDate > end) state.mealDate = targetDay;
}

function renderWeekFilterBar(activeWk = state.selectedWeek, opts = {}) {
  const prevWk = state.meta?.previous_week_start || "2026-12-21";
  const curWk = state.meta?.current_week_start || "2026-12-28";
  const nextWk = state.meta?.next_week_start || shiftDate(curWk, 7);
  const isAll = activeWk === "all";
  const safeWk = isAll ? prevWk : snapWeekMonday(activeWk || prevWk);
  const avail = state.meta?.available_weeks || [
    { week_start: nextWk, week_end: shiftDate(nextWk, 6), tag: "Next week", status: "upcoming", has_data: false },
    { week_start: curWk, week_end: shiftDate(curWk, 6), tag: "Current week", status: "in_progress", has_data: false },
    { week_start: prevWk, week_end: shiftDate(prevWk, 6), tag: "Previous week", status: "complete", has_data: true },
  ];
  const hasSelectedInAvail = isAll || avail.some((w) => w.week_start === safeWk);
  const listForSelect = hasSelectedInAvail
    ? avail
    : [{ week_start: safeWk, week_end: shiftDate(safeWk, 6), tag: safeWk > curWk ? "Future week" : "Selected week", status: safeWk > curWk ? "upcoming" : "empty", has_data: false }, ...avail];
  const optsHtml = listForSelect.map((w) => {
    const badge = w.status === "complete"
      ? "Complete"
      : w.status === "in_progress"
        ? "In progress"
        : w.status === "upcoming"
          ? (w.has_menu ? "Menu saved" : "Upcoming")
          : (w.has_data ? "Recorded" : (w.has_menu ? "Menu saved" : "No entries"));
    return `<option value="${esc(w.week_start)}" ${(!isAll && safeWk === w.week_start) ? "selected" : ""}>${esc(w.tag)}: ${esc(fmtWeekRange(w.week_start))} · ${badge}</option>`;
  }).join("");
  const statusLabel = isAll
    ? "Showing all weeks"
    : safeWk === prevWk
      ? "Complete week (Mon–Sun)"
      : safeWk === curWk
        ? "In progress (live week)"
        : safeWk === nextWk || safeWk > curWk
          ? "Upcoming week"
          : "Past week";
  const statusCls = isAll ? "slate" : (safeWk === prevWk ? "green" : (safeWk === curWk ? "amber" : (safeWk > curWk ? "teal" : "slate")));
  return `
    <div class="week-bar" data-week-bar="1">
      <div class="week-bar-left">
        <button type="button" class="week-btn ${!isAll && safeWk === prevWk ? "active" : ""}" data-wk-pick="${esc(prevWk)}">Previous week</button>
        <button type="button" class="week-btn ${!isAll && safeWk === curWk ? "active" : ""}" data-wk-pick="${esc(curWk)}">Current week</button>
        ${opts.showNext ? `<button type="button" class="week-btn ${!isAll && safeWk === nextWk ? "active" : ""}" data-wk-pick="${esc(nextWk)}">Next week</button>` : ""}
        ${opts.allowAll ? `<button type="button" class="week-btn ${isAll ? "active" : ""}" data-wk-pick="all">All weeks</button>` : ""}
        <div class="week-step-group" role="group" aria-label="Step week">
          <button type="button" class="week-step-btn" data-wk-step="-7" title="One week earlier">‹</button>
          <span class="week-range-label tabular">${esc(fmtWeekRange(isAll ? "all" : safeWk))}</span>
          <button type="button" class="week-step-btn" data-wk-step="7" title="One week later">›</button>
        </div>
      </div>
      <div class="week-bar-right">
        <span class="st-text st-${statusCls}">${esc(statusLabel)}</span>
        <select class="week-select" data-wk-select="1" aria-label="Select week">${optsHtml}</select>
        ${opts.hideDatePicker ? "" : `<span class="subtle" style="font-size:11.5px;white-space:nowrap;">Week of</span><input type="date" class="week-date" data-wk-date="1" value="${esc(safeWk)}" title="Pick any date to jump to its Monday–Sunday week" aria-label="Jump to week containing date">`}
      </div>
    </div>
  `;
}

function bindWeekFilterBar(root, onChange, opts = {}) {
  const bar = root?.querySelector('[data-week-bar="1"]');
  if (!bar) return;
  const apply = (wk) => {
    setSelectedWeek(wk);
    if (typeof onChange === "function") onChange(state.selectedWeek);
  };
  bar.querySelectorAll("[data-wk-pick]").forEach((btn) => {
    btn.onclick = () => apply(btn.getAttribute("data-wk-pick"));
  });
  bar.querySelectorAll("[data-wk-step]").forEach((btn) => {
    btn.onclick = () => {
      const base = state.selectedWeek === "all" ? (state.meta?.previous_week_start || "2026-12-21") : state.selectedWeek;
      const delta = Number(btn.getAttribute("data-wk-step") || 0);
      apply(shiftDate(base, delta));
    };
  });
  const sel = bar.querySelector('[data-wk-select="1"]');
  if (sel) sel.onchange = (e) => apply(e.target.value);
  const dtInput = bar.querySelector('[data-wk-date="1"]');
  if (dtInput) dtInput.onchange = (e) => {
    const val = e.target.value;
    if (!val || !/^\d{4}-\d{2}-\d{2}$/.test(val)) return;
    if (typeof opts.onDatePick === "function") {
      opts.onDatePick(val);
      return;
    }
    apply(snapWeekMonday(val));
  };
  if (opts.onAfterBind) opts.onAfterBind(bar);
}

function toast(msg, kind = "ok") {
  const root = document.getElementById("toast-root");
  if (!root) return;
  const el = document.createElement("div");
  el.className = "toast " + kind;
  el.textContent = msg;
  root.appendChild(el);
  setTimeout(() => { el.remove(); }, 4200);
}

function openModal(title, subtitle, bodyHtml) {
  const root = document.getElementById("modal-root");
  if (!root) return;
  root.innerHTML = `
    <div class="modal-overlay" id="active-modal-overlay">
      <div class="modal-box" role="dialog" aria-modal="true">
        <div class="modal-head">
          <div>
            <h2 style="font-size:17px;font-weight:700;">${esc(title)}</h2>
            ${subtitle ? `<p class="subtle" style="margin-top:3px;">${esc(subtitle)}</p>` : ""}
          </div>
          <button type="button" class="btn btn-secondary btn-sm" id="modal-close-btn">Close</button>
        </div>
        <div id="modal-body">${bodyHtml}</div>
      </div>
    </div>
  `;
  document.getElementById("modal-close-btn").onclick = closeModal;
  document.getElementById("active-modal-overlay").addEventListener("click", (e) => {
    if (e.target.id === "active-modal-overlay") closeModal();
  });
}

function closeModal() {
  const root = document.getElementById("modal-root");
  if (root) root.innerHTML = "";
}

async function api(url, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (state.token) headers["Authorization"] = "Bearer " + state.token;
  if (opts.body && typeof opts.body === "object") {
    headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(opts.body);
  }
  const resp = await fetch(url, { ...opts, headers });
  let data = null;
  try { data = await resp.json(); } catch { data = {}; }
  if (!resp.ok) {
    const err = new Error((data && data.error) || `Request failed (${resp.status})`);
    err.status = resp.status;
    err.data = data;
    throw err;
  }
  return data;
}

// Offline queue helpers (non-secret operational drafts only)
function getQueue() {
  try { return JSON.parse(localStorage.getItem(QUEUE_KEY) || "[]"); } catch { return []; }
}
function saveQueue(q) {
  localStorage.setItem(QUEUE_KEY, JSON.stringify(q));
}
function enqueueOffline(entry) {
  const q = getQueue();
  q.push({
    local_uuid: "uuid-" + Date.now() + "-" + Math.random().toString(16).slice(2, 6),
    station_id: state.user?.station_id || state.selectedStation || "S11",
    device_id: "DEV-" + (state.user?.station_id || "S11") + "-01",
    entered_at: new Date().toISOString(),
    ...entry,
  });
  saveQueue(q);
}

// Custom SVG rating faces (Workflow 12)
function ratingFaceSvg(rating, size = 44) {
  const colors = { 1: "#f87171", 2: "#fb923c", 3: "#fbbf24", 4: "#a3e635", 5: "#4ade80" };
  const mouths = {
    1: "M 15 35 Q 24 27 33 35",
    2: "M 16 33 Q 24 29 32 33",
    3: "M 16 32 L 32 32",
    4: "M 16 29 Q 24 35 32 29",
    5: "M 14 28 Q 24 38 34 28",
  };
  return `<svg width="${size}" height="${size}" viewBox="0 0 48 48" aria-hidden="true">
    <circle cx="24" cy="24" r="21" fill="${colors[rating]}" stroke="rgba(15,23,42,0.18)" stroke-width="1.5"/>
    <circle cx="17" cy="19" r="2.6" fill="#0f172a"/>
    <circle cx="31" cy="19" r="2.6" fill="#0f172a"/>
    <path d="${mouths[rating]}" fill="none" stroke="#0f172a" stroke-width="2.6" stroke-linecap="round"/>
  </svg>`;
}

// Inline SVG Charts for Intelligent Menu Planner (Workflow 10)
function renderMacroBarSvg(macroPct) {
  const p = Number(macroPct.protein || 20);
  const c = Number(macroPct.carbs || 55);
  const f = Number(macroPct.fat || 25);
  const sum = Math.max(1, p + c + f);
  const pw = (p / sum) * 280;
  const cw = (c / sum) * 280;
  const fw = 280 - pw - cw;
  return `
    <svg viewBox="0 0 280 54" style="width:100%;height:auto;display:block;" aria-label="Macro split">
      <rect x="0" y="6" width="${pw}" height="20" rx="3" fill="#0f766e"/>
      <rect x="${pw}" y="6" width="${cw}" height="20" fill="#2563eb"/>
      <rect x="${pw + cw}" y="6" width="${fw}" height="20" rx="3" fill="#d97706"/>
      <text x="0" y="44" font-size="11" fill="#0f766e" font-weight="700">Protein ${p}%</text>
      <text x="95" y="44" font-size="11" fill="#2563eb" font-weight="700">Carbs ${c}%</text>
      <text x="195" y="44" font-size="11" fill="#b45309" font-weight="700">Fat ${f}%</text>
    </svg>`;
}

function renderCalorieChartSvg(dailyTotals, target) {
  const lo = target * 0.88;
  const hi = target * 1.12;
  const maxV = Math.max(hi * 1.08, ...dailyTotals.map((d) => d.calories));
  const minV = Math.min(lo * 0.88, ...dailyTotals.map((d) => d.calories));
  const range = Math.max(200, maxV - minV);
  const y = (v) => 110 - ((v - minV) / range) * 92;
  const bars = dailyTotals.map((d, i) => {
    const x = 14 + i * 38;
    const by = y(d.calories);
    const bh = Math.max(4, 114 - by);
    const fill = d.cal_within_12 ? "#0f766e" : "#d97706";
    return `<rect x="${x}" y="${by}" width="24" height="${bh}" rx="3" fill="${fill}" opacity="0.9"/>
      <text x="${x + 12}" y="128" font-size="10" text-anchor="middle" fill="#475569">${esc(d.day)}</text>`;
  }).join("");
  return `
    <svg viewBox="0 0 288 134" style="width:100%;height:auto;display:block;" aria-label="Calories vs target band">
      <rect x="8" y="${y(hi)}" width="272" height="${Math.max(4, y(lo) - y(hi))}" fill="#0f766e" opacity="0.11"/>
      <line x1="8" y1="${y(target)}" x2="280" y2="${y(target)}" stroke="#0f172a" stroke-dasharray="4 3" stroke-width="1"/>
      ${bars}
    </svg>`;
}

function renderCostChartSvg(dailyTotals, budget) {
  const maxV = Math.max(budget * 1.18, ...dailyTotals.map((d) => d.cost_rs));
  const y = (v) => 112 - (v / Math.max(1, maxV)) * 96;
  const bars = dailyTotals.map((d, i) => {
    const x = 14 + i * 38;
    const by = y(d.cost_rs);
    const bh = Math.max(4, 114 - by);
    const fill = d.cost_rs <= budget ? "#15803d" : "#dc2626";
    return `<rect x="${x}" y="${by}" width="24" height="${bh}" rx="3" fill="${fill}" opacity="0.88"/>
      <text x="${x + 12}" y="128" font-size="10" text-anchor="middle" fill="#475569">${esc(d.day)}</text>`;
  }).join("");
  return `
    <svg viewBox="0 0 288 134" style="width:100%;height:auto;display:block;" aria-label="Cost vs budget">
      <line x1="8" y1="${y(budget)}" x2="280" y2="${y(budget)}" stroke="#b91c1c" stroke-dasharray="4 3" stroke-width="1.2"/>
      ${bars}
      <text x="278" y="${Math.max(12, y(budget) - 4)}" font-size="9.5" text-anchor="end" fill="#b91c1c" font-weight="700">Cap Rs ${budget}</text>
    </svg>`;
}

// Navigation & Shell
function navigate(view) {
  state.view = view;
  state.drawerOpen = false;
  renderApp();
}

function switchUser() {
  state.token = null;
  state.user = null;
  state.kioskMode = false;
  state.view = "signin";
  state.drawerOpen = false;
  state.menuResult = null;
  state.menuSavedStatus = null;
  state.menuDirty = false;
  state.editingMealId = null;
  state.mealPhoto = "";
  state.purchasePhoto = "";
  state.reportProofName = "";
  state.reportProofData = "";
  state.feedbackThankYou = false;
  state.ratedMeals = { breakfast: false, lunch: false, dinner: false };
  state.subTabs = {
    attendance: "daily",
    committee: "corrections",
    purchases: "new",
    ration: "stock",
    reports: "targets",
    station_report: "generate",
  };
  renderApp();
}

async function refreshMeta() {
  try {
    state.meta = await api("/api/meta");
  } catch {
    // Keep existing meta if refresh temporarily fails
  }
}

function renderShell(contentHtml) {
  const allowed = state.user?.allowed_views || [];
  const qLen = getQueue().length;
  const stationObj = state.meta?.stations?.find((s) => s.id === state.user?.station_id);
  const navHtml = allowed.map((v) => {
    const m = NAV_META[v] || { label: v, icon: "•" };
    const badge = v === "sync" && qLen > 0 ? `<span class="nav-badge">${qLen}</span>` : "";
    return `<button type="button" class="nav-item ${state.view === v ? "active" : ""}" data-nav="${esc(v)}">
      <span class="nav-icon">${m.icon}</span>
      <span>${esc(m.label)}</span>
      ${badge}
    </button>`;
  }).join("");

  const viewTitle = NAV_META[state.view]?.label || "MMAS";
  return `
    <div class="shell">
      <div class="backdrop ${state.drawerOpen ? "open" : ""}" id="drawer-backdrop"></div>
      <aside class="sidebar ${state.drawerOpen ? "open" : ""}" id="sidebar">
        <div class="brand">
          <div class="brand-row">
            <div class="brand-mark">M</div>
            <div>
              <div class="brand-title">MMAS</div>
              <div class="brand-sub">Mess Management &amp; Audit</div>
            </div>
          </div>
        </div>
        <nav class="nav-list" aria-label="Main navigation">${navHtml}</nav>
        <div class="sidebar-foot">
          <div class="user-name">${esc(state.user?.name)}</div>
          <div class="user-meta">${esc(state.user?.role_label)}${stationObj ? " · " + esc(stationObj.id) : ""}</div>
          <button type="button" class="switch-btn" id="switch-user-btn">Switch user</button>
        </div>
      </aside>
      <div class="main-wrap">
        <header class="topbar">
          <div class="topbar-left">
            <button type="button" class="menu-toggle" id="menu-toggle-btn" aria-label="Toggle menu">☰</button>
            <div class="topbar-title">${esc(viewTitle)}</div>
          </div>
          <div class="topbar-right">
            <span class="topbar-role">${esc(state.user?.role_label)}</span>
            ${stationObj ? `<span>${esc(stationObj.name)}</span>` : `<span>All ${state.meta?.stations?.length || 23} DES stations</span>`}
            <span>${esc(fmtShortDate(state.meta?.today || "2026-12-29"))}</span>
          </div>
        </header>
        <main class="content" id="view-root">${contentHtml}</main>
      </div>
    </div>
  `;
}

function bindShellEvents() {
  document.querySelectorAll("[data-nav]").forEach((btn) => {
    btn.onclick = () => navigate(btn.getAttribute("data-nav"));
  });
  const sw = document.getElementById("switch-user-btn");
  if (sw) sw.onclick = switchUser;
  const mt = document.getElementById("menu-toggle-btn");
  if (mt) mt.onclick = () => { state.drawerOpen = !state.drawerOpen; renderShellDrawer(); };
  const bd = document.getElementById("drawer-backdrop");
  if (bd) bd.onclick = () => { state.drawerOpen = false; renderShellDrawer(); };
}

function renderShellDrawer() {
  document.getElementById("sidebar")?.classList.toggle("open", state.drawerOpen);
  document.getElementById("drawer-backdrop")?.classList.toggle("open", state.drawerOpen);
}

function renderApp() {
  const root = document.getElementById("app");
  if (!state.meta) {
    root.innerHTML = `<div class="signin-page"><div class="card">Loading MMAS…</div></div>`;
    return;
  }
  if (state.kioskMode) {
    root.innerHTML = renderFeedbackKiosk();
    bindFeedbackEvents(true);
    return;
  }
  if (!state.user) {
    root.innerHTML = renderSignIn();
    bindSignInEvents();
    return;
  }
  root.innerHTML = renderShell(`<div class="card muted">Loading screen…</div>`);
  bindShellEvents();
  loadCurrentView();
}

async function bootApp() {
  try {
    state.meta = await api("/api/meta");
    setSelectedWeek(state.meta.previous_week_start || state.meta.week_start || "2026-12-21");
    state.attDate = state.meta.today || "2026-12-29";
    state.mealDate = state.meta.today || "2026-12-29";
    state.selectedStation = "S11";
    state.feedbackStation = "S11";
    renderApp();
  } catch (err) {
    document.getElementById("app").innerHTML = `<div class="signin-page"><div class="card"><div class="banner red">Could not reach MMAS Python server: ${esc(err.message)}</div></div></div>`;
  }
}

window.addEventListener("DOMContentLoaded", bootApp);
