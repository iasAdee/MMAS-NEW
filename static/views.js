/* MMAS All 17 Workflow Screens (Pure Vanilla JS + HTML) */
"use strict";

function stationOptionsHtml(selectedId) {
  return (state.meta?.stations || []).map((s) =>
    `<option value="${esc(s.id)}" ${s.id === selectedId ? "selected" : ""}>${esc(s.id)} · ${esc(s.name)}</option>`
  ).join("");
}

function foodOptionsHtml(bulkOnly = false, selectedId = "") {
  return (state.meta?.food_items || [])
    .filter((f) => !bulkOnly || f.is_bulk_ration)
    .map((f) => `<option value="${esc(f.id)}" ${f.id === selectedId ? "selected" : ""}>${esc(f.name)} (${esc(f.unit)})</option>`)
    .join("");
}

function committeeMembersFor(stationId) {
  return (state.meta?.committee_by_station && state.meta.committee_by_station[stationId]) || [
    { id: `${stationId}-P01`, name: `Member A (${stationId}-P01)` },
    { id: `${stationId}-P02`, name: `Member B (${stationId}-P02)` },
  ];
}

function stationPickerBar(currentSid, onChangeId = "global-st-select") {
  if (["station_in_charge", "cook", "committee"].includes(state.user?.role)) return "";
  return `<div style="display:flex;align-items:center;gap:8px;">
    <label for="${esc(onChangeId)}" class="subtle" style="font-weight:600;">Station</label>
    <select id="${esc(onChangeId)}" style="width:220px;">${stationOptionsHtml(currentSid)}</select>
  </div>`;
}

// ============================================================
// WORKFLOW 1: SIGN IN & ROLE ACCESS
// ============================================================
function renderSignIn() {
  const comm = committeeMembersFor("S11");
  return `
    <div class="signin-page">
      <div class="signin-wrap">
        <div class="signin-head">
          <div style="display:flex;align-items:center;gap:8px;font-size:12px;color:#94a3b8;font-weight:600;">
            <span class="brand-mark" style="width:26px;height:26px;font-size:12px;">M</span>
            MMAS · Sign in
          </div>
          <h1>Mess Management and Audit System</h1>
          <p>Sign in to see the jobs allowed for your role. Sample data across ${state.meta?.stations?.length || 23} DES stations.</p>
        </div>
        <div class="signin-card">
          <div class="tabs" style="width:100%;display:grid;grid-template-columns:1fr 1fr;">
            <button type="button" class="tab-btn active" id="si-tab-demo">Role switcher</button>
            <button type="button" class="tab-btn" id="si-tab-cred">Username &amp; PIN</button>
          </div>
          <div id="si-error"></div>

          <form id="si-demo-form">
            <div class="form-row">
              <label for="si-role">I am the…</label>
              <select id="si-role">
                <option value="station_in_charge">Station in-charge (SI)</option>
                <option value="cook">Cook / Sepoy</option>
                <option value="committee">Committee member</option>
                <option value="accounts">Account Officer</option>
                <option value="hq">HQ Officer (DC)</option>
                <option value="auditor">Audit Inspector (MIS Officer)</option>
                <option value="mess_member">Any mess member (anonymous rating)</option>
              </select>
            </div>
            <div class="form-row" id="si-station-row">
              <label for="si-station">Station</label>
              <select id="si-station">${stationOptionsHtml("S11")}</select>
            </div>
            <div class="form-row hidden" id="si-member-row">
              <label for="si-member">Member name</label>
              <select id="si-member">${comm.map((m) => `<option value="${esc(m.name)}">${esc(m.name)}</option>`).join("")}</select>
            </div>
            <div class="form-row hidden" id="si-member-id-row">
              <label for="si-member-id">Personal / Service ID (one rating per login)</label>
              <input type="text" id="si-member-id" placeholder="e.g. SEP-1042" />
            </div>
            <button type="submit" class="btn btn-primary btn-block" style="margin-top:6px;">Continue</button>
          </form>

          <form id="si-cred-form" class="hidden">
            <div class="form-row">
              <label for="si-username">Username</label>
              <input type="text" id="si-username" placeholder="e.g. incharge_s11, hq_officer, accounts_hq" autocomplete="username" />
            </div>
            <div class="form-row">
              <label for="si-pin">PIN</label>
              <input type="password" id="si-pin" placeholder="Demo PIN: 1234" autocomplete="current-password" />
            </div>
            <p class="subtle" style="margin-bottom:10px;">Accounts: <span class="mono">incharge_s11</span>, <span class="mono">cook_s11</span>, <span class="mono">imran_raza</span>, <span class="mono">hamza_awan</span>, <span class="mono">accounts_hq</span>, <span class="mono">hq_officer</span>, <span class="mono">auditor_hq</span> · PIN <span class="mono">1234</span></p>
            <button type="submit" class="btn btn-primary btn-block">Sign in with PIN</button>
          </form>

          <div style="border-top:1px solid var(--border);margin-top:18px;padding-top:14px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
            <span class="subtle">Meal feedback tablet (one rating per user login)</span>
            <button type="button" class="btn btn-secondary btn-sm" id="si-kiosk-btn">Open rating tablet</button>
          </div>
        </div>
      </div>
    </div>
  `;
}

function bindSignInEvents() {
  const tabDemo = document.getElementById("si-tab-demo");
  const tabCred = document.getElementById("si-tab-cred");
  const fDemo = document.getElementById("si-demo-form");
  const fCred = document.getElementById("si-cred-form");
  const errBox = document.getElementById("si-error");
  const roleSel = document.getElementById("si-role");
  const stRow = document.getElementById("si-station-row");
  const stSel = document.getElementById("si-station");
  const memRow = document.getElementById("si-member-row");
  const memSel = document.getElementById("si-member");
  const memIdRow = document.getElementById("si-member-id-row");
  const memIdInp = document.getElementById("si-member-id");

  const updateMemberOptions = () => {
    const members = committeeMembersFor(stSel.value);
    memSel.innerHTML = members.map((m) => `<option value="${esc(m.name)}">${esc(m.name)}</option>`).join("");
  };
  roleSel.onchange = () => {
    const r = roleSel.value;
    stRow.classList.toggle("hidden", ["accounts", "hq", "auditor"].includes(r));
    memRow.classList.toggle("hidden", r !== "committee");
    memIdRow.classList.toggle("hidden", r !== "mess_member");
  };
  stSel.onchange = updateMemberOptions;

  tabDemo.onclick = () => {
    tabDemo.classList.add("active"); tabCred.classList.remove("active");
    fDemo.classList.remove("hidden"); fCred.classList.add("hidden"); errBox.innerHTML = "";
  };
  tabCred.onclick = () => {
    tabCred.classList.add("active"); tabDemo.classList.remove("active");
    fCred.classList.remove("hidden"); fDemo.classList.add("hidden"); errBox.innerHTML = "";
  };

  fDemo.onsubmit = async (e) => {
    e.preventDefault();
    errBox.innerHTML = "";
    const role = roleSel.value;
    if (role === "mess_member") {
      const mid = (memIdInp.value || "").trim();
      if (!mid) {
        errBox.innerHTML = `<div class="banner red">Enter your Personal / Service ID so each login can submit only one rating per meal.</div>`;
        return;
      }
      try {
        const res = await api("/api/auth/login", {
          method: "POST",
          body: { mode: "demo", role: "mess_member", station_id: stSel.value, member_id: mid },
        });
        state.token = res.token;
        state.user = res.user;
        state.feedbackStation = stSel.value;
        state.feedbackThankYou = false;
        const stInfo = await api("/api/feedback/my-status");
        state.ratedMeals = stInfo.rated || { breakfast: false, lunch: false, dinner: false };
        state.kioskMode = true;
        renderApp();
      } catch (err) {
        errBox.innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
      }
      return;
    }
    try {
      const res = await api("/api/auth/login", {
        method: "POST",
        body: { mode: "demo", role, station_id: stSel.value, member_name: memSel.value },
      });
      state.token = res.token;
      state.user = res.user;
      state.selectedStation = res.user.station_id || "S11";
      state.menuParams.station_id = state.selectedStation;
      state.menuResult = null;
      state.menuSavedStatus = null;
      state.menuDirty = false;
      state.editingMealId = null;
      state.mealPhoto = "";
      state.purchasePhoto = "";
      const today = state.meta?.today || "2026-12-29";
      state.attDate = today;
      state.mealDate = today;
      if (["station_in_charge", "cook"].includes(res.user.role)) {
        state.selectedWeek = state.meta?.current_week_start || snapWeekMonday(today);
      } else {
        state.selectedWeek = state.meta?.previous_week_start || state.meta?.week_start || "2026-12-21";
      }
      state.feedbackStation = state.selectedStation;
      state.ratedMeals = { breakfast: false, lunch: false, dinner: false };
      state.view = res.user.allowed_views[0] || "today";
      renderApp();
    } catch (err) {
      errBox.innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
    }
  };

  fCred.onsubmit = async (e) => {
    e.preventDefault();
    errBox.innerHTML = "";
    try {
      const res = await api("/api/auth/login", {
        method: "POST",
        body: { mode: "credentials", username: document.getElementById("si-username").value.trim(), pin: document.getElementById("si-pin").value },
      });
      state.token = res.token;
      state.user = res.user;
      state.selectedStation = res.user.station_id || "S11";
      state.menuParams.station_id = state.selectedStation;
      state.menuResult = null;
      state.menuSavedStatus = null;
      state.menuDirty = false;
      state.editingMealId = null;
      state.mealPhoto = "";
      state.purchasePhoto = "";
      const today = state.meta?.today || "2026-12-29";
      state.attDate = today;
      state.mealDate = today;
      if (["station_in_charge", "cook"].includes(res.user.role)) {
        state.selectedWeek = state.meta?.current_week_start || snapWeekMonday(today);
      } else {
        state.selectedWeek = state.meta?.previous_week_start || state.meta?.week_start || "2026-12-21";
      }
      state.feedbackStation = state.selectedStation;
      state.view = res.user.allowed_views[0] || "today";
      renderApp();
    } catch (err) {
      errBox.innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
    }
  };

  document.getElementById("si-kiosk-btn").onclick = () => {
    state.feedbackStation = stSel.value || "S11";
    state.feedbackThankYou = false;
    state.kioskMode = true;
    renderApp();
  };
}

// ============================================================
// ROUTER
// ============================================================
async function loadCurrentView() {
  const root = document.getElementById("view-root");
  if (!root) return;
  try {
    switch (state.view) {
      case "today": return await viewToday(root);
      case "attendance": return await viewAttendance(root);
      case "committee": return await viewCommittee(root);
      case "funds": return await viewFunds(root);
      case "purchases": return await viewPurchases(root);
      case "ration": return await viewRation(root);
      case "menu": return await viewMenuPlanner(root);
      case "meals": return await viewMeals(root);
      case "station_report": return await viewStationReport(root);
      case "feedback": return await viewFeedbackInApp(root);
      case "hq_overview": return await viewHqOverview(root);
      case "audit": return await viewAudit(root);
      case "reports": return await viewReports(root);
      case "sync": return await viewSync(root);
      default: root.innerHTML = `<div class="card">Select a screen from the navigation menu.</div>`;
    }
  } catch (err) {
    root.innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
  }
}

// ============================================================
// TODAY CHECKLIST
// ============================================================
async function viewToday(root) {
  const data = await api("/api/today");
  const glyphs = { done: "✓", warn: "!", bad: "×", info: "–" };
  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Good day, ${esc(state.user.role_label)}</h1>
        <p>${esc(fmtShortDate(data.today))} · ${esc(state.user.station_id ? "Station " + state.user.station_id : "All " + (state.meta?.stations?.length || 23) + " DES stations")}</p>
      </div>
    </div>
    <div class="check-list">
      ${data.items.map((it) => `
        <button type="button" class="check-item" data-goto="${esc(it.view)}">
          <span class="ci-glyph ${esc(it.status)}">${glyphs[it.status] || "•"}</span>
          <div>
            <div class="ci-title">${esc(it.title)}</div>
            <div class="ci-detail">${esc(it.detail)}</div>
          </div>
          <span class="ci-arrow">Open →</span>
        </button>
      `).join("")}
    </div>
    <div class="banner info" style="margin-top:18px;">
      <strong>Principle:</strong> The system suggests, an officer decides. Automated checks only flag items to inspect with proof — they never accuse anyone or approve spending on their own.
    </div>
  `;
  root.querySelectorAll("[data-goto]").forEach((b) => { b.onclick = () => navigate(b.getAttribute("data-goto")); });
}

// ============================================================
// WORKFLOWS 2 & 3: ATTENDANCE & CORRECTION REQUEST
// ============================================================
async function viewAttendance(root) {
  const tab = state.subTabs.attendance || "daily";
  const sid = state.user.station_id || state.selectedStation;
  const data = await api(`/api/attendance?station_id=${encodeURIComponent(sid)}&date=${encodeURIComponent(state.attDate)}`);
  const canEdit = state.user.role === "station_in_charge";

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Attendance</h1>
        <p>Everyone starts as Present. Change only the people who are away; approval numbers are required.</p>
      </div>
      ${stationPickerBar(sid, "att-st-sel")}
    </div>
    ${renderWeekFilterBar(snapWeekMonday(data.date), { hideDatePicker: true })}
    <div class="tabs">
      <button type="button" class="tab-btn ${tab === "daily" ? "active" : ""}" id="att-tab-daily">Daily attendance</button>
      <button type="button" class="tab-btn ${tab === "correction" ? "active" : ""}" id="att-tab-corr">Request a correction</button>
    </div>
    <div id="att-body"></div>
  `;
  bindWeekFilterBar(root, () => viewAttendance(root));
  const stSel = document.getElementById("att-st-sel");
  if (stSel) stSel.onchange = () => { state.selectedStation = stSel.value; viewAttendance(root); };
  document.getElementById("att-tab-daily").onclick = () => { state.subTabs.attendance = "daily"; viewAttendance(root); };
  document.getElementById("att-tab-corr").onclick = () => { state.subTabs.attendance = "correction"; viewAttendance(root); };

  const body = document.getElementById("att-body");
  if (tab === "daily") {
    const statuses = ["Present", "On leave", "R&R", "Temporary duty", "Absent"];
    body.innerHTML = `
      <div class="card">
        <div class="form-grid" style="margin-bottom:14px;">
          <div class="form-row" style="margin-bottom:0;">
            <label for="att-date">Date</label>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
              <div class="week-step-group" role="group" aria-label="Step attendance date">
                <button type="button" class="week-step-btn" id="att-prev-day" title="Previous day">‹</button>
                <input type="date" id="att-date" value="${esc(data.date)}" style="border:0;height:30px;padding:2px 8px;width:142px;" />
                <button type="button" class="week-step-btn" id="att-next-day" title="Next day">›</button>
              </div>
              ${data.date !== (state.meta?.today || "2026-12-29") ? `<button type="button" class="btn btn-secondary btn-sm" id="att-today-btn">Today (${esc(fmtShortDate(state.meta?.today || "2026-12-29"))})</button>` : ""}
            </div>
          </div>
          <label class="check-line" style="margin:0;padding-bottom:8px;">
            <input type="checkbox" id="att-count-td" ${data.count_temp_duty ? "checked" : ""} ${data.locked || !canEdit ? "disabled" : ""} />
            <span>Count Temporary duty toward mess funds</span>
          </label>
        </div>
        ${data.locked ? `<div class="banner green">✓ Locked for ${esc(data.date)} by ${esc(data.lock_info?.locked_by || "in-charge")}. Changes require a correction request checked by a committee member.</div>` : ""}
        <div class="card-title"><span class="step-num">1</span> Mark the exceptions</div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Name</th><th>Rank</th><th>Status</th><th>Approval no. (leave / R&amp;R / temp duty)</th></tr></thead>
            <tbody id="att-tbody">
              ${data.roster.map((p) => `
                <tr data-pid="${esc(p.id)}">
                  <td><strong>${esc(p.name)}</strong></td>
                  <td class="muted">${esc(p.rank)}</td>
                  <td>
                    <select class="att-status" ${data.locked || !canEdit ? "disabled" : ""}>
                      ${statuses.map((s) => `<option value="${esc(s)}" ${s === p.status ? "selected" : ""}>${esc(s)}</option>`).join("")}
                    </select>
                  </td>
                  <td>
                    <input type="text" class="att-appno" value="${esc(p.approval_no)}" placeholder="e.g. APR-4411" ${data.locked || !canEdit ? "disabled" : ""} />
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
      <div class="card">
        <div class="card-title"><span class="step-num">2</span> Check the totals</div>
        <div class="kpi-grid">
          <div class="kpi green"><div class="kpi-label">Present</div><div class="kpi-val" id="att-k-pres">${data.totals.present}</div></div>
          <div class="kpi amber"><div class="kpi-label">Away or absent</div><div class="kpi-val" id="att-k-away">${data.totals.away}</div><div class="kpi-sub">leave, R&amp;R, duty, absent</div></div>
          <div class="kpi"><div class="kpi-label">Person-days counted</div><div class="kpi-val" id="att-k-pd">${data.totals.person_days}</div></div>
          <div class="kpi teal"><div class="kpi-label">Mess funds for today</div><div class="kpi-val" id="att-k-funds">${fmtRs(data.totals.suggested_funds)}</div><div class="kpi-sub">suggestion only (Rs 500/day)</div></div>
        </div>
        <div id="att-save-msg"></div>
        ${!data.locked && canEdit ? `<button type="button" class="btn btn-primary" id="att-save-btn">Save attendance for ${esc(fmtShortDate(data.date))}</button>` : ""}
      </div>
      ${data.history?.length ? `<div class="card"><div class="card-title">Replaced attendance versions (kept for audit)</div>
        <div class="table-wrap"><table><thead><tr><th>Person</th><th>Old status</th><th>Approval</th><th>Entered by</th></tr></thead>
        <tbody>${data.history.map((h) => `<tr><td>${esc(h.person_id)}</td><td>${esc(h.status)}</td><td>${esc(h.approval_no || "—")}</td><td class="subtle">${esc(h.entered_by)}</td></tr>`).join("")}</tbody></table></div></div>` : ""}
    `;
    const setAttDateAndReload = (val) => {
      if (!val || !/^\d{4}-\d{2}-\d{2}$/.test(val)) return;
      state.attDate = val;
      state.selectedWeek = snapWeekMonday(val);
      viewAttendance(root);
    };
    document.getElementById("att-date").onchange = (e) => setAttDateAndReload(e.target.value);
    const attPrevBtn = document.getElementById("att-prev-day");
    if (attPrevBtn) attPrevBtn.onclick = () => setAttDateAndReload(shiftDate(data.date, -1));
    const attNextBtn = document.getElementById("att-next-day");
    if (attNextBtn) attNextBtn.onclick = () => setAttDateAndReload(shiftDate(data.date, 1));
    const attTodayBtn = document.getElementById("att-today-btn");
    if (attTodayBtn) attTodayBtn.onclick = () => setAttDateAndReload(state.meta?.today || "2026-12-29");

    const recompute = () => {
      let pres = 0, td = 0, away = 0;
      const countTd = document.getElementById("att-count-td")?.checked ?? true;
      document.querySelectorAll("#att-tbody tr").forEach((tr) => {
        const s = tr.querySelector(".att-status").value;
        if (s === "Present") pres++;
        else { away++; if (s === "Temporary duty") td++; }
      });
      const pd = pres + (countTd ? td : 0);
      document.getElementById("att-k-pres").textContent = pres;
      document.getElementById("att-k-away").textContent = away;
      document.getElementById("att-k-pd").textContent = pd;
      document.getElementById("att-k-funds").textContent = fmtRs(pd * 500);
    };
    document.querySelectorAll(".att-status").forEach((sel) => { sel.onchange = recompute; });
    const tdBox = document.getElementById("att-count-td");
    if (tdBox) tdBox.onchange = recompute;

    const saveBtn = document.getElementById("att-save-btn");
    if (saveBtn) {
      saveBtn.onclick = async () => {
        const entries = [];
        document.querySelectorAll("#att-tbody tr").forEach((tr) => {
          entries.push({
            person_id: tr.getAttribute("data-pid"),
            status: tr.querySelector(".att-status").value,
            approval_no: tr.querySelector(".att-appno").value.trim(),
          });
        });
        try {
          const res = await api("/api/attendance", {
            method: "POST",
            body: { station_id: sid, date: data.date, entries, count_temp_duty: document.getElementById("att-count-td").checked },
          });
          toast(res.message, "ok");
          viewAttendance(root);
        } catch (err) {
          document.getElementById("att-save-msg").innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
        }
      };
    }
  } else {
    // Correction request form
    body.innerHTML = `
      <div class="two-col">
        <div class="card">
          <div class="card-title">Request a correction</div>
          <p class="subtle" style="margin-bottom:12px;">A committee member must check it first. Old records are always kept.</p>
          <form id="corr-form">
            <div class="form-row">
              <label for="corr-date">Saved date</label>
              <input type="date" id="corr-date" value="${esc(data.locked ? data.date : "2026-12-26")}" />
            </div>
            <div class="form-row">
              <label for="corr-person">Person</label>
              <select id="corr-person">${data.roster.map((p) => `<option value="${esc(p.id)}">${esc(p.name)} — now ${esc(p.status)}</option>`).join("")}</select>
            </div>
            <div class="form-row">
              <label for="corr-status">Should be</label>
              <select id="corr-status">
                <option value="On leave">On leave</option>
                <option value="Present">Present</option>
                <option value="R&R">R&amp;R</option>
                <option value="Temporary duty">Temporary duty</option>
                <option value="Absent">Absent</option>
              </select>
            </div>
            <div class="form-row">
              <label for="corr-appno">Approval number</label>
              <input type="text" id="corr-appno" placeholder="APR-7781" />
            </div>
            <div class="form-row">
              <label for="corr-reason">Reason</label>
              <input type="text" id="corr-reason" placeholder="On approved leave — marked in error" />
            </div>
            <div id="corr-msg"></div>
            <button type="submit" class="btn btn-primary" ${canEdit ? "" : "disabled"}>Send to committee</button>
          </form>
        </div>
        <div class="card">
          <div class="card-title">Recent correction requests</div>
          ${data.corrections.length === 0 ? `<p class="subtle">No correction requests yet.</p>` : `
            <div class="table-wrap"><table><thead><tr><th>Person / Date</th><th>Change</th><th>Status</th></tr></thead>
            <tbody>${data.corrections.map((c) => `
              <tr>
                <td><strong>${esc(c.person_name)}</strong><div class="subtle">${esc(c.date)}</div></td>
                <td>${esc(c.old_status)} → ${esc(c.new_status)}<div class="subtle">${esc(c.reason)}</div></td>
                <td><span class="st-text ${c.status === "approved" ? "st-green" : c.status === "rejected" ? "st-red" : "st-amber"}">${esc(c.status)}</span></td>
              </tr>`).join("")}
            </tbody></table></div>
          `}
        </div>
      </div>
    `;
    document.getElementById("corr-form").onsubmit = async (e) => {
      e.preventDefault();
      document.getElementById("corr-msg").innerHTML = "";
      try {
        const res = await api("/api/corrections", {
          method: "POST",
          body: {
            station_id: sid,
            date: document.getElementById("corr-date").value,
            person_id: document.getElementById("corr-person").value,
            new_status: document.getElementById("corr-status").value,
            approval_no: document.getElementById("corr-appno").value.trim(),
            reason: document.getElementById("corr-reason").value.trim(),
          },
        });
        toast(res.message, "ok");
        viewAttendance(root);
      } catch (err) {
        document.getElementById("corr-msg").innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
      }
    };
  }
}

// ============================================================
// WORKFLOWS 3 & 13: COMMITTEE CHECKS & SUNDAY COUNT
// ============================================================
async function viewCommittee(root) {
  const sid = state.user.station_id || state.selectedStation;
  const tab = state.subTabs.committee || "corrections";
  const wk = state.selectedWeek === "all" ? (state.meta.previous_week_start || state.meta.week_start) : state.selectedWeek;
  const [corrData, scData] = await Promise.all([
    api(`/api/corrections?station_id=${encodeURIComponent(sid)}&week_start=${encodeURIComponent(wk)}`),
    api(`/api/sunday-count?station_id=${encodeURIComponent(sid)}&week_start=${encodeURIComponent(wk)}`),
  ]);
  const pending = corrData.corrections.filter((c) => c.status === "pending");
  const pendingTotal = Number(corrData.pending_total ?? pending.length);
  const otherWeekPending = Math.max(0, pendingTotal - pending.length);

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Committee checks</h1>
        <p>Your independent second check makes station records trustworthy.</p>
      </div>
    </div>
    ${renderWeekFilterBar(wk)}
    ${otherWeekPending > 0 ? `<div class="banner amber">▲ There ${otherWeekPending === 1 ? "is" : "are"} <strong>${otherWeekPending}</strong> more pending attendance correction${otherWeekPending === 1 ? "" : "s"} in another week. Switch weeks above to review ${otherWeekPending === 1 ? "it" : "them"}.</div>` : ""}
    <div class="tabs">
      <button type="button" class="tab-btn ${tab === "corrections" ? "active" : ""}" id="com-tab-corr">Corrections to check (${pending.length})</button>
      <button type="button" class="tab-btn ${tab === "sunday" ? "active" : ""}" id="com-tab-sun">Sunday count</button>
    </div>
    <div id="com-body"></div>
  `;
  bindWeekFilterBar(root, () => viewCommittee(root));
  document.getElementById("com-tab-corr").onclick = () => { state.subTabs.committee = "corrections"; viewCommittee(root); };
  document.getElementById("com-tab-sun").onclick = () => { state.subTabs.committee = "sunday"; viewCommittee(root); };
  const body = document.getElementById("com-body");

  if (tab === "corrections") {
    if (pending.length === 0) {
      body.innerHTML = `<div class="card"><div class="banner green">✓ No pending attendance corrections for week ${esc(fmtWeekRange(wk))}.</div></div>`;
    } else {
      body.innerHTML = pending.map((c) => `
        <div class="card" data-cid="${c.id}">
          <div style="font-weight:700;font-size:15px;">${esc(c.person_name)} · ${esc(c.date)}</div>
          <p class="muted" style="margin-top:4px;">Change from <strong>${esc(c.old_status)}</strong> to <strong>${esc(c.new_status)}</strong> ${c.approval_no ? `(approval no. <span class="mono">${esc(c.approval_no)}</span>)` : ""}</p>
          <p class="subtle" style="margin-top:3px;">Reason: ${esc(c.reason)} · Requested by ${esc(c.requested_by)}</p>
          <div class="form-row" style="margin-top:12px;">
            <label for="cnote-${c.id}">Note (required if you reject)</label>
            <input type="text" id="cnote-${c.id}" placeholder="Checked against signed leave register" />
          </div>
          <div class="btn-group">
            <button type="button" class="btn btn-primary" data-decide="approve" data-id="${c.id}">Approve change</button>
            <button type="button" class="btn btn-danger" data-decide="reject" data-id="${c.id}">Reject</button>
          </div>
        </div>
      `).join("");
      body.querySelectorAll("[data-decide]").forEach((btn) => {
        btn.onclick = async () => {
          const id = btn.getAttribute("data-id");
          const decision = btn.getAttribute("data-decide");
          const note = document.getElementById(`cnote-${id}`).value.trim();
          try {
            const res = await api(`/api/corrections/${id}/decide`, { method: "POST", body: { decision, note } });
            toast(res.message, "ok");
            viewCommittee(root);
          } catch (err) {
            toast(err.message, "err");
          }
        };
      });
    }
    const decided = corrData.corrections.filter((c) => c.status !== "pending");
    if (decided.length) {
      body.innerHTML += `<div class="card"><div class="card-title">Past decisions</div>
        <div class="table-wrap"><table><thead><tr><th>Person</th><th>Change</th><th>Result</th><th>Checked by</th></tr></thead>
        <tbody>${decided.map((c) => `<tr><td>${esc(c.person_name)}<div class="subtle">${esc(c.date)}</div></td><td>${esc(c.old_status)} → ${esc(c.new_status)}</td><td><span class="st-text ${c.status === "approved" ? "st-green" : "st-red"}">${esc(c.status)}</span></td><td class="subtle">${esc(c.checked_by || "—")}<br>${esc(c.checker_note || "")}</td></tr>`).join("")}</tbody></table></div></div>`;
    }
  } else {
    const members = committeeMembersFor(sid).filter((m) => m.name !== state.user.name);
    const saved = scData.saved_count;
    body.innerHTML = `
      <div class="card">
        <div class="card-title"><span class="step-num">1</span> Book figures (what the records say)</div>
        <div class="kpi-grid">
          <div class="kpi"><div class="kpi-label">Cash in books</div><div class="kpi-val">${fmtRs(scData.book_cash)}</div></div>
          <div class="kpi"><div class="kpi-label">Stock value in books</div><div class="kpi-val">${fmtRs(scData.book_stock_value)}</div></div>
        </div>
        ${saved ? `<div class="banner green">✓ Signed for week ${esc(scData.week_start)} by ${esc(saved.signer_1)} and ${esc(saved.signer_2)}. Cash diff ${saved.cash_diff_pct}% · Stock diff ${saved.stock_diff_pct}%</div>` : `
        <div class="card-title" style="margin-top:16px;"><span class="step-num">2</span> Count the real cash and stock</div>
        <div class="form-row" style="max-width:280px;">
          <label for="sc-cash">Cash counted (Rs)</label>
          <input type="number" id="sc-cash" value="${scData.book_cash}" />
        </div>
        <div class="table-wrap" style="margin-bottom:14px;">
          <table><thead><tr><th>Item</th><th class="num">In books</th><th class="num">Counted</th></tr></thead>
          <tbody>
            ${scData.items.map((it) => `<tr>
              <td>${esc(it.name)} <span class="subtle">(${esc(it.unit)})</span></td>
              <td class="num">${it.book_qty.toFixed(1)}</td>
              <td class="num" style="width:150px;"><input type="number" step="0.1" class="sc-item-inp" data-iid="${esc(it.item_id)}" data-price="${it.standard_price}" value="${it.book_qty.toFixed(1)}" style="text-align:right;" /></td>
            </tr>`).join("")}
          </tbody></table>
        </div>
        <div class="card-title"><span class="step-num">3</span> Differences (counted minus books)</div>
        <div class="kpi-grid">
          <div class="kpi" id="sc-cdiff-box"><div class="kpi-label">Cash difference</div><div class="kpi-val" id="sc-cdiff">Rs 0</div><div class="kpi-sub" id="sc-cpct">0.00% (flag &gt;1%)</div></div>
          <div class="kpi" id="sc-sdiff-box"><div class="kpi-label">Stock difference</div><div class="kpi-val" id="sc-sdiff">Rs 0</div><div class="kpi-sub" id="sc-spct">0.00% (flag &gt;2%)</div></div>
        </div>
        <div class="card-title"><span class="step-num">4</span> Two members sign</div>
        <div class="form-row" style="max-width:340px;">
          <label for="sc-signer2">Second member (must be different from ${esc(state.user.name)})</label>
          <select id="sc-signer2">${members.map((m) => `<option value="${esc(m.name)}">${esc(m.name)}</option>`).join("")}</select>
        </div>
        <label class="check-line"><input type="checkbox" id="sc-confirm" /><span>We counted together and the figures are correct</span></label>
        <div id="sc-msg"></div>
        <button type="button" class="btn btn-primary" id="sc-submit-btn">Sign the weekly report</button>
        `}
      </div>
    `;
    if (!saved) {
      const recalc = () => {
        const cashVal = Number(document.getElementById("sc-cash").value) || 0;
        const cdiff = Math.round(cashVal - scData.book_cash);
        const cpct = (cdiff / Math.max(1, scData.book_cash)) * 100;
        let sval = 0;
        document.querySelectorAll(".sc-item-inp").forEach((inp) => {
          sval += (Number(inp.value) || 0) * Number(inp.getAttribute("data-price"));
        });
        const sdiff = Math.round(sval - scData.book_stock_value);
        const spct = (sdiff / Math.max(1, scData.book_stock_value)) * 100;
        document.getElementById("sc-cdiff").textContent = (cdiff >= 0 ? "+" : "") + cdiff.toLocaleString("en-PK");
        document.getElementById("sc-cpct").textContent = `${cpct.toFixed(2)}% ${Math.abs(cpct) > 1 ? "— flagged to HQ" : "(within 1%)"}`;
        document.getElementById("sc-cdiff-box").className = "kpi " + (Math.abs(cpct) > 1 ? "red" : "green");
        document.getElementById("sc-sdiff").textContent = (sdiff >= 0 ? "+" : "") + sdiff.toLocaleString("en-PK");
        document.getElementById("sc-spct").textContent = `${spct.toFixed(2)}% ${Math.abs(spct) > 2 ? "— flagged to HQ" : "(within 2%)"}`;
        document.getElementById("sc-sdiff-box").className = "kpi " + (Math.abs(spct) > 2 ? "red" : "green");
      };
      document.getElementById("sc-cash").oninput = recalc;
      document.querySelectorAll(".sc-item-inp").forEach((i) => { i.oninput = recalc; });
      recalc();
      document.getElementById("sc-submit-btn").onclick = async () => {
        const itemsObj = {};
        document.querySelectorAll(".sc-item-inp").forEach((inp) => { itemsObj[inp.getAttribute("data-iid")] = Number(inp.value) || 0; });
        try {
          const res = await api("/api/sunday-count", {
            method: "POST",
            body: {
              station_id: sid,
              week_start: scData.week_start,
              counted_cash: Number(document.getElementById("sc-cash").value),
              items: itemsObj,
              signer_2: document.getElementById("sc-signer2").value,
              confirmed: document.getElementById("sc-confirm").checked,
            },
          });
          toast(res.message, res.flagged_to_hq ? "warn" : "ok");
          viewCommittee(root);
        } catch (err) {
          document.getElementById("sc-msg").innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
        }
      };
    }
  }
}

// ============================================================
// WORKFLOW 4: FUND APPROVAL (ALL DES STATIONS)
// ============================================================
async function viewFunds(root) {
  const wk = state.selectedWeek === "all" ? (state.meta.previous_week_start || state.meta.week_start) : state.selectedWeek;
  const data = await api(`/api/funds?week_start=${encodeURIComponent(wk)}`);
  const waiting = data.stations.filter((s) => s.status === "waiting");
  const canApprove = state.user.role === "accounts";
  const selected = waiting[0] || data.stations[0];

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Fund approval</h1>
        <p>Suggested funds = daily rate (Rs ${data.daily_rate}) × eligible person-days. You decide what is released.</p>
      </div>
      <div class="subtle">Week starting <strong>${esc(data.week_start)}</strong></div>
    </div>
    ${renderWeekFilterBar(wk)}
    <div class="kpi-grid">
      <div class="kpi green"><div class="kpi-label">Approved</div><div class="kpi-val">${data.summary.approved_count} / ${data.summary.total_stations}</div><div class="kpi-sub">stations</div></div>
      <div class="kpi amber"><div class="kpi-label">Waiting</div><div class="kpi-val">${data.summary.waiting_count}</div><div class="kpi-sub">stations</div></div>
      <div class="kpi teal"><div class="kpi-label">Waiting amount</div><div class="kpi-val">${fmtRs(data.summary.waiting_amount)}</div><div class="kpi-sub">at suggested rate</div></div>
    </div>
    ${canApprove && waiting.length > 0 ? `
      <div class="card">
        <div class="card-title"><span class="step-num">1</span> Review one station</div>
        <div class="form-grid">
          <div class="form-row"><label for="fn-st">Station</label><select id="fn-st">${waiting.map((s) => `<option value="${esc(s.station_id)}">${esc(s.station_name)} — ${s.person_days} pd</option>`).join("")}</select></div>
          <div class="form-row"><label for="fn-amt">Amount to release (Rs)</label><input type="number" id="fn-amt" value="${selected.suggested_amount}" /></div>
          <div class="form-row"><label for="fn-reason">Override reason (if changed)</label><input type="text" id="fn-reason" placeholder="Required if different from suggested" /></div>
        </div>
        <div class="subtle" id="fn-detail" style="margin-bottom:8px;"></div>
        <label class="check-line"><input type="checkbox" id="fn-confirm" /><span>I approve releasing this amount to the selected station</span></label>
        <div id="fn-msg"></div>
        <div class="btn-group">
          <button type="button" class="btn btn-primary" id="fn-approve-one">Approve release</button>
          <button type="button" class="btn btn-secondary" id="fn-approve-all">Approve all ${waiting.length} waiting stations</button>
        </div>
      </div>
    ` : ""}
    <div class="card">
      <div class="card-title">All ${data.summary.total_stations} stations · Week ${esc(data.week_start)}</div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Station</th><th class="num">Person-days</th><th class="num">Excluded</th><th class="num">Suggested</th><th class="num">Released</th><th>Status</th></tr></thead>
          <tbody>
            ${data.stations.map((s) => `
              <tr class="${s.status === "waiting" ? "row-warn" : ""}">
                <td><strong>${esc(s.station_name)}</strong></td>
                <td class="num">${s.person_days}</td>
                <td class="num muted">${s.excluded_days}</td>
                <td class="num">${fmtRs(s.suggested_amount)}</td>
                <td class="num">${s.released_amount != null ? fmtRs(s.released_amount) : "—"}</td>
                <td><span class="st-text ${s.status === "approved" ? "st-green" : "st-amber"}">${s.status === "approved" ? "✓ Approved" : "▲ Waiting"}</span></td>
              </tr>`).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
  bindWeekFilterBar(root, () => viewFunds(root));
  if (canApprove && waiting.length > 0) {
    const stSel = document.getElementById("fn-st");
    const amtInp = document.getElementById("fn-amt");
    const det = document.getElementById("fn-detail");
    const syncDetail = () => {
      const obj = waiting.find((w) => w.station_id === stSel.value);
      if (!obj) return;
      amtInp.value = obj.suggested_amount;
      det.textContent = `${obj.person_days} eligible person-days × Rs ${obj.daily_rate} = ${fmtRs(obj.suggested_amount)} (${obj.excluded_days} leave/R&R/absent days excluded). Balance carried in: ${fmtRs(obj.balance_carried_in)}.`;
    };
    stSel.onchange = syncDetail;
    syncDetail();

    document.getElementById("fn-approve-one").onclick = async () => {
      document.getElementById("fn-msg").innerHTML = "";
      try {
        const res = await api("/api/funds/approve", {
          method: "POST",
          body: {
            station_id: stSel.value,
            week_start: wk,
            released_amount: Number(amtInp.value),
            override_reason: document.getElementById("fn-reason").value.trim(),
            confirmed: document.getElementById("fn-confirm").checked,
          },
        });
        toast(res.message, "ok");
        viewFunds(root);
      } catch (err) {
        document.getElementById("fn-msg").innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
      }
    };
    document.getElementById("fn-approve-all").onclick = async () => {
      document.getElementById("fn-msg").innerHTML = "";
      try {
        const res = await api("/api/funds/approve-all", {
          method: "POST",
          body: { week_start: wk, confirmed: document.getElementById("fn-confirm").checked },
        });
        toast(res.message, "ok");
        viewFunds(root);
      } catch (err) {
        document.getElementById("fn-msg").innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
      }
    };
  }
}

// ============================================================
// WORKFLOWS 5, 6, 7: PURCHASES, NO-BILL VOUCHER, SHOPS
// ============================================================
async function viewPurchases(root) {
  const sid = state.user.station_id || state.selectedStation;
  const wk = state.selectedWeek === "all" ? "all" : state.selectedWeek;
  const tab = state.subTabs.purchases || (state.user.role === "hq" ? "shops" : "new");
  const supQs = new URLSearchParams();
  if (state.user.role !== "hq") supQs.set("station_id", sid);
  if (wk !== "all") supQs.set("week_start", wk);
  const [pData, sData] = await Promise.all([
    api(`/api/purchases?station_id=${encodeURIComponent(sid)}&week_start=${encodeURIComponent(wk)}`),
    api(`/api/suppliers${supQs.toString() ? "?" + supQs.toString() : ""}`),
  ]);
  const stationShops = sData.suppliers.filter((s) => s.station_id === sid);
  const canEnter = state.user.role === "station_in_charge";
  const isHq = state.user.role === "hq";

  const b = pData.budget || { total_allocated: 0, total_purchases: 0, remaining_budget: 0, current_stock_value: 0, opening_balance: 0, funds_allocated: 0 };
  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Purchases &amp; shops</h1>
        <p>Every purchase carries proof and immediately reduces your station's remaining allocated budget.</p>
      </div>
      ${stationPickerBar(sid, "pur-st-sel")}
    </div>
    ${renderWeekFilterBar(wk, { allowAll: true })}
    <div class="kpi-grid">
      <div class="kpi teal"><div class="kpi-label">Total allocated budget</div><div class="kpi-val">${fmtRs(b.total_allocated)}</div><div class="kpi-sub">Opening ${fmtRs(b.opening_balance)} + Funds ${fmtRs(b.funds_allocated)}</div></div>
      <div class="kpi amber"><div class="kpi-label">Spent on purchases</div><div class="kpi-val">${fmtRs(b.total_purchases)}</div><div class="kpi-sub">${pData.purchases.length} bill(s) recorded</div></div>
      <div class="kpi ${b.remaining_budget >= 0 ? "green" : "red"}"><div class="kpi-label">Remaining budget</div><div class="kpi-val" id="pur-rem-budget">${fmtRs(b.remaining_budget)}</div><div class="kpi-sub">${b.remaining_budget >= 0 ? "Available for purchases" : "Over allocated budget"}</div></div>
      <div class="kpi"><div class="kpi-label">Current stock value</div><div class="kpi-val">${fmtRs(b.current_stock_value)}</div><div class="kpi-sub">Meal usage: ${fmtRs(b.meal_stock_cost || 0)}</div></div>
    </div>
    <div class="tabs">
      <button type="button" class="tab-btn ${tab === "new" ? "active" : ""}" id="p-tab-new">New purchase</button>
      <button type="button" class="tab-btn ${tab === "history" ? "active" : ""}" id="p-tab-hist">Purchases (${pData.purchases.length})</button>
      <button type="button" class="tab-btn ${tab === "shops" ? "active" : ""}" id="p-tab-shops">Shops &amp; price history (${sData.suppliers.length})</button>
    </div>
    <div id="p-body"></div>
  `;
  bindWeekFilterBar(root, () => viewPurchases(root));
  const stSel = document.getElementById("pur-st-sel");
  if (stSel) stSel.onchange = () => { state.selectedStation = stSel.value; viewPurchases(root); };
  document.getElementById("p-tab-new").onclick = () => { state.subTabs.purchases = "new"; viewPurchases(root); };
  document.getElementById("p-tab-hist").onclick = () => { state.subTabs.purchases = "history"; viewPurchases(root); };
  document.getElementById("p-tab-shops").onclick = () => { state.subTabs.purchases = "shops"; viewPurchases(root); };
  const body = document.getElementById("p-body");

  if (tab === "new") {
    const members = committeeMembersFor(sid);
    const defaultItem = "chicken";
    const defaultPrice = pData.usual_prices[defaultItem] || 620;
    body.innerHTML = `
      <div class="card">
        ${!canEnter ? `<div class="banner info">Only a Station in-charge can enter new purchases. Switch user or view Recent purchases / Shops.</div>` : ""}
        <div class="card-title"><span class="step-num">1</span> What did you buy, and from where?</div>
        <div class="form-grid">
          <div class="form-row"><label for="pur-item">Item</label><select id="pur-item">${foodOptionsHtml(false, defaultItem)}</select></div>
          <div class="form-row"><label for="pur-shop">Shop / supplier</label><select id="pur-shop">${stationShops.map((s) => `<option value="${s.id}">${esc(s.name)} ${s.status === "pending" ? "(pending HQ)" : ""}</option>`).join("")}</select></div>
          <div class="form-row"><label for="pur-date">Date</label><input type="date" id="pur-date" value="${esc(wk === "all" || wk === state.meta.current_week_start ? state.meta.today : shiftDate(wk, 6))}" /></div>
        </div>
        <div class="card-title" style="margin-top:12px;"><span class="step-num">2</span> How much, and at what price?</div>
        <div class="form-grid">
          <div class="form-row"><label for="pur-qty">Quantity</label><input type="number" step="0.1" id="pur-qty" value="4.0" /></div>
          <div class="form-row"><label for="pur-price">Price per unit (Rs)</label><input type="number" step="1" id="pur-price" value="${defaultPrice}" /></div>
          <div class="kpi teal" style="padding:10px 14px;"><div class="kpi-label">Total to pay</div><div class="kpi-val" id="pur-total" style="font-size:22px;">${fmtRs(4 * defaultPrice)}</div></div>
        </div>
        <div id="pur-price-warn" class="banner green">✓ Usual price here is about Rs ${defaultPrice}</div>

        <div class="card-title" style="margin-top:14px;"><span class="step-num">3</span> Proof of purchase</div>
        <div class="radio-row">
          <label class="radio-label"><input type="radio" name="pur-proof" value="printed" checked /> Printed bill</label>
          <label class="radio-label"><input type="radio" name="pur-proof" value="handwritten" /> Handwritten receipt</label>
          <label class="radio-label"><input type="radio" name="pur-proof" value="no_bill" /> No bill (voucher)</label>
        </div>

        <div id="pur-bill-fields" class="form-grid">
          <div class="form-row"><label for="pur-billno">Bill number</label><input type="text" id="pur-billno" placeholder="e.g. R-4471" /></div>
          <div class="form-row"><label for="pur-photo">Photo of the bill / receipt</label><input type="file" id="pur-photo" accept="image/*" /></div>
        </div>

        <div id="pur-nobill-fields" class="hidden">
          <div class="banner amber">▲ Weakest proof — an officer will review it and it counts in the station's warning score.</div>
          <div class="form-grid">
            <div class="form-row"><label for="pur-nbreason">Why is there no bill?</label>
              <select id="pur-nbreason">
                <option value="Roadside seller has no receipt book">Roadside seller has no receipt book</option>
                <option value="Remote area no printed bills">Remote area no printed bills</option>
                <option value="Emergency local buy after hours">Emergency local buy after hours</option>
              </select>
            </div>
            <div class="form-row"><label for="pur-checker2">Second person who checked</label>
              <select id="pur-checker2">${members.map((m) => `<option value="${esc(m.name)}">${esc(m.name)}</option>`).join("")}</select>
            </div>
          </div>
          <label class="check-line"><input type="checkbox" id="pur-both-checked" /><span>We both checked the shop, items, quantity, and price</span></label>
        </div>

        <div id="pur-dup-box" class="hidden">
          <label class="check-line"><input type="checkbox" id="pur-dup-confirm" /><span>I confirm this is a different purchase from the earlier saved bill</span></label>
        </div>
        <div id="pur-msg"></div>
        <button type="button" class="btn btn-primary" id="pur-save-btn" ${canEnter ? "" : "disabled"}>Save purchase</button>
      </div>
    `;
    const itemSel = document.getElementById("pur-item");
    const qtyInp = document.getElementById("pur-qty");
    const priceInp = document.getElementById("pur-price");
    const updatePrice = (prefill = false) => {
      const usual = pData.usual_prices[itemSel.value] || 200;
      if (prefill) priceInp.value = usual;
      const qty = Number(qtyInp.value) || 0;
      const pr = Number(priceInp.value) || 0;
      const total = qty * pr;
      const afterBal = Number(b.remaining_budget || 0) - total;
      document.getElementById("pur-total").textContent = fmtRs(total);
      const warn = document.getElementById("pur-price-warn");
      const diffPct = ((pr - usual) / Math.max(1, usual)) * 100;
      const balMsg = ` Remaining budget after purchase: ${fmtRs(afterBal)}${afterBal < 0 ? " (exceeds budget!)" : ""}.`;
      if (diffPct > 25) {
        warn.className = "banner red";
        warn.textContent = `▲ Warning: price is ${diffPct.toFixed(0)}% above usual local rate (Rs ${usual}). This will be visible to HQ.${balMsg}`;
      } else if (afterBal < 0) {
        warn.className = "banner amber";
        warn.textContent = `✓ Usual price here is about Rs ${usual}. ▲${balMsg}`;
      } else {
        warn.className = "banner green";
        warn.textContent = `✓ Usual price here is about Rs ${usual}.${balMsg}`;
      }
    };
    itemSel.onchange = () => updatePrice(true);
    qtyInp.oninput = () => updatePrice(false);
    priceInp.oninput = () => updatePrice(false);

    document.querySelectorAll('input[name="pur-proof"]').forEach((r) => {
      r.onchange = () => {
        const isNb = r.value === "no_bill" && r.checked;
        document.getElementById("pur-bill-fields").classList.toggle("hidden", isNb);
        document.getElementById("pur-nobill-fields").classList.toggle("hidden", !isNb);
      };
    });
    document.getElementById("pur-photo").onchange = (e) => {
      const file = e.target.files[0];
      if (!file) { state.purchasePhoto = ""; return; }
      const rd = new FileReader();
      rd.onload = () => { state.purchasePhoto = String(rd.result || ""); };
      rd.readAsDataURL(file);
    };
    document.getElementById("pur-save-btn").onclick = async () => {
      const proofType = document.querySelector('input[name="pur-proof"]:checked').value;
      document.getElementById("pur-msg").innerHTML = "";
      try {
        const res = await api("/api/purchases", {
          method: "POST",
          body: {
            station_id: sid,
            item_id: itemSel.value,
            supplier_id: Number(document.getElementById("pur-shop").value),
            date: document.getElementById("pur-date").value,
            qty: Number(qtyInp.value),
            unit_price: Number(priceInp.value),
            proof_type: proofType,
            bill_no: document.getElementById("pur-billno").value.trim(),
            photo_data: state.purchasePhoto,
            no_bill_reason: document.getElementById("pur-nbreason").value,
            second_checker: document.getElementById("pur-checker2").value,
            both_checked: document.getElementById("pur-both-checked").checked,
            duplicate_confirmed: document.getElementById("pur-dup-confirm").checked,
          },
        });
        state.purchasePhoto = "";
        toast(res.message, res.weak_proof || res.photo_reused ? "warn" : "ok");
        viewPurchases(root);
      } catch (err) {
        if (err.data?.repeated_warning) document.getElementById("pur-dup-box").classList.remove("hidden");
        document.getElementById("pur-msg").innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
      }
    };
  } else if (tab === "history") {
    body.innerHTML = `<div class="card"><div class="table-wrap"><table>
      <thead><tr><th>Date</th><th>Item</th><th>Shop</th><th class="num">Qty</th><th class="num">Unit Rs</th><th class="num">Total</th><th>Proof / Flags</th></tr></thead>
      <tbody>
        ${pData.purchases.map((p) => `
          <tr class="${p.is_repeated_flag || p.overprice_pct > 25 ? "row-bad" : p.weak_proof ? "row-warn" : ""}">
            <td>${esc(p.date)}</td>
            <td><strong>${esc(p.item_name)}</strong></td>
            <td>${esc(p.supplier_name)}</td>
            <td class="num">${p.qty} ${esc(p.unit)}</td>
            <td class="num">${Math.round(p.unit_price)}${p.overprice_pct > 25 ? ` <span class="st-text st-red">(+${p.overprice_pct}%)</span>` : ""}</td>
            <td class="num">${fmtRs(p.total_amount)}</td>
            <td>
              ${p.weak_proof ? `<span class="st-text st-amber">▲ ${esc(p.voucher_no || "No bill")} (weak proof)</span>` : `<span class="st-text st-green">✓ ${esc(p.proof_type)} ${esc(p.bill_no || "")}</span>`}
              ${p.is_repeated_flag ? `<div class="st-text st-red">Repeated bill flag</div>` : ""}
            </td>
          </tr>`).join("")}
      </tbody></table></div></div>`;
  } else {
    body.innerHTML = `
      ${canEnter ? `
        <div class="card">
          <div class="card-title"><span class="step-num">1</span> Add a new shop</div>
          <div class="form-grid">
            <div class="form-row"><label for="sh-name">Shop name</label><input type="text" id="sh-name" placeholder="e.g. Gul Traders 5" /></div>
            <div class="form-row"><label for="sh-phone">Phone number (min 10 digits)</label><input type="tel" id="sh-phone" placeholder="0333 5551234" /></div>
            <div style="margin-bottom:12px;"><button type="button" class="btn btn-primary" id="sh-add-btn">Add shop</button></div>
          </div>
          <div id="sh-msg"></div>
        </div>
      ` : ""}
      <div class="card">
        <div class="card-title">Registered shops &amp; spending share</div>
        <div class="table-wrap"><table>
          <thead><tr><th>Code</th><th>Shop</th><th>Phone</th><th class="num">Spent</th><th class="num">Share</th><th>Status</th><th>Action</th></tr></thead>
          <tbody>
            ${sData.suppliers.map((sp) => `
              <tr class="${sp.share_pct > 70 ? "row-warn" : ""}">
                <td class="mono">${esc(sp.code)}</td>
                <td><strong>${esc(sp.name)}</strong>${isHq ? `<div class="subtle">${esc(sp.station_name)}</div>` : ""}</td>
                <td>${esc(sp.phone)}</td>
                <td class="num">${fmtRs(sp.total_spent)}</td>
                <td class="num">${sp.share_pct}%</td>
                <td><span class="st-text ${sp.status === "approved" ? "st-green" : "st-amber"}">${sp.status === "approved" ? "✓ Approved" : "▲ Waiting HQ"}</span></td>
                <td>
                  <div class="btn-group">
                    ${isHq && sp.status === "pending" ? `<button type="button" class="btn btn-primary btn-sm" data-app-sup="${sp.id}">Approve</button>` : ""}
                    <button type="button" class="btn btn-secondary btn-sm" data-hist-sup="${sp.id}">Prices (${sp.price_history.length})</button>
                  </div>
                </td>
              </tr>`).join("")}
          </tbody></table></div>
      </div>
    `;
    const addBtn = document.getElementById("sh-add-btn");
    if (addBtn) {
      addBtn.onclick = async () => {
        document.getElementById("sh-msg").innerHTML = "";
        try {
          const res = await api("/api/suppliers", {
            method: "POST",
            body: { station_id: sid, name: document.getElementById("sh-name").value.trim(), phone: document.getElementById("sh-phone").value.trim() },
          });
          toast(res.message, "ok");
          viewPurchases(root);
        } catch (err) {
          document.getElementById("sh-msg").innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
        }
      };
    }
    body.querySelectorAll("[data-app-sup]").forEach((b) => {
      b.onclick = async () => {
        try {
          const res = await api(`/api/suppliers/${b.getAttribute("data-app-sup")}/approve`, { method: "POST", body: {} });
          toast(res.message, "ok");
          viewPurchases(root);
        } catch (err) { toast(err.message, "err"); }
      };
    });
    body.querySelectorAll("[data-hist-sup]").forEach((b) => {
      b.onclick = () => {
        const sp = sData.suppliers.find((x) => String(x.id) === b.getAttribute("data-hist-sup"));
        if (!sp) return;
        const html = sp.price_history.length === 0 ? `<p class="subtle">No purchases recorded yet for this shop.</p>` : `
          <div class="table-wrap"><table><thead><tr><th>Date</th><th>Item</th><th class="num">Unit Rs</th><th class="num">Usual Rs</th><th class="num">Total</th></tr></thead>
          <tbody>${sp.price_history.map((h) => `<tr><td>${esc(h.date)}</td><td>${esc(h.item_name)}</td><td class="num">${Math.round(h.unit_price)}</td><td class="num muted">${Math.round(h.usual_price)}</td><td class="num">${fmtRs(h.total_amount)}</td></tr>`).join("")}</tbody></table></div>`;
        openModal(`${sp.name} — Price History`, `${sp.code} · Phone: ${sp.phone}`, html);
      };
    });
  }
}

// ============================================================
// WORKFLOWS 8 & 9: RATION DELIVERY & STOCK NOW
// ============================================================
async function viewRation(root) {
  const sid = state.user.station_id || state.selectedStation;
  const wk = state.selectedWeek === "all" ? (state.meta.previous_week_start || state.meta.week_start) : state.selectedWeek;
  const tab = state.subTabs.ration || "stock";
  const [stData, delData] = await Promise.all([
    api(`/api/stock?station_id=${encodeURIComponent(sid)}&week_start=${encodeURIComponent(wk)}`),
    api(`/api/ration/deliveries?station_id=${encodeURIComponent(sid)}&week_start=${encodeURIComponent(wk)}`),
  ]);
  const canDeliver = ["station_in_charge", "committee"].includes(state.user.role);
  const canWaste = ["station_in_charge", "cook"].includes(state.user.role);

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Ration and stock</h1>
        <p>Stock as of ${esc(fmtShortDate(stData.as_of))}. Days of cover = how long remaining stock lasts at headcount.</p>
      </div>
      ${stationPickerBar(sid, "rat-st-sel")}
    </div>
    ${renderWeekFilterBar(wk)}
    <div class="tabs">
      <button type="button" class="tab-btn ${tab === "stock" ? "active" : ""}" id="r-tab-stock">Stock now (${stData.summary.low_count} low)</button>
      <button type="button" class="tab-btn ${tab === "delivery" ? "active" : ""}" id="r-tab-del">Receive a delivery</button>
      <button type="button" class="tab-btn ${tab === "waste" ? "active" : ""}" id="r-tab-waste">Waste log</button>
    </div>
    <div id="r-body"></div>
  `;
  bindWeekFilterBar(root, () => viewRation(root));
  const stSel = document.getElementById("rat-st-sel");
  if (stSel) stSel.onchange = () => { state.selectedStation = stSel.value; viewRation(root); };
  document.getElementById("r-tab-stock").onclick = () => { state.subTabs.ration = "stock"; viewRation(root); };
  document.getElementById("r-tab-del").onclick = () => { state.subTabs.ration = "delivery"; viewRation(root); };
  document.getElementById("r-tab-waste").onclick = () => { state.subTabs.ration = "waste"; viewRation(root); };
  const body = document.getElementById("r-body");

  if (tab === "stock") {
    const bulk = stData.items.filter((x) => x.is_bulk_ration);
    const others = stData.items.filter((x) => !x.is_bulk_ration);
    const renderRow = (x) => {
      const pct = Math.min(100, Math.max(4, Math.round((x.days_of_cover / 10) * 100)));
      const stCls = x.status === "low" ? "st-red" : x.status === "amber" ? "st-amber" : "st-green";
      const icon = x.status === "low" ? "×" : x.status === "amber" ? "▲" : "✓";
      return `<div class="stock-row">
        <div><strong>${esc(x.name)}</strong><div class="subtle tabular">${x.remaining_qty} ${esc(x.unit)}</div></div>
        <div><div class="bar-track"><div class="bar-fill ${esc(x.status)}" style="width:${pct}%"></div></div></div>
        <div class="subtle tabular">${x.days_of_cover.toFixed(1)} days cover · vs norm ${x.norm_variance_pct >= 0 ? "+" : ""}${x.norm_variance_pct}%</div>
        <div style="text-align:right;"><span class="st-text ${stCls}">${icon} ${esc(x.label)}</span></div>
      </div>`;
    };
    const sb = stData.budget || {};
    const usageLogs = stData.usage_logs || [];
    body.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi red"><div class="kpi-label">Low (&lt;2 days)</div><div class="kpi-val">${stData.summary.low_count}</div></div>
        <div class="kpi amber"><div class="kpi-label">Getting low (&lt;4 days)</div><div class="kpi-val">${stData.summary.amber_count}</div></div>
        <div class="kpi green"><div class="kpi-label">Enough (4+ days)</div><div class="kpi-val">${stData.summary.enough_count}</div></div>
        <div class="kpi teal"><div class="kpi-label">Current stock value</div><div class="kpi-val">${fmtRs(sb.current_stock_value || 0)}</div><div class="kpi-sub">Used by logged meals: ${fmtRs(sb.meal_stock_cost || 0)}</div></div>
      </div>
      <div class="card"><div class="card-title">Bulk ration staples</div>${bulk.map(renderRow).join("")}</div>
      <div class="card"><div class="card-title">Other mess stock</div>${others.map(renderRow).join("")}</div>
      <div class="card">
        <div class="card-title">Recent stock deductions from logged meals</div>
        ${usageLogs.length === 0 ? `<p class="subtle">No meal deductions logged yet.</p>` : `
          <div class="table-wrap"><table>
            <thead><tr><th>Date</th><th>Dish</th><th>Item</th><th class="num">Qty used</th><th class="num">Value deducted</th><th class="num">Served</th></tr></thead>
            <tbody>${usageLogs.slice(0, 20).map((u) => `<tr>
              <td>${esc(u.date)}</td>
              <td>${esc(u.dish_name)}</td>
              <td><strong>${esc(u.item_name)}</strong></td>
              <td class="num">${u.qty_used} ${esc(u.unit)}</td>
              <td class="num st-red">−${fmtRs(u.total_cost)}</td>
              <td class="num">${u.people_served}</td>
            </tr>`).join("")}</tbody>
          </table></div>`}
      </div>
    `;
  } else if (tab === "delivery") {
    const members = committeeMembersFor(sid);
    body.innerHTML = `
      <div class="card">
        <div class="card-title"><span class="step-num">1</span> Which item arrived?</div>
        <div class="form-grid">
          <div class="form-row"><label for="del-item">Item</label><select id="del-item">${foodOptionsHtml(true, "flour")}</select></div>
          <div class="form-row"><label for="del-sent">Quantity supplier says was sent</label><input type="number" step="0.1" id="del-sent" value="100" /></div>
          <div class="form-row"><label for="del-weighed">Quantity you weighed</label><input type="number" step="0.1" id="del-weighed" value="91" /></div>
        </div>
        <div id="del-badge" class="banner red">× Short by 9.0 (9.0%) — this will be reported to HQ</div>
        <div class="card-title" style="margin-top:12px;"><span class="step-num">2</span> Two different people check the weighing</div>
        <div class="form-grid">
          <div class="form-row"><label for="del-c1">Checker 1</label><select id="del-c1">${members.map((m, i) => `<option value="${esc(m.name)}" ${i === 0 ? "selected" : ""}>${esc(m.name)}</option>`).join("")}</select></div>
          <div class="form-row"><label for="del-c2">Checker 2</label><select id="del-c2">${members.map((m, i) => `<option value="${esc(m.name)}" ${i === 1 ? "selected" : ""}>${esc(m.name)}</option>`).join("")}</select></div>
        </div>
        <label class="check-line"><input type="checkbox" id="del-watch" /><span>Both of us watched the weighing</span></label>
        <div id="del-msg"></div>
        <button type="button" class="btn btn-primary" id="del-save-btn" ${canDeliver ? "" : "disabled"}>Save delivery</button>
      </div>
      <div class="card"><div class="card-title">Recent deliveries</div>
        <div class="table-wrap"><table><thead><tr><th>Date</th><th>Item</th><th class="num">Sent</th><th class="num">Weighed</th><th class="num">Short %</th><th>Checkers</th></tr></thead>
        <tbody>${delData.deliveries.map((d) => `<tr class="${d.is_shortage_flag ? "row-bad" : ""}"><td>${esc(d.date)}</td><td><strong>${esc(d.item_name)}</strong></td><td class="num">${d.qty_sent} ${esc(d.unit)}</td><td class="num">${d.qty_weighed} ${esc(d.unit)}</td><td class="num">${d.is_shortage_flag ? `<span class="st-text st-red">${d.shortage_pct}%</span>` : `<span class="st-text st-green">${d.shortage_pct}%</span>`}</td><td class="subtle">${esc(d.checker_1)} / ${esc(d.checker_2)}</td></tr>`).join("")}</tbody></table></div>
      </div>
    `;
    const calcBadge = () => {
      const sent = Number(document.getElementById("del-sent").value) || 0;
      const w = Number(document.getElementById("del-weighed").value) || 0;
      const diff = sent - w;
      const pct = sent > 0 ? (diff / sent) * 100 : 0;
      const b = document.getElementById("del-badge");
      if (pct > 1) { b.className = "banner red"; b.textContent = `× Short by ${diff.toFixed(1)} (${pct.toFixed(1)}%) — this will be reported to HQ`; }
      else { b.className = "banner green"; b.textContent = `✓ Matches delivery note (${pct.toFixed(1)}% difference, within 1%)`; }
    };
    document.getElementById("del-sent").oninput = calcBadge;
    document.getElementById("del-weighed").oninput = calcBadge;
    calcBadge();
    document.getElementById("del-save-btn").onclick = async () => {
      document.getElementById("del-msg").innerHTML = "";
      try {
        const res = await api("/api/ration/deliveries", {
          method: "POST",
          body: {
            station_id: sid,
            item_id: document.getElementById("del-item").value,
            qty_sent: Number(document.getElementById("del-sent").value),
            qty_weighed: Number(document.getElementById("del-weighed").value),
            checker_1: document.getElementById("del-c1").value,
            checker_2: document.getElementById("del-c2").value,
            both_watched: document.getElementById("del-watch").checked,
          },
        });
        toast(res.message, res.is_shortage_flag ? "warn" : "ok");
        viewRation(root);
      } catch (err) {
        document.getElementById("del-msg").innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
      }
    };
  } else {
    body.innerHTML = `
      <div class="card">
        <div class="card-title">Log spoiled or wasted stock</div>
        <div class="form-grid">
          <div class="form-row"><label for="w-item">Item</label><select id="w-item">${foodOptionsHtml(false, "vegetables")}</select></div>
          <div class="form-row"><label for="w-qty">Quantity</label><input type="number" step="0.1" id="w-qty" value="1.5" /></div>
          <div class="form-row"><label for="w-reason">Reason</label><input type="text" id="w-reason" placeholder="Spoiled during transport" /></div>
        </div>
        <button type="button" class="btn btn-primary" id="w-save-btn" ${canWaste ? "" : "disabled"}>Record waste</button>
      </div>
      <div class="card"><div class="card-title">Waste history</div>
        ${stData.waste_logs.length === 0 ? `<p class="subtle">No waste recorded yet.</p>` : `
          <div class="table-wrap"><table><thead><tr><th>Date</th><th>Item</th><th class="num">Qty</th><th>Reason</th><th>By</th></tr></thead>
          <tbody>${stData.waste_logs.map((w) => `<tr><td>${esc(w.date)}</td><td>${esc(w.item_name)}</td><td class="num">${w.qty} ${esc(w.unit)}</td><td>${esc(w.reason)}</td><td class="subtle">${esc(w.entered_by)}</td></tr>`).join("")}</tbody></table></div>`}
      </div>
    `;
    document.getElementById("w-save-btn").onclick = async () => {
      try {
        const res = await api("/api/stock/waste", {
          method: "POST",
          body: { station_id: sid, item_id: document.getElementById("w-item").value, qty: Number(document.getElementById("w-qty").value), reason: document.getElementById("w-reason").value.trim() },
        });
        toast(res.message, "ok");
        viewRation(root);
      } catch (err) { toast(err.message, "err"); }
    };
  }
}

// ============================================================
// WORKFLOW 10: INTELLIGENT MENU PLANNER
// ============================================================
function _recalcMenuTotalsAndStats(plan, targetCalories, existingStats) {
  const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const meatKeys = new Set(["chicken", "mutton", "beef", "fish"]);
  const dailyTotals = days.map((day) => {
    const m = plan[day] || {};
    const b = m.breakfast || { calories: 0, cost_rs: 0, protein_g: 0, carbs_g: 0, fat_g: 0, fiber_g: 0, iron_mg: 0, sodium_mg: 0, main_protein_key: "" };
    const l = m.lunch || { calories: 0, cost_rs: 0, protein_g: 0, carbs_g: 0, fat_g: 0, fiber_g: 0, iron_mg: 0, sodium_mg: 0, main_protein_key: "" };
    const d = m.dinner || { calories: 0, cost_rs: 0, protein_g: 0, carbs_g: 0, fat_g: 0, fiber_g: 0, iron_mg: 0, sodium_mg: 0, main_protein_key: "" };
    const calories = Math.round((Number(b.calories) || 0) + (Number(l.calories) || 0) + (Number(d.calories) || 0));
    const cost_rs = Math.round((Number(b.cost_rs) || 0) + (Number(l.cost_rs) || 0) + (Number(d.cost_rs) || 0));
    const protein_g = Math.round((Number(b.protein_g) || 0) + (Number(l.protein_g) || 0) + (Number(d.protein_g) || 0));
    const carbs_g = Math.round((Number(b.carbs_g) || 0) + (Number(l.carbs_g) || 0) + (Number(d.carbs_g) || 0));
    const fat_g = Math.round((Number(b.fat_g) || 0) + (Number(l.fat_g) || 0) + (Number(d.fat_g) || 0));
    const fiber_g = Math.round((Number(b.fiber_g) || 0) + (Number(l.fiber_g) || 0) + (Number(d.fiber_g) || 0));
    const iron_mg = Math.round(((Number(b.iron_mg) || 0) + (Number(l.iron_mg) || 0) + (Number(d.iron_mg) || 0)) * 10) / 10;
    const sodium_mg = Math.round((Number(b.sodium_mg) || 0) + (Number(l.sodium_mg) || 0) + (Number(d.sodium_mg) || 0));
    const has_meat = meatKeys.has(l.main_protein_key) || meatKeys.has(d.main_protein_key);
    const tc = Math.max(1, Number(targetCalories) || 2800);
    return {
      day,
      calories,
      cost_rs,
      protein_g,
      carbs_g,
      fat_g,
      fiber_g,
      iron_mg,
      sodium_mg,
      has_meat,
      cal_within_12: Math.abs(calories - tc) / tc <= 0.12,
    };
  });
  const avg = (k) => Math.round(dailyTotals.reduce((acc, dt) => acc + (Number(dt[k]) || 0), 0) / 7);
  const avg_protein_g = avg("protein_g");
  const avg_carbs_g = avg("carbs_g");
  const avg_fat_g = avg("fat_g");
  const macroTotal = Math.max(1, avg_protein_g * 4 + avg_carbs_g * 4 + avg_fat_g * 9);
  const stats = {
    ...(existingStats || {}),
    avg_calories: avg("calories"),
    avg_cost: avg("cost_rs"),
    avg_protein_g,
    avg_carbs_g,
    avg_fat_g,
    avg_fiber_g: avg("fiber_g"),
    avg_iron_mg: Math.round((dailyTotals.reduce((acc, dt) => acc + (Number(dt.iron_mg) || 0), 0) / 7) * 10) / 10,
    avg_sodium_mg: avg("sodium_mg"),
    macro_pct: {
      protein: Math.round((avg_protein_g * 4 / macroTotal) * 100),
      carbs: Math.round((avg_carbs_g * 4 / macroTotal) * 100),
      fat: Math.round((avg_fat_g * 9 / macroTotal) * 100),
    },
    days_within_tolerance: dailyTotals.filter((dt) => dt.cal_within_12).length,
    meat_days_count: dailyTotals.filter((dt) => dt.has_meat).length,
  };
  return { daily_totals: dailyTotals, stats };
}

async function viewMenuPlanner(root) {
  const isHq = state.user.role === "hq";
  const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

  // STRICT ROLE SEPARATION: Non-HQ roles (Station in-charge, Cook, Auditor) are strictly VIEW-ONLY
  if (!isHq) {
    const sid = state.user.station_id || state.selectedStation || "S11";
    const wk = state.selectedWeek === "all" ? (state.meta.previous_week_start || state.meta.week_start || "2026-12-21") : snapWeekMonday(state.selectedWeek);
    const data = await api(`/api/menus?station_id=${encodeURIComponent(sid)}&week_start=${encodeURIComponent(wk)}`);
    const stObj = (state.meta?.stations || []).find((s) => s.id === sid) || { id: sid, name: sid, city: "", province: "", distance_km: 0 };
    if (!data.menu) {
      root.innerHTML = `
        <div class="page-head">
          <div>
            <h1>Weekly menu (view only)</h1>
            <p>${esc(stObj.name)} · ${esc(fmtWeekRange(wk))}</p>
          </div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
            ${stationPickerBar(sid, "mn-ro-st")}
            <button type="button" class="btn btn-secondary btn-sm" id="mn-ro-refresh">↻ Refresh</button>
          </div>
        </div>
        ${renderWeekFilterBar(wk, { showNext: true })}
        <div class="banner info"><strong>View only:</strong> Weekly menus are planned and approved by HQ Officer (DC). No menu has been saved yet for ${esc(stObj.name)} for week <strong>${esc(fmtWeekRange(wk))}</strong>.</div>
      `;
      bindWeekFilterBar(root, () => viewMenuPlanner(root));
      const sel = document.getElementById("mn-ro-st");
      if (sel) sel.onchange = () => { state.selectedStation = sel.value; viewMenuPlanner(root); };
      const refBtn = document.getElementById("mn-ro-refresh");
      if (refBtn) refBtn.onclick = async () => { await refreshMeta(); viewMenuPlanner(root); };
      return;
    }
    const m = data.menu;
    const stats = m.stats || {};
    const w = m.weather_summary || {};
    const isApproved = m.status === "approved";
    const approvedLine = isApproved
      ? `Approved by ${m.approved_by || "DC"}${m.approved_at ? " on " + fmtShortDate(String(m.approved_at).slice(0, 10)) : ""}`
      : "Draft saved by HQ (not yet approved)";
    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1>${isApproved ? "Approved weekly menu" : "Weekly menu (draft)"} (view only)</h1>
          <p>${esc(stObj.name)} (${esc(stObj.id)}) · ${esc(fmtWeekRange(m.week_start))} · ${esc(approvedLine)}</p>
        </div>
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          ${stationPickerBar(sid, "mn-ro-st")}
          <span class="st-text ${isApproved ? "st-green" : "st-amber"}">${isApproved ? "✓ Approved by HQ" : "▲ Draft (pending approval)"}</span>
          <button type="button" class="btn btn-secondary btn-sm" id="mn-ro-refresh">↻ Refresh</button>
        </div>
      </div>
      ${renderWeekFilterBar(wk, { showNext: true })}
      <div class="banner ${isApproved ? "green" : "amber"}"><strong>${isApproved ? "HQ-approved plan:" : "Draft only:"}</strong> ${isApproved ? `Issued by ${esc(m.approved_by || "DC")}. Follow this plan or log any deviation with a reason in <strong>Log a meal</strong>.` : "HQ has saved a draft for this week, but has not approved it yet. Click Refresh after HQ approves."}</div>
      <div class="kpi-grid">
        <div class="kpi teal"><div class="kpi-label">Avg calories / day</div><div class="kpi-val">${Number(stats.avg_calories || 2800).toLocaleString()}</div><div class="kpi-sub">target ${m.target_calories} kcal</div></div>
        <div class="kpi"><div class="kpi-label">Avg cost / day</div><div class="kpi-val">${fmtRs(stats.avg_cost || 0)}</div><div class="kpi-sub">budget ${fmtRs(m.budget_per_day)}</div></div>
        <div class="kpi"><div class="kpi-label">Protein &amp; meat days</div><div class="kpi-val">${stats.avg_protein_g || 0} g</div><div class="kpi-sub">${stats.meat_days_count ?? 7}/7 days with meat</div></div>
        <div class="kpi"><div class="kpi-label">Weather &amp; location</div><div class="kpi-val">${w.temp_c ?? 17}°C</div><div class="kpi-sub">${esc(w.condition || "Regional profile")} · Fit ${stats.location_fit_pct ?? 80}%</div></div>
      </div>
      <div class="card">
        <div class="card-title">Weekly menu grid <span class="subtle" style="font-weight:400;">(click any dish to inspect nutrition &amp; ingredients — read only)</span></div>
        <div class="menu-grid-wrap">
          <table>
            <thead><tr><th>Meal</th>${days.map((d) => `<th>${d}</th>`).join("")}</tr></thead>
            <tbody>
              ${[["breakfast","Breakfast (25%)"], ["lunch","Lunch (40%)"], ["dinner","Dinner (35%)"]].map(([mt, label]) => `
                <tr>
                  <td style="font-weight:700;white-space:nowrap;">${label}</td>
                  ${days.map((d) => {
                    const dish = (m.plan[d] || {})[mt] || { name: "—", calories: 0, protein_g: 0, cost_rs: 0 };
                    return `<td class="menu-cell" data-day="${d}" data-mt="${mt}">
                      <div class="menu-dish">${esc(dish.name)}</div>
                      <div class="menu-meta">${dish.calories} kcal · ${dish.protein_g}g P · Rs ${dish.cost_rs}</div>
                    </td>`;
                  }).join("")}
                </tr>`).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
    const sel = document.getElementById("mn-ro-st");
    if (sel) sel.onchange = () => { state.selectedStation = sel.value; viewMenuPlanner(root); };
    const refBtn = document.getElementById("mn-ro-refresh");
    if (refBtn) refBtn.onclick = async () => { await refreshMeta(); viewMenuPlanner(root); };
    bindWeekFilterBar(root, () => viewMenuPlanner(root));
    root.querySelectorAll(".menu-cell").forEach((cell) => {
      cell.onclick = () => {
        const day = cell.getAttribute("data-day");
        const mt = cell.getAttribute("data-mt");
        const cur = (m.plan[day] || {})[mt];
        if (!cur) return;
        const ingsHtml = (cur.ingredients || []).map((i) => `<tr><td>${esc(i.item_id)}</td><td class="num">${i.qty_per_person} / person</td></tr>`).join("");
        openModal(`${day} · ${mt.toUpperCase()} (View only)`, `${cur.name} — ${isApproved ? "approved by HQ" : "draft"}`, `
          <div class="banner teal">${cur.calories} kcal · ${cur.protein_g}g P · ${cur.carbs_g}g C · ${cur.fat_g}g F · Rs ${cur.cost_rs}<br><span class="subtle">${esc(cur.nutrition_note || "")}</span></div>
          <div class="table-wrap"><table><thead><tr><th>Ingredient</th><th class="num">Qty / person</th></tr></thead><tbody>${ingsHtml}</tbody></table></div>
          <p class="subtle" style="margin-top:10px;">Only HQ Officer (DC) can modify or swap dishes in the weekly menu.</p>
        `);
      };
    });
    return;
  }

  // HQ FULL PLANNER MODE
  const sid = state.menuParams.station_id || state.selectedStation || "S11";
  const wk = state.selectedWeek === "all"
    ? (state.meta.current_week_start || "2026-12-28")
    : snapWeekMonday(state.selectedWeek);
  state.menuParams.station_id = sid;
  state.menuParams.week_start = wk;
  state.selectedStation = sid;

  if (!state.menuResult || state.menuResult.station?.id !== sid || state.menuResult.week_start !== wk) {
    const savedResp = await api(`/api/menus?station_id=${encodeURIComponent(sid)}&week_start=${encodeURIComponent(wk)}`);
    if (savedResp.menu) {
      const m = savedResp.menu;
      const mpLoaded = {
        ...state.menuParams,
        station_id: sid,
        week_start: wk,
        target_calories: Number(m.target_calories) || 2800,
        budget_per_day: Number(m.budget_per_day) || 450,
        location_importance: m.location_importance || "balanced",
        activity_profile: m.activity_profile || "standard",
        weather_mode: m.weather_mode || "normal",
      };
      state.menuParams = mpLoaded;
      const genForAlts = await api("/api/menus/generate", { method: "POST", body: mpLoaded });
      const { daily_totals, stats } = _recalcMenuTotalsAndStats(m.plan, mpLoaded.target_calories, m.stats || genForAlts.stats);
      state.menuResult = {
        station: genForAlts.station,
        weather: (m.weather_summary && Object.keys(m.weather_summary).length) ? m.weather_summary : genForAlts.weather,
        week_start: wk,
        plan: m.plan,
        daily_totals,
        shopping_list: (m.shopping_list && m.shopping_list.length) ? m.shopping_list : genForAlts.shopping_list,
        alternatives: genForAlts.alternatives,
        stats,
      };
      state.menuSavedStatus = { status: m.status, approved_by: m.approved_by, approved_at: m.approved_at };
      state.menuDirty = false;
    } else {
      state.menuResult = await api("/api/menus/generate", { method: "POST", body: state.menuParams });
      state.menuSavedStatus = null;
      state.menuDirty = true;
    }
  }

  const r = state.menuResult;
  const st = r.station;
  const w = r.weather;
  const mp = state.menuParams;
  const savedInfo = state.menuSavedStatus;
  let statusBannerCls = "info";
  let statusBannerText = `New unsaved recommendation for <strong>${esc(st.name)} (${esc(st.id)})</strong> · Week <strong>${esc(fmtWeekRange(wk))}</strong>. Click <strong>Save and approve</strong> to push to the station.`;
  if (state.menuDirty && savedInfo) {
    statusBannerCls = "amber";
    statusBannerText = `▲ <strong>Unsaved changes</strong> for <strong>${esc(st.name)} (${esc(st.id)})</strong> · Week <strong>${esc(fmtWeekRange(wk))}</strong>. Click <strong>Save and approve</strong> to update the station view.`;
  } else if (savedInfo && savedInfo.status === "approved") {
    statusBannerCls = "green";
    statusBannerText = `✓ <strong>Approved &amp; live</strong> for <strong>${esc(st.name)} (${esc(st.id)})</strong> · Week <strong>${esc(fmtWeekRange(wk))}</strong>${savedInfo.approved_by ? ` · Approved by ${esc(savedInfo.approved_by)}` : ""}${savedInfo.approved_at ? ` on ${esc(fmtShortDate(String(savedInfo.approved_at).slice(0, 10)))}` : ""}.`;
  } else if (savedInfo && savedInfo.status === "draft") {
    statusBannerCls = "amber";
    statusBannerText = `▲ <strong>Draft saved</strong> for <strong>${esc(st.name)} (${esc(st.id)})</strong> · Week <strong>${esc(fmtWeekRange(wk))}</strong>. Not yet approved — approve it to publish to the station.`;
  }

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Menu planner (HQ)</h1>
        <p>Select a week and station, review or swap dishes, then approve to publish directly to Station In-Charge and Cook views.</p>
      </div>
      <div class="btn-group">
        <button type="button" class="btn btn-secondary" id="mn-save-draft">Save as draft</button>
        <button type="button" class="btn btn-secondary" id="mn-save-all">Apply &amp; approve all ${state.meta?.stations?.length || 23}</button>
        <button type="button" class="btn btn-primary" id="mn-save-app">Save and approve</button>
      </div>
    </div>

    ${renderWeekFilterBar(wk, { showNext: true })}
    <div class="banner ${statusBannerCls}">${statusBannerText}</div>

    <div class="card">
      <div class="form-grid">
        <div class="form-row"><label for="mp-st">Station</label><select id="mp-st">${stationOptionsHtml(mp.station_id)}</select></div>
        <div class="form-row"><label for="mp-cal">Calories / person / day</label><input type="number" step="50" id="mp-cal" value="${mp.target_calories}" /></div>
        <div class="form-row"><label for="mp-bud">Food budget / day (Rs)</label><input type="number" step="10" id="mp-bud" value="${mp.budget_per_day}" /></div>
        <div class="form-row"><label for="mp-loc">Location importance</label>
          <select id="mp-loc">
            ${[["none","Not at all"],["low","Low"],["balanced","Balanced"],["high","High"],["most","Most important"]].map(([v,l]) => `<option value="${v}" ${mp.location_importance === v ? "selected" : ""}>${l}</option>`).join("")}
          </select>
        </div>
        <div class="form-row"><label for="mp-act">Dietary / activity profile</label>
          <select id="mp-act">
            ${[["standard","Standard duty"],["high_exertion","High physical exertion"],["high_protein","High protein"],["light_office","Light office duty"],["low_sodium","Low sodium"],["vegetarian","Vegetarian"]].map(([v,l]) => `<option value="${v}" ${mp.activity_profile === v ? "selected" : ""}>${l}</option>`).join("")}
          </select>
        </div>
        <div class="form-row"><label for="mp-wmode">Weather scenario</label>
          <select id="mp-wmode">
            ${[["normal","Live / regional profile"],["cold_snap","Cold snap (2°C)"],["heatwave","Heatwave (42°C)"],["monsoon","Monsoon rain"],["humid_coastal","Humid coastal"]].map(([v,l]) => `<option value="${v}" ${mp.weather_mode === v ? "selected" : ""}>${l}</option>`).join("")}
          </select>
        </div>
      </div>
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-top:4px;">
        <div class="btn-group">
          <label class="check-line" style="margin:0;"><input type="checkbox" id="mp-nobeef" ${mp.exclude_beef ? "checked" : ""} /><span>No beef</span></label>
          <label class="check-line" style="margin:0;"><input type="checkbox" id="mp-nomut" ${mp.exclude_mutton ? "checked" : ""} /><span>No mutton</span></label>
          <label class="check-line" style="margin:0;"><input type="checkbox" id="mp-nodairy" ${mp.excluded_allergens.includes("dairy") ? "checked" : ""} /><span>Dairy-free</span></label>
          <label class="check-line" style="margin:0;"><input type="checkbox" id="mp-noegg" ${mp.excluded_allergens.includes("eggs") ? "checked" : ""} /><span>Egg-free</span></label>
        </div>
        <button type="button" class="btn btn-primary" id="mp-regen-btn">Generate fresh plan</button>
      </div>
    </div>

    <div class="weather-strip">
      <div>
        <div style="font-size:12px;color:#94a3b8;font-weight:600;">${esc(st.name)} · ${esc(st.city || "")}, ${esc(st.province)} · ${st.distance_km ?? 0} km · ${st.lat}°N, ${st.lon}°E · ${st.is_coastal ? "Coastal" : "Inland"}</div>
        <div style="font-size:13.5px;margin-top:3px;">${esc(w.advisory)}</div>
      </div>
      <div style="text-align:right;">
        <div class="weather-temp">${w.temp_c}°C</div>
        <div style="font-size:12px;color:#cbd5e1;">${esc(w.condition)} · ${w.humidity}% RH · ${w.source === "open_meteo_live" ? "Live weather" : w.source === "simulated_override" ? "Simulated" : "Regional profile"}</div>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi teal"><div class="kpi-label">Average calories / day</div><div class="kpi-val">${r.stats.avg_calories.toLocaleString()}</div><div class="kpi-sub">target ${mp.target_calories} (${r.stats.days_within_tolerance}/7 within ±12%)</div></div>
      <div class="kpi ${r.stats.avg_cost <= mp.budget_per_day ? "green" : "red"}"><div class="kpi-label">Average cost / day</div><div class="kpi-val">${fmtRs(r.stats.avg_cost)}</div><div class="kpi-sub">budget ${fmtRs(mp.budget_per_day)}</div></div>
      <div class="kpi"><div class="kpi-label">Protein &amp; daily meat</div><div class="kpi-val">${r.stats.avg_protein_g} g</div><div class="kpi-sub">${r.stats.meat_days_count ?? 7}/7 days with meat · ${r.stats.avg_fiber_g}g fiber · ${r.stats.avg_iron_mg}mg iron</div></div>
      <div class="kpi"><div class="kpi-label">Fits the location</div><div class="kpi-val">${r.stats.location_fit_pct}%</div><div class="kpi-sub">${esc(r.stats.excluded_coastal_note)}</div></div>
    </div>

    <div class="charts-row">
      <div class="card" style="margin-bottom:0;"><div class="card-title">Macro balance (energy share)</div>${renderMacroBarSvg(r.stats.macro_pct)}</div>
      <div class="card" style="margin-bottom:0;"><div class="card-title">Daily calories vs ±12% band</div>${renderCalorieChartSvg(r.daily_totals, mp.target_calories)}</div>
      <div class="card" style="margin-bottom:0;"><div class="card-title">Daily cost vs budget cap</div>${renderCostChartSvg(r.daily_totals, mp.budget_per_day)}</div>
    </div>

    <div class="card">
      <div class="card-title">Weekly menu grid <span class="subtle" style="font-weight:400;">(click any meal to see why it scored high or swap it)</span></div>
      <div class="menu-grid-wrap">
        <table>
          <thead><tr><th>Meal</th>${days.map((d) => `<th>${d}</th>`).join("")}</tr></thead>
          <tbody>
            ${[["breakfast","Breakfast (25%)"], ["lunch","Lunch (40%)"], ["dinner","Dinner (35%)"]].map(([mt, label]) => `
              <tr>
                <td style="font-weight:700;white-space:nowrap;">${label}</td>
                ${days.map((d) => {
                  const dish = r.plan[d][mt];
                  return `<td class="menu-cell" data-day="${d}" data-mt="${mt}">
                    <div class="menu-dish">${esc(dish.name)}</div>
                    <div class="menu-meta">${dish.calories} kcal · ${dish.protein_g}g P · Rs ${dish.cost_rs}</div>
                  </td>`;
                }).join("")}
              </tr>`).join("")}
            <tr style="background:var(--surface-alt);font-weight:700;">
              <td>Day total</td>
              ${r.daily_totals.map((dt) => `<td class="tabular" style="font-size:12px;">${dt.calories} kcal<br><span class="${dt.cost_rs <= mp.budget_per_day ? "st-green" : "st-red"}">Rs ${dt.cost_rs}</span><div class="subtle" style="font-weight:600;color:${dt.has_meat ? "var(--teal)" : "var(--text-subtle)"};">${dt.has_meat ? "✓ Meat" : "Veg"}</div></td>`).join("")}
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-title">Stock-adjusted shopping list for ${st.personnel_count} personnel · Est. total ${fmtRs(r.stats.total_shopping_cost_rs)}</div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Item</th><th class="num">Weekly needed</th><th class="num">In stock</th><th class="num">To order</th><th class="num">Est. cost</th><th>Stock status</th></tr></thead>
          <tbody>
            ${r.shopping_list.map((it) => `<tr>
              <td><strong>${esc(it.name)}</strong></td>
              <td class="num">${it.weekly_needed} ${esc(it.unit)}</td>
              <td class="num muted">${it.in_stock} ${esc(it.unit)}</td>
              <td class="num"><strong>${it.to_order} ${esc(it.unit)}</strong></td>
              <td class="num">${fmtRs(it.est_cost_rs)}</td>
              <td><span class="st-text ${it.stock_status === "low" ? "st-red" : it.stock_status === "amber" ? "st-amber" : "st-green"}">${esc(it.stock_status)}</span></td>
            </tr>`).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  bindWeekFilterBar(root, () => {
    state.menuResult = null;
    state.menuSavedStatus = null;
    state.menuDirty = false;
    viewMenuPlanner(root);
  });

  const stSel = document.getElementById("mp-st");
  if (stSel) stSel.onchange = () => {
    state.selectedStation = stSel.value;
    state.menuParams.station_id = stSel.value;
    state.menuResult = null;
    state.menuSavedStatus = null;
    state.menuDirty = false;
    viewMenuPlanner(root);
  };

  document.getElementById("mp-regen-btn").onclick = async () => {
    const allergens = [];
    if (document.getElementById("mp-nodairy").checked) allergens.push("dairy");
    if (document.getElementById("mp-noegg").checked) allergens.push("eggs");
    state.menuParams = {
      station_id: document.getElementById("mp-st").value,
      week_start: wk,
      target_calories: Number(document.getElementById("mp-cal").value) || 2800,
      budget_per_day: Number(document.getElementById("mp-bud").value) || 450,
      location_importance: document.getElementById("mp-loc").value,
      activity_profile: document.getElementById("mp-act").value,
      weather_mode: document.getElementById("mp-wmode").value,
      exclude_beef: document.getElementById("mp-nobeef").checked,
      exclude_mutton: document.getElementById("mp-nomut").checked,
      excluded_allergens: allergens,
    };
    state.menuResult = await api("/api/menus/generate", { method: "POST", body: state.menuParams });
    state.menuDirty = true;
    toast(`Generated fresh recommendation for ${state.menuResult.station.name} (${fmtWeekRange(wk)}).`, "ok");
    viewMenuPlanner(root);
  };

  const saveMenu = async (status) => {
    try {
      const res = await api("/api/menus/save", {
        method: "POST",
        body: {
          station_id: sid,
          week_start: wk,
          status,
          target_calories: Number(document.getElementById("mp-cal")?.value) || state.menuParams.target_calories,
          budget_per_day: Number(document.getElementById("mp-bud")?.value) || state.menuParams.budget_per_day,
          location_importance: document.getElementById("mp-loc")?.value || state.menuParams.location_importance,
          activity_profile: document.getElementById("mp-act")?.value || state.menuParams.activity_profile,
          weather_mode: document.getElementById("mp-wmode")?.value || state.menuParams.weather_mode,
          weather: r.weather,
          plan: r.plan,
          shopping_list: r.shopping_list,
          stats: r.stats,
        },
      });
      await refreshMeta();
      state.menuSavedStatus = { status: res.status, approved_by: res.approved_by, approved_at: res.approved_at };
      state.menuDirty = false;
      toast(res.message, "ok");
      viewMenuPlanner(root);
    } catch (err) { toast(err.message, "err"); }
  };
  document.getElementById("mn-save-draft").onclick = () => saveMenu("draft");
  document.getElementById("mn-save-app").onclick = () => saveMenu("approved");
  document.getElementById("mn-save-all").onclick = () => {
    const count = state.meta?.stations?.length || 23;
    openModal(
      `Approve menu for all ${count} stations?`,
      `Target week: ${fmtWeekRange(wk)} (${wk})`,
      `<div class="banner amber">This will overwrite and publish the current dish grid as <strong>approved</strong> for all ${count} stations for <strong>${esc(fmtWeekRange(wk))}</strong>.</div>
       <div class="btn-group">
         <button type="button" class="btn btn-primary" id="mn-all-confirm">Approve for all ${count} stations</button>
         <button type="button" class="btn btn-secondary" id="mn-all-cancel">Cancel</button>
       </div>`
    );
    document.getElementById("mn-all-cancel").onclick = closeModal;
    document.getElementById("mn-all-confirm").onclick = async () => {
      try {
        const res = await api("/api/menus/save-all", {
          method: "POST",
          body: {
            confirmed: true,
            week_start: wk,
            status: "approved",
            target_calories: Number(document.getElementById("mp-cal")?.value) || state.menuParams.target_calories,
            budget_per_day: Number(document.getElementById("mp-bud")?.value) || state.menuParams.budget_per_day,
            location_importance: document.getElementById("mp-loc")?.value || state.menuParams.location_importance,
            activity_profile: document.getElementById("mp-act")?.value || state.menuParams.activity_profile,
            weather_mode: document.getElementById("mp-wmode")?.value || state.menuParams.weather_mode,
            weather: r.weather,
            plan: r.plan,
            shopping_list: r.shopping_list,
            stats: r.stats,
          },
        });
        closeModal();
        await refreshMeta();
        state.menuSavedStatus = { status: res.status, approved_by: res.approved_by, approved_at: res.approved_at };
        state.menuDirty = false;
        toast(res.message, "ok");
        viewMenuPlanner(root);
      } catch (err) { toast(err.message, "err"); }
    };
  };

  root.querySelectorAll(".menu-cell").forEach((cell) => {
    cell.onclick = () => {
      const day = cell.getAttribute("data-day");
      const mt = cell.getAttribute("data-mt");
      const cur = r.plan[day][mt];
      const alts = (r.alternatives[mt] || []).slice(0, 8);
      const fs = cur.factor_scores || {};
      const html = `
        <div class="banner teal"><strong>Current:</strong> ${esc(cur.name)} — ${cur.calories} kcal · ${cur.protein_g}g P · ${cur.carbs_g}g C · ${cur.fat_g}g F · Rs ${cur.cost_rs}<br><span class="subtle">${esc(cur.nutrition_note)}</span></div>
        <div class="kpi-grid" style="grid-template-columns:repeat(3,1fr);">
          ${[["Climate fit", fs.climate], ["Location fit", fs.location], ["Calorie fit", fs.calories], ["Budget fit", fs.budget], ["Nutrition", fs.nutrition], ["Stock synergy", fs.stock]].map(([lbl, v]) => `
            <div class="kpi" style="padding:8px 12px;"><div class="kpi-label">${lbl}</div><div class="kpi-val" style="font-size:18px;">${v ?? 75}%</div></div>`).join("")}
        </div>
        <div class="card-title" style="margin-top:8px;">Swap with a ranked alternative</div>
        <div class="table-wrap"><table><thead><tr><th>Dish</th><th class="num">kcal</th><th class="num">Prot</th><th class="num">Rs</th><th></th></tr></thead>
        <tbody>${alts.map((a) => `<tr>
          <td><strong>${esc(a.name)}</strong><div class="subtle">${esc(a.nutrition_note)}</div></td>
          <td class="num">${a.calories}</td><td class="num">${a.protein_g}g</td><td class="num">${a.cost_rs}</td>
          <td><button type="button" class="btn btn-secondary btn-sm" data-swap-id="${esc(a.id)}">${a.id === cur.id ? "Selected" : "Use"}</button></td>
        </tr>`).join("")}</tbody></table></div>
      `;
      openModal(`${day} · ${mt.toUpperCase()}`, `Factor breakdown & alternatives for ${st.name} (${fmtWeekRange(wk)})`, html);
      document.querySelectorAll("[data-swap-id]").forEach((sb) => {
        sb.onclick = () => {
          const picked = alts.find((x) => x.id === sb.getAttribute("data-swap-id"));
          if (picked) {
            state.menuResult.plan[day][mt] = picked;
            const recalc = _recalcMenuTotalsAndStats(state.menuResult.plan, state.menuParams.target_calories, state.menuResult.stats);
            state.menuResult.daily_totals = recalc.daily_totals;
            state.menuResult.stats = recalc.stats;
            state.menuDirty = true;
            closeModal();
            toast(`Swapped ${day} ${mt} to ${picked.name}. Click Save and approve to publish.`, "ok");
            viewMenuPlanner(root);
          }
        };
      });
    };
  });
}

// ============================================================
// WORKFLOW 11: MEAL SERVICE LOG (STATION IN-CHARGE & COOK)
// ============================================================
async function viewMeals(root) {
  const sid = state.user.station_id || state.selectedStation;
  const activeDate = state.mealDate || state.meta.today;
  const data = await api(`/api/meals?station_id=${encodeURIComponent(sid)}&date=${encodeURIComponent(activeDate)}`);
  const loggedMap = {};
  data.logs.forEach((l) => { loggedMap[l.meal_type] = l; });
  const slot = state.mealSlot;
  const existing = loggedMap[slot];
  const planned = data.planned_menu[slot] || "Approved meal";
  const canLog = ["station_in_charge", "cook"].includes(state.user.role);
  const b = data.budget || {};
  const allDishes = data.dishes || [];
  const slotDishes = allDishes.filter((d) => d.meal_type === slot);
  const matchedPlanned = allDishes.find((d) => d.name.toLowerCase() === planned.toLowerCase()) || slotDishes[0] || allDishes[0];

  const todayIso = state.meta?.today || "2026-12-29";
  const isEditingExisting = Boolean(existing && canLog && state.editingMealId === existing.id);
  const matchedExistingDish = existing
    ? (allDishes.find((d) => d.name.toLowerCase() === String(existing.actual_menu || "").toLowerCase()) || matchedPlanned)
    : matchedPlanned;
  const initAsPlanned = isEditingExisting ? Boolean(existing.served_as_planned) : true;
  const initServed = isEditingExisting ? existing.people_served : data.people_present;
  const initReason = isEditingExisting ? (existing.deviation_reason || "") : "";
  const initCustomLabel = isEditingExisting && !existing.served_as_planned ? (existing.actual_menu || "") : "";

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Log a meal</h1>
        <p>Logging or updating a meal automatically updates ingredient deductions and your stock value balance.</p>
      </div>
      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
        <label for="ml-date" class="subtle" style="font-weight:600;margin:0;">Meal date</label>
        <div class="week-step-group" role="group" aria-label="Step meal date">
          <button type="button" class="week-step-btn" id="ml-prev-day" title="Previous day">‹</button>
          <input type="date" id="ml-date" value="${esc(data.date)}" style="border:0;height:30px;padding:2px 8px;width:142px;" aria-label="Meal date" />
          <button type="button" class="week-step-btn" id="ml-next-day" title="Next day">›</button>
        </div>
        ${data.date !== todayIso ? `<button type="button" class="btn btn-secondary btn-sm" id="ml-today-btn">Today (${esc(fmtShortDate(todayIso))})</button>` : ""}
        <div class="subtle">Present: <strong>${data.people_present}</strong> ${data.attendance_locked ? '<span style="color:var(--ok);font-weight:600;">(saved attendance)</span>' : '<span style="color:var(--warn);font-weight:600;">(full roster)</span>'}</div>
      </div>
    </div>
    ${renderWeekFilterBar(snapWeekMonday(data.date), { hideDatePicker: true })}
    <div class="kpi-grid">
      <div class="kpi teal"><div class="kpi-label">Current stock value</div><div class="kpi-val">${fmtRs(b.current_stock_value || 0)}</div><div class="kpi-sub">Updates immediately when meal is saved</div></div>
      <div class="kpi amber"><div class="kpi-label">Meal stock consumed</div><div class="kpi-val">${fmtRs(b.meal_stock_cost || 0)}</div><div class="kpi-sub">${data.logs.length} of 3 meals logged on ${esc(data.date)}</div></div>
      <div class="kpi green"><div class="kpi-label">Remaining cash budget</div><div class="kpi-val">${fmtRs(b.remaining_budget || 0)}</div><div class="kpi-sub">Allocated ${fmtRs(b.total_allocated || 0)}</div></div>
    </div>
    <div class="card">
      <div class="card-title"><span class="step-num">1</span> Which meal?</div>
      <div class="meal-slots">
        ${[["breakfast","Breakfast 7–9 am"], ["lunch","Lunch 12–2 pm"], ["dinner","Dinner 7–9 pm"]].map(([k, lbl]) => `
          <button type="button" class="slot-btn ${slot === k ? "active" : ""} ${loggedMap[k] ? "done" : ""}" data-slot="${k}">
            ${loggedMap[k] ? "✓ " : ""}${lbl}
          </button>`).join("")}
      </div>

      ${existing && !isEditingExisting ? `
        <div class="banner green" style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;">
          <div>
            ✓ ${slot.toUpperCase()} logged for ${esc(data.date)} — ${existing.people_served} served (${esc(existing.actual_menu)}). Stock value deducted: <strong>${fmtRs(existing.meal_stock_cost || 0)}</strong>.
            ${existing.deviation_reason ? `<br><span class="subtle">Change reason: ${esc(existing.deviation_reason)}</span>` : ""}
            ${existing.photo_reused_flag ? `<br><span class="st-text st-red">▲ Photo fingerprint matched an earlier upload.</span>` : ""}
          </div>
          ${canLog ? `<button type="button" class="btn btn-secondary btn-sm" id="ml-edit-btn">Edit / update ${slot}</button>` : ""}
        </div>
        ${(existing.stock_deductions || []).length ? `
          <div class="card-title" style="margin-top:12px;">Stock deducted for this meal</div>
          <div class="table-wrap"><table>
            <thead><tr><th>Ingredient</th><th class="num">Qty deducted</th><th class="num">Value deducted</th></tr></thead>
            <tbody>${existing.stock_deductions.map((d) => `<tr><td><strong>${esc(d.item_name)}</strong></td><td class="num">${d.qty_used} ${esc(d.unit)}</td><td class="num st-red">−${fmtRs(d.total_cost)}</td></tr>`).join("")}</tbody>
          </table></div>` : ""}
      ` : `
        <div class="card-title"><span class="step-num">2</span> ${isEditingExisting ? `Update ${slot} for ${esc(fmtShortDate(data.date))}` : `What was served for ${slot}?`}</div>
        ${isEditingExisting ? `<div class="banner amber">Editing saved entry for <strong>${esc(data.date)}</strong>. Saving recalculates ingredient deductions and records the change in the audit trail.</div>` : ""}
        ${(() => {
          const pm = data.planned_menu || {};
          if (pm.status === "approved" && !pm.is_fallback) {
            return `<div class="banner green"><strong>HQ-approved menu for this week (${esc(pm.menu_week || "")}):</strong> ${esc(planned)}${pm.approved_by ? ` <span class="subtle">· Approved by ${esc(pm.approved_by)}</span>` : ""}</div>`;
          }
          if (pm.status === "draft" && !pm.is_fallback) {
            return `<div class="banner amber"><strong>Draft menu (not yet approved by HQ) for ${esc(pm.menu_week || "")}:</strong> ${esc(planned)}</div>`;
          }
          if (pm.status === "approved" && pm.is_fallback) {
            return `<div class="banner amber"><strong>No menu approved for ${esc(snapWeekMonday(data.date))} yet — showing prior approved menu (${esc(pm.menu_week || "")}):</strong> ${esc(planned)}</div>`;
          }
          return `<div class="banner info"><strong>Default menu (no HQ-approved menu saved yet):</strong> ${esc(planned)}</div>`;
        })()}
        <div class="radio-row">
          <label class="radio-label"><input type="radio" name="ml-plan" value="yes" ${initAsPlanned ? "checked" : ""} /> Yes, as planned</label>
          <label class="radio-label"><input type="radio" name="ml-plan" value="no" ${!initAsPlanned ? "checked" : ""} /> No, it was different</label>
        </div>
        <div id="ml-dev-fields" class="${initAsPlanned ? "hidden" : ""} form-grid">
          <div class="form-row"><label for="ml-dish">Select dish served (for exact stock deduction)</label>
            <select id="ml-dish">${allDishes.map((d) => `<option value="${esc(d.id)}" ${matchedExistingDish && d.id === matchedExistingDish.id ? "selected" : ""}>[${esc(d.meal_type)}] ${esc(d.name)}</option>`).join("")}</select>
          </div>
          <div class="form-row"><label for="ml-actual">Actual menu label (optional override)</label><input type="text" id="ml-actual" value="${esc(initCustomLabel)}" placeholder="Leave blank to use selected dish" /></div>
          <div class="form-row"><label for="ml-reason">Reason for change</label><input type="text" id="ml-reason" value="${esc(initReason)}" placeholder="e.g. Fresh chicken delayed" /></div>
        </div>
        <div class="card-title" style="margin-top:10px;"><span class="step-num">3</span> How many people ate?</div>
        <div class="form-row" style="max-width:220px;">
          <input type="number" id="ml-served" value="${initServed}" min="1" />
          <div id="ml-hc-warn" class="subtle">${initServed === data.people_present ? `Matches present headcount (${data.people_present}).` : `Present headcount for ${esc(data.date)} is ${data.people_present}.`}</div>
        </div>
        <div id="ml-deduct-preview" class="banner teal" style="margin-top:10px;"></div>
        <div class="card-title" style="margin-top:10px;"><span class="step-num">4</span> Photo of the food (proof${isEditingExisting ? " — optional update" : ""})</div>
        <input type="file" id="ml-photo" accept="image/*" />
        ${state.mealPhoto ? `<img src="${esc(state.mealPhoto)}" class="photo-preview" alt="Meal preview" />` : ""}
        <div id="ml-msg"></div>
        <div class="btn-group" style="margin-top:12px;">
          <button type="button" class="btn btn-primary" id="ml-save-btn" ${canLog ? "" : "disabled"}>${isEditingExisting ? `Save changes to ${slot}` : `Save ${slot} & deduct stock`}</button>
          ${isEditingExisting ? `<button type="button" class="btn btn-secondary" id="ml-cancel-edit-btn">Cancel</button>` : ""}
        </div>
      `}
    </div>
  `;
  bindWeekFilterBar(root, () => {
    state.editingMealId = null;
    state.mealPhoto = "";
    viewMeals(root);
  });
  const setMealDateAndReload = (val) => {
    if (!val || !/^\d{4}-\d{2}-\d{2}$/.test(val)) return;
    state.mealDate = val;
    state.selectedWeek = snapWeekMonday(val);
    state.editingMealId = null;
    state.mealPhoto = "";
    viewMeals(root);
  };
  const mlDateEl = document.getElementById("ml-date");
  if (mlDateEl) mlDateEl.onchange = (e) => setMealDateAndReload(e.target.value);
  const mlPrevBtn = document.getElementById("ml-prev-day");
  if (mlPrevBtn) mlPrevBtn.onclick = () => setMealDateAndReload(shiftDate(data.date, -1));
  const mlNextBtn = document.getElementById("ml-next-day");
  if (mlNextBtn) mlNextBtn.onclick = () => setMealDateAndReload(shiftDate(data.date, 1));
  const mlTodayBtn = document.getElementById("ml-today-btn");
  if (mlTodayBtn) mlTodayBtn.onclick = () => setMealDateAndReload(todayIso);
  root.querySelectorAll("[data-slot]").forEach((b) => {
    b.onclick = () => {
      state.mealSlot = b.getAttribute("data-slot");
      state.editingMealId = null;
      state.mealPhoto = "";
      viewMeals(root);
    };
  });

  const editBtn = document.getElementById("ml-edit-btn");
  if (editBtn && existing) {
    editBtn.onclick = () => {
      state.editingMealId = existing.id;
      state.mealPhoto = "";
      viewMeals(root);
    };
  }

  if (!existing || isEditingExisting) {
    const cancelBtn = document.getElementById("ml-cancel-edit-btn");
    if (cancelBtn) cancelBtn.onclick = () => {
      state.editingMealId = null;
      state.mealPhoto = "";
      viewMeals(root);
    };
    const updatePreview = () => {
      const asPlanned = document.querySelector('input[name="ml-plan"]:checked').value === "yes";
      const dishSel = document.getElementById("ml-dish");
      const dish = asPlanned ? matchedPlanned : (allDishes.find((d) => d.id === dishSel.value) || matchedExistingDish);
      const served = Number(document.getElementById("ml-served").value) || 0;
      const box = document.getElementById("ml-deduct-preview");
      if (!dish || served <= 0) { box.innerHTML = ""; return; }
      let tot = 0;
      const parts = (dish.ingredients || []).map((i) => {
        const q = Math.round(served * Number(i.qty_per_person) * 100) / 100;
        const val = q * Number(i.standard_price || 100);
        tot += val;
        return `${esc(i.item_name)}: <strong>${q} ${esc(i.unit)}</strong>`;
      });
      box.innerHTML = `<strong>Live stock deduction preview (${esc(dish.name)} × ${served}):</strong> ${parts.join(" · ")}<br>Est. stock value balance reduction: <strong>−${fmtRs(tot)}</strong>`;
    };
    document.querySelectorAll('input[name="ml-plan"]').forEach((r) => {
      r.onchange = () => {
        document.getElementById("ml-dev-fields").classList.toggle("hidden", r.value === "yes");
        updatePreview();
      };
    });
    const dishSel = document.getElementById("ml-dish");
    if (dishSel) dishSel.onchange = updatePreview;
    document.getElementById("ml-served").oninput = (e) => {
      const n = Number(e.target.value) || 0;
      const pct = Math.abs(n - data.people_present) / Math.max(1, data.people_present);
      const w = document.getElementById("ml-hc-warn");
      if (pct > 0.15) { w.className = "st-text st-red"; w.textContent = `▲ Differs >15% from present staff (${data.people_present}).`; }
      else { w.className = "subtle"; w.textContent = `Within 15% of present headcount (${data.people_present}).`; }
      updatePreview();
    };
    updatePreview();
    document.getElementById("ml-photo").onchange = (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const rd = new FileReader();
      rd.onload = () => { state.mealPhoto = String(rd.result || ""); viewMeals(root); };
      rd.readAsDataURL(file);
    };
    document.getElementById("ml-save-btn").onclick = async () => {
      const asPlanned = document.querySelector('input[name="ml-plan"]:checked').value === "yes";
      const chosenDishId = asPlanned ? (matchedPlanned ? matchedPlanned.id : "") : document.getElementById("ml-dish").value;
      const chosenDish = allDishes.find((d) => d.id === chosenDishId);
      const customLabel = asPlanned ? "" : (document.getElementById("ml-actual").value.trim() || (chosenDish ? chosenDish.name : ""));
      try {
        const payload = {
          station_id: sid,
          date: data.date,
          meal_type: slot,
          served_as_planned: asPlanned,
          dish_id: chosenDishId,
          actual_menu: customLabel,
          deviation_reason: asPlanned ? "" : document.getElementById("ml-reason").value.trim(),
          people_served: Number(document.getElementById("ml-served").value),
          photo_data: state.mealPhoto,
        };
        const res = isEditingExisting
          ? await api(`/api/meals/${existing.id}`, { method: "PATCH", body: payload })
          : await api("/api/meals", { method: "POST", body: payload });
        state.editingMealId = null;
        state.mealPhoto = "";
        toast(res.message, res.photo_reused || res.headcount_flag ? "warn" : "ok");
        viewMeals(root);
      } catch (err) {
        document.getElementById("ml-msg").innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
      }
    };
  }
}

// ============================================================
// WORKFLOW 12: ANONYMOUS MEAL FEEDBACK TABLET
// ============================================================
function feedbackCardHtml(isKiosk) {
  const faces = [
    [1, "Poor"], [2, "Not good"], [3, "OK"], [4, "Good"], [5, "Very good"],
  ];
  if (!state.token || !state.user) {
    return `
      <h1 style="font-size:24px;font-weight:800;letter-spacing:-0.02em;">Sign in to rate your meal</h1>
      <p class="muted" style="margin-top:4px;">Enter your Personal / Service ID so each user login submits only one rating per meal. Your score stays anonymous in staff reports.</p>
      <div id="fb-login-err"></div>
      <form id="fb-login-form" style="margin-top:16px;max-width:420px;">
        <div class="form-row">
          <label for="fb-login-st">Station</label>
          <select id="fb-login-st">${stationOptionsHtml(state.feedbackStation)}</select>
        </div>
        <div class="form-row">
          <label for="fb-member-id">Personal / Service ID</label>
          <input type="text" id="fb-member-id" placeholder="e.g. SEP-1042" required />
        </div>
        <button type="submit" class="btn btn-primary btn-block">Continue to rating</button>
      </form>
    `;
  }
  if (state.feedbackThankYou) {
    return `<div style="text-align:center;padding:42px 16px;">
      <div style="font-size:44px;color:var(--green);font-weight:800;">✓</div>
      <h2 style="font-size:24px;margin-top:8px;">Thank you for your feedback</h2>
      <p class="muted" style="margin-top:6px;">Your rating for <strong>${esc(state.feedbackMeal)}</strong> was saved anonymously. This login cannot rate ${esc(state.feedbackMeal)} again today.</p>
    </div>`;
  }
  const alreadyRated = Boolean(state.ratedMeals && state.ratedMeals[state.feedbackMeal]);
  return `
    <h1 style="font-size:26px;font-weight:800;letter-spacing:-0.02em;">How was your meal?</h1>
    <p class="muted" style="margin-top:4px;">Signed in as <strong>${esc(state.user.name)}</strong>. Only one rating per meal is allowed per login; scores stay anonymous in reports.</p>
    <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-top:18px;">
      <div class="radio-row" style="margin:0;">
        ${["breakfast","lunch","dinner"].map((m) => {
          const done = Boolean(state.ratedMeals && state.ratedMeals[m]);
          return `<label class="radio-label"><input type="radio" name="fb-meal" value="${m}" ${state.feedbackMeal === m ? "checked" : ""} /> ${m[0].toUpperCase() + m.slice(1)}${done ? ' <span class="st-text st-green">✓ Rated</span>' : ""}</label>`;
        }).join("")}
      </div>
      ${isKiosk ? `<select id="fb-st" style="width:220px;">${stationOptionsHtml(state.feedbackStation)}</select>` : ""}
    </div>
    ${alreadyRated ? `<div class="banner green" style="margin-top:18px;">✓ You have already submitted feedback for <strong>${esc(state.feedbackMeal)}</strong> today. Only one rating per login is accepted.</div>` : ""}
    <div class="faces-row" style="${alreadyRated ? "opacity:0.45;" : ""}">
      ${faces.map(([r, lbl]) => `
        <button type="button" class="face-btn" data-rate="${r}" ${alreadyRated ? "disabled" : ""}>
          ${ratingFaceSvg(r, 48)}
          <span>${lbl}</span>
        </button>`).join("")}
    </div>
    <p class="subtle">Station tablet mode. Each login can submit once per meal per day; averages are shown to staff only when at least 5 people have answered.</p>
  `;
}

function renderFeedbackKiosk() {
  return `
    <div class="kiosk-page">
      <div class="kiosk-bar">
        <div style="font-weight:700;">MMAS · Meal feedback tablet</div>
        <button type="button" class="switch-btn" style="margin:0;width:auto;" id="kiosk-exit-btn">${state.user?.role === "mess_member" ? "Switch person / exit" : "Exit tablet mode"}</button>
      </div>
      <div class="kiosk-body"><div class="kiosk-card">${feedbackCardHtml(true)}</div></div>
    </div>
  `;
}

async function viewFeedbackInApp(root) {
  const sid = state.user.station_id || state.selectedStation;
  state.feedbackStation = sid;
  const [sum, myStatus] = await Promise.all([
    api(`/api/feedback/summary?station_id=${encodeURIComponent(sid)}`),
    api("/api/feedback/my-status"),
  ]);
  state.ratedMeals = myStatus.rated || { breakfast: false, lunch: false, dinner: false };
  root.innerHTML = `
    <div class="card">${feedbackCardHtml(false)}</div>
    <div class="card">
      <div class="card-title">Today's anonymous summary (5-rating privacy threshold)</div>
      <div class="kpi-grid">
        ${["breakfast","lunch","dinner"].map((m) => {
          const info = sum.meals[m];
          return `<div class="kpi">
            <div class="kpi-label">${m[0].toUpperCase() + m.slice(1)}</div>
            <div class="kpi-val">${info.hidden ? "Hidden" : info.average + " / 5"}</div>
            <div class="kpi-sub">${info.count} rating(s)${info.hidden ? " · needs ≥5 to show avg" : ""}</div>
          </div>`;
        }).join("")}
      </div>
    </div>
  `;
  bindFeedbackEvents(false);
}

function bindFeedbackEvents(isKiosk) {
  const exit = document.getElementById("kiosk-exit-btn");
  if (exit) exit.onclick = () => {
    state.kioskMode = false;
    state.feedbackThankYou = false;
    if (state.user?.role === "mess_member") {
      state.token = null;
      state.user = null;
      state.ratedMeals = { breakfast: false, lunch: false, dinner: false };
    }
    renderApp();
  };
  const loginForm = document.getElementById("fb-login-form");
  if (loginForm) {
    loginForm.onsubmit = async (e) => {
      e.preventDefault();
      const mid = (document.getElementById("fb-member-id").value || "").trim();
      const stId = document.getElementById("fb-login-st").value;
      if (!mid) return;
      try {
        const res = await api("/api/auth/login", {
          method: "POST",
          body: { mode: "demo", role: "mess_member", station_id: stId, member_id: mid },
        });
        state.token = res.token;
        state.user = res.user;
        state.feedbackStation = stId;
        const myStatus = await api("/api/feedback/my-status");
        state.ratedMeals = myStatus.rated || { breakfast: false, lunch: false, dinner: false };
        renderApp();
      } catch (err) {
        document.getElementById("fb-login-err").innerHTML = `<div class="banner red">${esc(err.message)}</div>`;
      }
    };
    return;
  }
  const st = document.getElementById("fb-st");
  if (st) st.onchange = () => { state.feedbackStation = st.value; };
  document.querySelectorAll('input[name="fb-meal"]').forEach((r) => {
    r.onchange = () => { state.feedbackMeal = r.value; renderApp(); };
  });
  document.querySelectorAll("[data-rate]").forEach((btn) => {
    btn.onclick = async () => {
      const meal = state.feedbackMeal;
      try {
        await api("/api/feedback", {
          method: "POST",
          body: {
            station_id: state.feedbackStation,
            meal_type: meal,
            rating: Number(btn.getAttribute("data-rate")),
          },
        });
        state.ratedMeals[meal] = true;
        state.feedbackThankYou = true;
        renderApp();
        setTimeout(() => {
          state.feedbackThankYou = false;
          renderApp();
        }, 1600);
      } catch (err) {
        if (err.status === 409) {
          state.ratedMeals[meal] = true;
          renderApp();
        }
        toast(err.message, "err");
      }
    };
  });
}

// ============================================================
// WORKFLOW 14: HQ OVERVIEW — PAKISTAN MAP, MULTI-FILTERS & DOSSIER
// ============================================================
const hqOverviewState = {
  search: "",
  province: "",
  stationType: "",
  level: "",
  signal: "",
  geography: "",
  reportStatus: "",
  flagFilter: "",
  minScore: 0,
  sortBy: "score_desc",
  viewMode: "map_split", // map_split | map_only | grid | table
  colorBy: "score",
  sizeBy: "score",
  labelMode: "both",
  selectedStationId: null,
  mapView: null, // { x, y, w, h, preset }
};

function hqMatchesFilters(s, f) {
  if (f.search) {
    const q = f.search.toLowerCase();
    const topR = (s.top_reasons || []).map((r) => r.reason).join(" ");
    const blob = `${s.station_id} ${s.station_name} ${s.short_name} ${s.city} ${s.province} ${topR}`.toLowerCase();
    if (!blob.includes(q)) return false;
  }
  if (f.province && s.province !== f.province) return false;
  if (f.stationType && s.station_type !== f.stationType) return false;
  if (f.level && s.level !== f.level) return false;
  if (f.signal && s.signal_quality !== f.signal) return false;
  if (f.geography === "coastal" && !s.is_coastal) return false;
  if (f.geography === "inland" && s.is_coastal) return false;
  if (f.reportStatus && (s.latest_report_status || "none") !== f.reportStatus) return false;
  if (Number(s.score || 0) < Number(f.minScore || 0)) return false;

  switch (f.flagFilter) {
    case "weak_proof": if (!s.weak_proof_count) return false; break;
    case "shortage": if (!s.shortage_count && !(s.max_shortage_pct > 1)) return false; break;
    case "deviation": if (!s.deviations_count) return false; break;
    case "high_price": if (!s.high_price_count) return false; break;
    case "overdue": if (!s.overdue_findings) return false; break;
    case "remote_20": if ((s.distance_km || 0) <= 20) return false; break;
    case "report_missing": if (s.latest_report_status && s.latest_report_status !== "none") return false; break;
    case "report_sent": if (!s.latest_report_status || s.latest_report_status === "none") return false; break;
    case "pending_sunday": if (s.has_sunday_count) return false; break;
    case "low_rating": if (s.feedback_avg === null || s.feedback_avg === undefined || s.feedback_avg >= 3.5) return false; break;
    default: break;
  }
  return true;
}

function hqSortStations(list, sortBy) {
  const arr = [...list];
  const cmp = {
    score_desc: (a, b) => b.score - a.score || a.station_id.localeCompare(b.station_id),
    score_asc: (a, b) => a.score - b.score || a.station_id.localeCompare(b.station_id),
    id_asc: (a, b) => a.station_id.localeCompare(b.station_id),
    spend_desc: (a, b) => (b.weekly_spend || 0) - (a.weekly_spend || 0),
    budget_desc: (a, b) => (b.budget_used_pct || 0) - (a.budget_used_pct || 0),
    weak_desc: (a, b) => (b.weak_proof_count || 0) - (a.weak_proof_count || 0) || b.score - a.score,
    personnel_desc: (a, b) => (b.personnel_count || 0) - (a.personnel_count || 0),
    distance_desc: (a, b) => (b.distance_km || 0) - (a.distance_km || 0),
    meals_desc: (a, b) => (b.meals_logged || 0) - (a.meals_logged || 0),
    price_desc: (a, b) => (b.price_index || 0) - (a.price_index || 0),
  };
  arr.sort(cmp[sortBy] || cmp.score_desc);
  return arr;
}

function hqExportCsv(stations, weekStart) {
  const cols = [
    "station_id", "station_name", "station_type", "city", "province", "lat", "lon",
    "signal_quality", "distance_km", "personnel_count", "score", "level",
    "total_allocated", "weekly_spend", "total_purchases", "remaining_budget", "budget_used_pct",
    "weak_proof_count", "high_price_count", "shortage_count", "max_shortage_pct",
    "meals_logged", "meals_served", "deviations_count", "attendance_days_logged",
    "feedback_count", "feedback_avg", "open_findings", "overdue_findings", "latest_report_status",
  ];
  const escCsv = (v) => {
    const s = v === null || v === undefined ? "" : String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const lines = [cols.join(",")];
  for (const st of stations) {
    lines.push(cols.map((c) => escCsv(st[c])).join(","));
  }
  const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `MMAS_overview_${weekStart || "week"}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

async function viewHqOverview(root) {
  const wk = state.selectedWeek === "all" ? (state.meta.previous_week_start || state.meta.week_start) : state.selectedWeek;
  const data = await api(`/api/hq/overview?week_start=${encodeURIComponent(wk)}`);
  const allStations = data.stations || [];
  if (!hqOverviewState.mapView && window.MMASMap) {
    const vb = window.MMASMap.getPresetViewBox("all");
    hqOverviewState.mapView = { ...vb, preset: "all" };
  }

  function countActiveFilters() {
    const f = hqOverviewState;
    let n = 0;
    if (f.search) n++;
    if (f.province) n++;
    if (f.stationType) n++;
    if (f.level) n++;
    if (f.signal) n++;
    if (f.geography) n++;
    if (f.reportStatus) n++;
    if (f.flagFilter) n++;
    if (Number(f.minScore) > 0) n++;
    return n;
  }

  function renderOverview() {
    const f = hqOverviewState;
    const filtered = hqSortStations(allStations.filter((s) => hqMatchesFilters(s, f)), f.sortBy);
    const visIds = new Set(filtered.map((s) => s.station_id));
    const activeCount = countActiveFilters();

    const highCnt = filtered.filter((s) => s.level === "High").length;
    const medCnt = filtered.filter((s) => s.level === "Medium").length;
    const lowCnt = filtered.filter((s) => s.level === "Low").length;
    const avgScore = filtered.length ? (filtered.reduce((a, s) => a + Number(s.score || 0), 0) / filtered.length).toFixed(1) : "0.0";
    const totalSpend = filtered.reduce((a, s) => a + Number(s.weekly_spend || 0), 0);
    const totalMeals = filtered.reduce((a, s) => a + Number(s.meals_served || 0), 0);
    const totalWeak = filtered.reduce((a, s) => a + Number(s.weak_proof_count || 0), 0);
    const totalShort = filtered.reduce((a, s) => a + Number(s.shortage_count || 0), 0);
    const totalPers = filtered.reduce((a, s) => a + Number(s.personnel_count || 0), 0);
    const repSent = filtered.filter((s) => s.latest_report_status && s.latest_report_status !== "none").length;

    // Province stats (always computed over ALL stations so bars stay clickable to filter)
    const provinces = ["Punjab", "Sindh", "KP", "Balochistan"];
    const provStats = provinces.map((pr) => {
      const items = allStations.filter((s) => s.province === pr);
      const avg = items.length ? items.reduce((a, x) => a + Number(x.score || 0), 0) / items.length : 0;
      const hi = items.filter((x) => x.level === "High").length;
      return { name: pr, count: items.length, avg: Number(avg.toFixed(1)), high: hi };
    });
    const maxProvAvg = Math.max(10, ...provStats.map((p) => p.avg));

    const lookFirst = filtered.filter((s) => s.score >= 9).slice(0, 8);
    const legendItems = window.MMASMap ? window.MMASMap.legendForColorBy(f.colorBy) : [];

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1>HQ overview</h1>
          <p>Interactive Pakistan map &amp; multi-filter weekly performance dashboard (${esc(data.week_start)} to ${esc(data.week_end)}). Scores are prompts to check, never proof.</p>
        </div>
        <div class="btn-group">
          <div class="tabs" style="margin:0;">
            <button type="button" class="tab-btn ${f.viewMode === "map_split" ? "active" : ""}" data-vm="map_split">Map + Insights</button>
            <button type="button" class="tab-btn ${f.viewMode === "map_only" ? "active" : ""}" data-vm="map_only">Full Map</button>
            <button type="button" class="tab-btn ${f.viewMode === "grid" ? "active" : ""}" data-vm="grid">Station Grid</button>
            <button type="button" class="tab-btn ${f.viewMode === "table" ? "active" : ""}" data-vm="table">Data Table</button>
          </div>
          <button type="button" class="btn btn-secondary btn-sm" id="hq-export-csv">Export CSV</button>
        </div>
      </div>

      ${renderWeekFilterBar(wk)}
      ${!data.week_has_data ? `<div class="banner info">No operational entries recorded yet for week <strong>${esc(data.week_start)} to ${esc(data.week_end)}</strong> (${data.summary?.visits_scheduled || 0} follow-up inspection visit(s) scheduled). Switch to <strong>Previous week</strong> to view the fully populated weekly report.</div>` : ""}

      <!-- Multi-faceted filter toolbar -->
      <div class="card hq-filter-card">
        <div class="hq-filter-top">
          <div class="hq-search-box">
            <span class="hq-search-icon">⌕</span>
            <input type="text" id="hq-f-search" placeholder="Search ID, station name, city, or issue..." value="${esc(f.search)}" />
          </div>
          <div class="btn-group">
            <span class="subtle">Showing <strong>${filtered.length}</strong> of ${allStations.length} stations${activeCount ? ` · ${activeCount} filter(s) active` : ""}</span>
            ${activeCount ? `<button type="button" class="btn btn-secondary btn-sm" id="hq-f-reset">Reset filters</button>` : ""}
          </div>
        </div>

        <div class="hq-filter-grid">
          <div class="hq-filter-field">
            <label for="hq-f-prov">Province</label>
            <select id="hq-f-prov">
              <option value="">All provinces</option>
              ${provinces.map((p) => `<option value="${p}" ${f.province === p ? "selected" : ""}>${p}</option>`).join("")}
            </select>
          </div>
          <div class="hq-filter-field">
            <label for="hq-f-type">Station type</label>
            <select id="hq-f-type">
              <option value="">All types</option>
              ${["DES"].map((t) => `<option value="${t}" ${f.stationType === t ? "selected" : ""}>${t}</option>`).join("")}
            </select>
          </div>
          <div class="hq-filter-field">
            <label for="hq-f-level">Warning level</label>
            <select id="hq-f-level">
              <option value="">All levels</option>
              <option value="High" ${f.level === "High" ? "selected" : ""}>High (≥22)</option>
              <option value="Medium" ${f.level === "Medium" ? "selected" : ""}>Medium (9–21)</option>
              <option value="Low" ${f.level === "Low" ? "selected" : ""}>Low (&lt;9)</option>
            </select>
          </div>
          <div class="hq-filter-field">
            <label for="hq-f-signal">Signal quality</label>
            <select id="hq-f-signal">
              <option value="">All signals</option>
              <option value="good" ${f.signal === "good" ? "selected" : ""}>Good (24h)</option>
              <option value="weak" ${f.signal === "weak" ? "selected" : ""}>Weak (72h)</option>
              <option value="remote" ${f.signal === "remote" ? "selected" : ""}>Remote (120h)</option>
            </select>
          </div>
          <div class="hq-filter-field">
            <label for="hq-f-geo">Geography</label>
            <select id="hq-f-geo">
              <option value="">Coastal &amp; Inland</option>
              <option value="coastal" ${f.geography === "coastal" ? "selected" : ""}>Coastal only</option>
              <option value="inland" ${f.geography === "inland" ? "selected" : ""}>Inland only</option>
            </select>
          </div>
          <div class="hq-filter-field">
            <label for="hq-f-rep">Weekly report</label>
            <select id="hq-f-rep">
              <option value="">Any report status</option>
              <option value="approved" ${f.reportStatus === "approved" ? "selected" : ""}>Approved</option>
              <option value="submitted" ${f.reportStatus === "submitted" ? "selected" : ""}>Submitted</option>
              <option value="audit_flagged" ${f.reportStatus === "audit_flagged" ? "selected" : ""}>Audit flagged</option>
              <option value="returned" ${f.reportStatus === "returned" ? "selected" : ""}>Returned</option>
              <option value="none" ${f.reportStatus === "none" ? "selected" : ""}>Not submitted</option>
            </select>
          </div>
          <div class="hq-filter-field">
            <label for="hq-f-sort">Sort by</label>
            <select id="hq-f-sort">
              <option value="score_desc" ${f.sortBy === "score_desc" ? "selected" : ""}>Highest score</option>
              <option value="score_asc" ${f.sortBy === "score_asc" ? "selected" : ""}>Lowest score</option>
              <option value="id_asc" ${f.sortBy === "id_asc" ? "selected" : ""}>Station ID</option>
              <option value="spend_desc" ${f.sortBy === "spend_desc" ? "selected" : ""}>Highest weekly spend</option>
              <option value="budget_desc" ${f.sortBy === "budget_desc" ? "selected" : ""}>Highest budget used %</option>
              <option value="weak_desc" ${f.sortBy === "weak_desc" ? "selected" : ""}>Most weak proofs</option>
              <option value="personnel_desc" ${f.sortBy === "personnel_desc" ? "selected" : ""}>Most personnel</option>
              <option value="distance_desc" ${f.sortBy === "distance_desc" ? "selected" : ""}>Farthest (km)</option>
              <option value="meals_desc" ${f.sortBy === "meals_desc" ? "selected" : ""}>Most meals logged</option>
              <option value="price_desc" ${f.sortBy === "price_desc" ? "selected" : ""}>Highest price index</option>
            </select>
          </div>
          <div class="hq-filter-field">
            <label for="hq-f-minscore">Min score: <span id="hq-f-minscore-val">${f.minScore}</span></label>
            <input type="range" id="hq-f-minscore" min="0" max="40" step="1" value="${f.minScore}" />
          </div>
        </div>

        <div class="hq-chip-row">
          <span class="subtle" style="margin-right:4px;font-weight:700;">Quick flags:</span>
          ${[
            ["", "All"],
            ["weak_proof", "Weak proofs"],
            ["shortage", "Ration shortage"],
            ["deviation", "Meal deviations"],
            ["high_price", "High price >25%"],
            ["overdue", "Overdue findings"],
            ["remote_20", "Distance >20 km"],
            ["report_sent", "Report sent"],
            ["report_missing", "Report missing"],
            ["pending_sunday", "Pending Sunday count"],
            ["low_rating", "Low rating (<3.5)"],
          ].map(([val, lbl]) => `<button type="button" class="hq-chip ${f.flagFilter === val ? "active" : ""}" data-flag="${val}">${lbl}</button>`).join("")}
        </div>
      </div>

      <!-- Dynamic KPI Strip reflecting current filter selection -->
      <div class="kpi-grid">
        <div class="kpi red" style="cursor:pointer;" data-kpi-lvl="High"><div class="kpi-label">High priority (≥22)</div><div class="kpi-val">${highCnt}</div><div class="kpi-sub">avg score: ${avgScore}</div></div>
        <div class="kpi amber" style="cursor:pointer;" data-kpi-lvl="Medium"><div class="kpi-label">Medium (9–21)</div><div class="kpi-val">${medCnt}</div><div class="kpi-sub">${lowCnt} low-priority</div></div>
        <div class="kpi green" style="cursor:pointer;" data-kpi-lvl="Low"><div class="kpi-label">Low (&lt;9)</div><div class="kpi-val">${lowCnt}</div><div class="kpi-sub">${totalPers.toLocaleString()} personnel</div></div>
        <div class="kpi teal"><div class="kpi-label">Weekly spend</div><div class="kpi-val" style="font-size:21px;">${fmtRs(totalSpend)}</div><div class="kpi-sub">${totalMeals.toLocaleString()} meals served</div></div>
        <div class="kpi ${totalWeak > 0 ? "amber" : "green"}"><div class="kpi-label">Weak proofs / shortages</div><div class="kpi-val">${totalWeak} / ${totalShort}</div><div class="kpi-sub">${repSent} of ${filtered.length} report(s) sent</div></div>
        <div class="kpi"><div class="kpi-label">Shops / Sync / Overdue</div><div class="kpi-val">${data.summary.pending_shops} / ${data.summary.flagged_sync} / ${data.summary.overdue_findings}</div><div class="kpi-sub">pending HQ action</div></div>
      </div>

      ${f.viewMode === "map_split" || f.viewMode === "map_only" ? `
        <div class="hq-main-split ${f.viewMode === "map_only" ? "map-only" : ""}">
          <div class="card pk-map-card">
            <div class="pk-map-head">
              <div class="card-title" style="margin:0;">Pakistan DES Locations (${filtered.length} highlighted)</div>
              <div class="pk-map-controls">
                <select id="pk-color-by" title="Color circles by">
                  <option value="score" ${f.colorBy === "score" ? "selected" : ""}>Color: Warning score</option>
                  <option value="budget_used_pct" ${f.colorBy === "budget_used_pct" ? "selected" : ""}>Color: Budget used %</option>
                  <option value="weak_proof_count" ${f.colorBy === "weak_proof_count" ? "selected" : ""}>Color: Proof/price flags</option>
                  <option value="deviations_count" ${f.colorBy === "deviations_count" ? "selected" : ""}>Color: Meal deviations</option>
                  <option value="shortage_count" ${f.colorBy === "shortage_count" ? "selected" : ""}>Color: Ration shortages</option>
                  <option value="report_status" ${f.colorBy === "report_status" ? "selected" : ""}>Color: Report status</option>
                  <option value="signal_quality" ${f.colorBy === "signal_quality" ? "selected" : ""}>Color: Signal quality</option>
                </select>
                <select id="pk-size-by" title="Size circles by">
                  <option value="score" ${f.sizeBy === "score" ? "selected" : ""}>Size: Score</option>
                  <option value="personnel_count" ${f.sizeBy === "personnel_count" ? "selected" : ""}>Size: Personnel</option>
                  <option value="weekly_spend" ${f.sizeBy === "weekly_spend" ? "selected" : ""}>Size: Weekly spend</option>
                  <option value="uniform" ${f.sizeBy === "uniform" ? "selected" : ""}>Size: Uniform</option>
                </select>
                <select id="pk-label-mode" title="Marker labels">
                  <option value="both" ${f.labelMode === "both" ? "selected" : ""}>Labels: ID + Value</option>
                  <option value="score" ${f.labelMode === "score" ? "selected" : ""}>Labels: Value only</option>
                  <option value="id" ${f.labelMode === "id" ? "selected" : ""}>Labels: ID only</option>
                  <option value="none" ${f.labelMode === "none" ? "selected" : ""}>Labels: Clean</option>
                </select>
                <div class="pk-zoom-group">
                  <button type="button" class="pk-zoom-btn" id="pk-zoom-in" title="Zoom in">+</button>
                  <button type="button" class="pk-zoom-btn" id="pk-zoom-out" title="Zoom out">−</button>
                  <button type="button" class="pk-zoom-btn" id="pk-zoom-reset" title="Reset view">Reset</button>
                </div>
              </div>
            </div>

            <div class="pk-focus-bar">
              ${(window.MMASMap ? window.MMASMap.FOCUS_PRESETS : []).map((p) => `
                <button type="button" class="pk-focus-btn ${(f.mapView && f.mapView.preset === p.id) ? "active" : ""}" data-pk-preset="${p.id}">${esc(p.label)}</button>
              `).join("")}
            </div>

            <div class="pk-map-stage" id="pk-map-stage"></div>

            <div class="pk-legend">
              <div class="pk-legend-items">
                ${legendItems.map(([clr, txt]) => `<span><span class="pk-dot" style="background:${clr};"></span>${esc(txt)}</span>`).join("")}
              </div>
              <span class="subtle">Scroll to zoom · Drag to pan · Click any circle for full score &amp; weekly report</span>
            </div>
          </div>

          ${f.viewMode === "map_split" ? `
            <div class="hq-side-panel">
              <div class="card">
                <div class="card-title">Province breakdown <span class="subtle" style="margin-left:auto;font-weight:500;">click to filter</span></div>
                ${provStats.map((ps) => {
                  const pct = Math.min(100, Math.round((ps.avg / maxProvAvg) * 100));
                  const barClr = ps.avg >= 22 ? "#dc2626" : ps.avg >= 9 ? "#d97706" : "#15803d";
                  return `
                    <div class="prov-bar-row ${f.province === ps.name ? "active" : ""}" data-prov-pick="${ps.name}">
                      <div><strong>${ps.name}</strong> <span class="subtle">(${ps.count})</span></div>
                      <div class="prov-bar-track"><div class="prov-bar-fill" style="width:${pct}%;background:${barClr};"></div></div>
                      <div class="num subtle"><strong>${ps.avg}</strong> avg${ps.high ? ` · <span class="st-red">${ps.high}H</span>` : ""}</div>
                    </div>
                  `;
                }).join("")}
              </div>

              <div class="card" style="flex:1;display:flex;flex-direction:column;">
                <div class="card-title">Priority stations (${lookFirst.length})</div>
                <div class="hq-scroll-list">
                  ${lookFirst.length === 0 ? `<div class="banner green" style="margin:0;">No stations match score ≥ 9 under current filters.</div>` : lookFirst.map((s) => `
                    <div class="alert-card ${s.level.toLowerCase()}" data-st-id="${esc(s.station_id)}" style="padding:10px 12px;">
                      <div style="display:flex;justify-content:space-between;gap:8px;align-items:baseline;">
                        <strong style="font-size:13px;">${esc(s.station_id)} · ${esc(s.short_name)}</strong>
                        <span class="st-text ${s.level === "High" ? "st-red" : "st-amber"}">${s.score} (${esc(s.level)})</span>
                      </div>
                      <div class="subtle">${esc(s.city)}, ${esc(s.province)} · ${esc(s.signal_quality)} · ${fmtRs(s.weekly_spend || 0)}</div>
                      ${s.top_reasons.slice(0, 1).map((r) => `<div class="muted" style="font-size:12px;margin-top:3px;">• ${esc(r.reason)} (+${r.points})</div>`).join("")}
                    </div>
                  `).join("")}
                </div>
              </div>
            </div>
          ` : ""}
        </div>
      ` : ""}

      ${f.viewMode === "grid" || f.viewMode === "map_split" ? `
        <div class="card">
          <div class="card-title">Filtered stations (${filtered.length}) · click any station for full score &amp; weekly report</div>
          ${filtered.length === 0 ? `<div class="banner info">No stations match your active filters. Try clearing one or more filters above.</div>` : `
            <div class="station-grid">
              ${filtered.map((s) => `
                <button type="button" class="st-tile ${s.level.toLowerCase()}" data-st-id="${esc(s.station_id)}">
                  <div class="st-tile-top"><span>${esc(s.station_id)} · ${esc(s.province)}</span><span>${esc(s.level)}</span></div>
                  <div class="st-tile-name">${esc(s.short_name)}</div>
                  <div style="display:flex;justify-content:space-between;align-items:baseline;margin-top:4px;">
                    <div class="st-tile-score" style="margin:0;">${s.score}</div>
                    <span class="subtle">${s.personnel_count} staff · ${s.signal_quality}</span>
                  </div>
                </button>`).join("")}
            </div>
          `}
        </div>
      ` : ""}

      ${f.viewMode === "table" ? `
        <div class="card">
          <div class="card-title">Detailed weekly performance table (${filtered.length} stations)</div>
          ${filtered.length === 0 ? `<div class="banner info">No stations match your active filters.</div>` : `
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th class="hq-table-sort" data-sort="id_asc">Station</th>
                    <th>City / Province</th>
                    <th>Type / Signal</th>
                    <th class="num hq-table-sort" data-sort="score_desc">Score ▾</th>
                    <th class="num hq-table-sort" data-sort="personnel_desc">Staff</th>
                    <th class="num hq-table-sort" data-sort="spend_desc">Week Spend</th>
                    <th class="num hq-table-sort" data-sort="budget_desc">Budget Used</th>
                    <th class="num hq-table-sort" data-sort="weak_desc">Weak Proofs</th>
                    <th class="num">Shortages</th>
                    <th class="num hq-table-sort" data-sort="meals_desc">Meals</th>
                    <th>Report</th>
                  </tr>
                </thead>
                <tbody>
                  ${filtered.map((s) => `<tr class="${s.level === "High" ? "row-bad" : s.level === "Medium" ? "row-warn" : ""}" style="cursor:pointer;" data-st-id="${esc(s.station_id)}">
                    <td><strong>${esc(s.station_id)}</strong><div class="subtle">${esc(s.short_name)}</div></td>
                    <td>${esc(s.city)}<div class="subtle">${esc(s.province)}${s.is_coastal ? " · Coastal" : ""}</div></td>
                    <td>${esc(s.station_type)}<div class="subtle" style="text-transform:capitalize;">${esc(s.signal_quality)} · ${s.distance_km} km</div></td>
                    <td class="num"><span class="st-text ${s.level === "High" ? "st-red" : s.level === "Medium" ? "st-amber" : "st-green"}">${s.score} (${esc(s.level)})</span></td>
                    <td class="num">${s.personnel_count}</td>
                    <td class="num"><strong>${fmtRs(s.weekly_spend || 0)}</strong></td>
                    <td class="num">${s.budget_used_pct || 0}%</td>
                    <td class="num ${s.weak_proof_count ? "st-text st-amber" : ""}">${s.weak_proof_count || 0}</td>
                    <td class="num ${s.shortage_count ? "st-text st-red" : ""}">${s.shortage_count ? `${s.shortage_count} (${s.max_shortage_pct}%)` : "0"}</td>
                    <td class="num">${s.meals_logged || 0} <span class="subtle">(${s.meals_served || 0})</span></td>
                    <td>${s.latest_report_status && s.latest_report_status !== "none" ? stationReportStatusBadge(s.latest_report_status) : `<span class="subtle">Missing</span>`}</td>
                  </tr>`).join("")}
                </tbody>
              </table>
            </div>
          `}
        </div>
      ` : ""}

      <div class="banner info" style="margin-top:4px;">${esc(data.disclaimer)}</div>
    `;

    // Mount interactive Pakistan SVG map
    const mapStage = document.getElementById("pk-map-stage");
    if (mapStage && window.MMASMap) {
      window.MMASMap.renderPakistanMap(mapStage, {
        allStations,
        visibleIds: visIds,
        selectedId: f.selectedStationId,
        highlightProvince: f.province,
        colorBy: f.colorBy,
        sizeBy: f.sizeBy,
        labelMode: f.labelMode,
        viewState: f.mapView,
        onSelect: (sid) => {
          f.selectedStationId = sid;
          openStationDossier(sid, data.week_start);
        },
        onViewChange: (nextView, rerender) => {
          f.mapView = nextView;
          if (rerender) renderOverview();
        },
      });
    }

    bindWeekFilterBar(root, () => viewHqOverview(root));

    // Wire filter controls
    const searchEl = document.getElementById("hq-f-search");
    if (searchEl) {
      let timer = null;
      searchEl.oninput = () => {
        clearTimeout(timer);
        f.search = searchEl.value.trim();
        timer = setTimeout(() => {
          const pos = searchEl.selectionStart;
          renderOverview();
          const ne = document.getElementById("hq-f-search");
          if (ne) { ne.focus(); ne.setSelectionRange(pos, pos); }
        }, 120);
      };
    }
    const bindSelect = (id, key, onExtra) => {
      const el = document.getElementById(id);
      if (el) el.onchange = () => { f[key] = el.value; if (onExtra) onExtra(el.value); renderOverview(); };
    };
    bindSelect("hq-f-prov", "province", (val) => {
      if (window.MMASMap) {
        const presetMap = { KP: "kp_north", Punjab: "punjab", Sindh: "sindh", Balochistan: "balochistan" };
        const pid = presetMap[val] || "all";
        f.mapView = { ...window.MMASMap.getPresetViewBox(pid), preset: pid };
      }
    });
    bindSelect("hq-f-type", "stationType");
    bindSelect("hq-f-level", "level");
    bindSelect("hq-f-signal", "signal");
    bindSelect("hq-f-geo", "geography");
    bindSelect("hq-f-rep", "reportStatus");
    bindSelect("hq-f-sort", "sortBy");
    bindSelect("pk-color-by", "colorBy");
    bindSelect("pk-size-by", "sizeBy");
    bindSelect("pk-label-mode", "labelMode");

    const minScoreEl = document.getElementById("hq-f-minscore");
    if (minScoreEl) {
      minScoreEl.oninput = () => {
        const lbl = document.getElementById("hq-f-minscore-val");
        if (lbl) lbl.textContent = minScoreEl.value;
      };
      minScoreEl.onchange = () => { f.minScore = Number(minScoreEl.value || 0); renderOverview(); };
    }

    const resetBtn = document.getElementById("hq-f-reset");
    if (resetBtn) resetBtn.onclick = () => {
      Object.assign(f, {
        search: "", province: "", stationType: "", level: "", signal: "",
        geography: "", reportStatus: "", flagFilter: "", minScore: 0, sortBy: "score_desc",
      });
      if (window.MMASMap) f.mapView = { ...window.MMASMap.getPresetViewBox("all"), preset: "all" };
      renderOverview();
    };

    const expBtn = document.getElementById("hq-export-csv");
    if (expBtn) expBtn.onclick = () => {
      hqExportCsv(filtered, data.week_start);
      toast(`Exported ${filtered.length} station rows to CSV.`, "ok");
    };

    root.querySelectorAll("[data-vm]").forEach((b) => {
      b.onclick = () => { f.viewMode = b.getAttribute("data-vm"); renderOverview(); };
    });
    root.querySelectorAll("[data-flag]").forEach((b) => {
      b.onclick = () => {
        const val = b.getAttribute("data-flag");
        f.flagFilter = f.flagFilter === val ? "" : val;
        renderOverview();
      };
    });
    root.querySelectorAll("[data-kpi-lvl]").forEach((el) => {
      el.onclick = () => {
        const val = el.getAttribute("data-kpi-lvl");
        f.level = f.level === val ? "" : val;
        renderOverview();
      };
    });
    root.querySelectorAll("[data-prov-pick]").forEach((el) => {
      el.onclick = () => {
        const val = el.getAttribute("data-prov-pick");
        f.province = f.province === val ? "" : val;
        if (window.MMASMap) {
          const presetMap = { KP: "kp_north", Punjab: "punjab", Sindh: "sindh", Balochistan: "balochistan" };
          const pid = presetMap[f.province] || "all";
          f.mapView = { ...window.MMASMap.getPresetViewBox(pid), preset: pid };
        }
        renderOverview();
      };
    });
    root.querySelectorAll("[data-pk-preset]").forEach((b) => {
      b.onclick = () => {
        const pid = b.getAttribute("data-pk-preset");
        if (window.MMASMap) f.mapView = { ...window.MMASMap.getPresetViewBox(pid), preset: pid };
        renderOverview();
      };
    });
    root.querySelectorAll("[data-sort]").forEach((th) => {
      th.onclick = () => { f.sortBy = th.getAttribute("data-sort"); renderOverview(); };
    });

    const zoomBy = (factor) => {
      if (!window.MMASMap || !f.mapView) return;
      const nw = Math.max(38, Math.min(window.MMASMap.MAP_W * 1.25, f.mapView.w * factor));
      const nh = (nw / window.MMASMap.MAP_W) * window.MMASMap.MAP_H;
      const cx = f.mapView.x + f.mapView.w / 2;
      const cy = f.mapView.y + f.mapView.h / 2;
      f.mapView = { x: cx - nw / 2, y: cy - nh / 2, w: nw, h: nh, preset: "custom" };
      renderOverview();
    };
    const zi = document.getElementById("pk-zoom-in");
    const zo = document.getElementById("pk-zoom-out");
    const zr = document.getElementById("pk-zoom-reset");
    if (zi) zi.onclick = () => zoomBy(0.72);
    if (zo) zo.onclick = () => zoomBy(1.38);
    if (zr) zr.onclick = () => {
      if (window.MMASMap) f.mapView = { ...window.MMASMap.getPresetViewBox("all"), preset: "all" };
      renderOverview();
    };

    root.querySelectorAll("[data-st-id]").forEach((el) => {
      el.onclick = () => {
        const sid = el.getAttribute("data-st-id");
        f.selectedStationId = sid;
        openStationDossier(sid, data.week_start);
      };
    });
  }

  renderOverview();
}

async function openStationDossier(sid, weekStart) {
  try {
    const qs = weekStart ? `?week_start=${encodeURIComponent(weekStart)}` : "";
    const d = await api(`/api/hq/station/${encodeURIComponent(sid)}${qs}`);
    const w = d.warning;
    const b = d.budget || {};
    const st = d.station || {};
    const stk = d.stock_summary || { low: 0, amber: 0, ok: 0, items: [] };
    const fb = d.feedback || { count: 0, average: null, hidden: true, distribution: {} };
    const rep = d.latest_report;
    const isHq = state.user.role === "hq";

    const renderTabContent = (tab) => {
      if (tab === "weekly") {
        const attDaysList = d.attendance_days || [];
        const fr = d.fund_release;
        const visitsList = d.visits || [];
        const findingsList = d.findings || [];
        return `
          <div class="kpi-grid" style="margin-bottom:12px;">
            <div class="kpi"><div class="kpi-label">Allocated budget</div><div class="kpi-val" style="font-size:20px;">${fmtRs(b.total_allocated || 0)}</div><div class="kpi-sub">${fr ? `AO released ${fmtRs(fr.released_amount)}` : "No AO release yet"}</div></div>
            <div class="kpi amber"><div class="kpi-label">Total purchases</div><div class="kpi-val" style="font-size:20px;">${fmtRs(b.total_purchases || 0)}</div><div class="kpi-sub">${d.purchases.length} record(s)</div></div>
            <div class="kpi ${(b.remaining_budget || 0) < 0 ? "red" : "green"}"><div class="kpi-label">Remaining budget</div><div class="kpi-val" style="font-size:20px;">${fmtRs(b.remaining_budget || 0)}</div><div class="kpi-sub">closing stock: ${fmtRs(b.current_stock_value || 0)}</div></div>
            <div class="kpi teal"><div class="kpi-label">Attendance logged</div><div class="kpi-val" style="font-size:20px;">${d.attendance_days_logged || 0} / 7</div><div class="kpi-sub">week ${esc(d.week_start || "")}</div></div>
          </div>

          <div class="two-col" style="margin-bottom:12px;">
            <div class="card" style="margin:0;">
              <div class="card-title">Station report &amp; HQ audit status</div>
              ${rep ? `
                <div class="banner ${rep.status === "approved" ? "green" : rep.status === "audit_flagged" ? "red" : "teal"}" style="margin:0;">
                  <strong>#${rep.id} · ${esc(rep.title)}</strong><br>
                  Status: <strong style="text-transform:capitalize;">${esc(rep.status.replace(/_/g, " "))}</strong> · Sent by ${esc(rep.submitted_by)}
                  ${rep.review_note ? `<div class="subtle" style="margin-top:4px;">Note: ${esc(rep.review_note)}</div>` : ""}
                </div>
              ` : `<div class="banner amber" style="margin:0;">No weekly station report submitted for week ${esc(d.week_start)}.</div>`}
              <div style="margin-top:10px;font-size:13px;">
                <strong>Findings this week:</strong> ${findingsList.filter((x) => x.status === "open").length} open · ${findingsList.filter((x) => x.status === "overdue").length} overdue · <span class="st-text st-green">${findingsList.filter((x) => x.status === "closed").length} resolved</span>
              </div>
              <div style="margin-top:4px;font-size:13px;">
                <strong>Inspector visits:</strong> ${visitsList.filter((v) => v.status === "completed").length} completed · ${visitsList.filter((v) => v.status === "scheduled").length} scheduled
              </div>
              <div style="margin-top:4px;font-size:13px;">
                <strong>Stock health:</strong> <span class="st-text st-red">${stk.low} low</span> · <span class="st-text st-amber">${stk.amber} amber</span> · <span class="st-text st-green">${stk.ok} OK</span>
              </div>
            </div>
            <div class="card" style="margin:0;">
              <div class="card-title">Account Officer &amp; feedback</div>
              <div class="banner info" style="margin-top:0;">${fr ? `<strong>Released by ${esc(fr.approved_by)}:</strong> ${fmtRs(fr.released_amount)} (${fr.person_days} eligible person-days, ${fr.excluded_days} excluded)<br><span class="subtle">Opening: ${fmtRs(fr.balance_carried_in)} · Closing cash: ${fmtRs(fr.balance_carried_out)}</span>` : "No fund release recorded for this week yet."}</div>
              <div class="banner info" style="margin-top:6px;">${fb.hidden ? `${fb.count} ratings — average hidden below 5 threshold` : `Anonymous feedback: <strong>${fb.average} / 5</strong> across ${fb.count} ratings`}</div>
              <div class="subtle">Coords: <span class="mono">${Number(st.lat).toFixed(2)}°N, ${Number(st.lon).toFixed(2)}°E</span> · Elev: ${st.elevation_m || 0} m · Price index: ${st.price_index || 1.0}×</div>
            </div>
          </div>

          ${attDaysList.length ? `
            <div class="card-title">Daily attendance breakdown (${attDaysList.length} day(s))</div>
            <div class="table-wrap" style="margin-bottom:12px;"><table><thead><tr><th>Date</th><th class="num">Present</th><th class="num">Temp duty</th><th class="num">Away</th><th class="num">Eligible</th></tr></thead>
            <tbody>${attDaysList.map((a) => `<tr><td class="mono">${esc(a.date)}</td><td class="num">${a.present}</td><td class="num">${a.temp_duty}</td><td class="num muted">${a.away}</td><td class="num"><strong>${a.eligible}</strong></td></tr>`).join("")}</tbody></table></div>
          ` : ""}

          ${findingsList.length ? `
            <div class="card-title">Flags &amp; HQ resolutions (${findingsList.length})</div>
            <div class="table-wrap" style="margin-bottom:12px;"><table><thead><tr><th>Severity</th><th>Finding</th><th>Status / Resolution</th></tr></thead>
            <tbody>${findingsList.map((f) => `<tr class="${f.status === "overdue" ? "row-bad" : f.status === "open" ? "row-warn" : ""}">
              <td class="st-text ${f.severity === "high" ? "st-red" : "st-amber"}">${esc(f.severity)}</td>
              <td>${esc(f.finding)}<div class="subtle">Owner: ${esc(f.responsible_person)} · Due ${esc(f.deadline)}</div></td>
              <td><span class="st-text ${f.status === "closed" ? "st-green" : f.status === "overdue" ? "st-red" : "st-amber"}">${esc(f.status)}</span>${f.resolved_by ? `<div class="subtle">By ${esc(f.resolved_by)}: ${esc(f.resolution_note || "")}</div>` : ""}</td>
            </tr>`).join("")}</tbody></table></div>
          ` : ""}

          ${visitsList.length ? `
            <div class="card-title">Inspector visits (${visitsList.length})</div>
            <div class="table-wrap" style="margin-bottom:12px;"><table><thead><tr><th>Date</th><th>Status</th><th>Summary / Notes</th></tr></thead>
            <tbody>${visitsList.map((v) => `<tr><td class="mono">${esc(v.visit_date)}</td><td class="st-text ${v.status === "completed" ? "st-green" : "st-amber"}">${esc(v.status)}</td><td class="subtle">${esc(v.findings_summary || v.note || "—")}${v.completed_by ? ` (by ${esc(v.completed_by)})` : ""}</td></tr>`).join("")}</tbody></table></div>
          ` : ""}

          <div class="card-title">Bulk ration deliveries (${d.deliveries.length})</div>
          ${d.deliveries.length === 0 ? `<div class="subtle" style="margin-bottom:10px;">No ration deliveries recorded for this week.</div>` : `
            <div class="table-wrap" style="margin-bottom:12px;"><table><thead><tr><th>Date</th><th>Item</th><th class="num">Sent</th><th class="num">Weighed</th><th class="num">Short %</th><th>Checkers</th></tr></thead>
            <tbody>${d.deliveries.map((x) => `<tr class="${x.is_shortage_flag ? "row-bad" : ""}"><td>${esc(x.date)}</td><td>${esc(x.item_name)}</td><td class="num">${x.qty_sent} ${esc(x.unit)}</td><td class="num">${x.qty_weighed}</td><td class="num ${x.is_shortage_flag ? "st-text st-red" : ""}">${x.shortage_pct}%</td><td class="subtle">${esc(x.checker_1)} + ${esc(x.checker_2)}</td></tr>`).join("")}</tbody></table></div>
          `}
        `;
      }
      if (tab === "expenses") {
        return d.purchases.length === 0
          ? `<div class="banner info">No purchases recorded for ${esc(st.id)}.</div>`
          : `
            <div class="table-wrap"><table>
              <thead><tr><th>Date</th><th>Item / Shop</th><th class="num">Qty</th><th class="num">Price / Usual</th><th class="num">Total</th><th>Proof</th><th>Flags</th></tr></thead>
              <tbody>${d.purchases.map((p) => {
                const high = p.usual_price > 0 && Number(p.unit_price) > Number(p.usual_price) * 1.25;
                return `<tr class="${p.weak_proof || high || p.is_repeated_flag ? "row-warn" : ""}">
                  <td class="mono">${esc(p.date)}</td>
                  <td><strong>${esc(p.item_name)}</strong><div class="subtle">${esc(p.supplier_name)}</div></td>
                  <td class="num">${p.qty} ${esc(p.unit)}</td>
                  <td class="num">${fmtRs(p.unit_price)}<div class="subtle">usual ${fmtRs(p.usual_price)}</div></td>
                  <td class="num"><strong>${fmtRs(p.total_amount)}</strong></td>
                  <td class="mono">${esc(p.voucher_no || p.bill_no || p.proof_type)}</td>
                  <td>${p.weak_proof ? `<span class="st-text st-amber">Weak</span>` : `<span class="st-text st-green">✓ Bill</span>`}${high ? ` <span class="st-text st-red">High price</span>` : ""}${p.is_repeated_flag ? ` <span class="st-text st-red">Repeated</span>` : ""}</td>
                </tr>`;
              }).join("")}</tbody>
            </table></div>
          `;
      }
      if (tab === "meals_stock") {
        const lowItems = (stk.items || []).filter((x) => x.status !== "enough");
        return `
          <div class="card-title">Recent meals logged (${d.meals.length})</div>
          ${d.meals.length === 0 ? `<div class="subtle" style="margin-bottom:12px;">No meals logged yet for this week.</div>` : `
            <div class="table-wrap" style="margin-bottom:14px;"><table>
              <thead><tr><th>Date</th><th>Meal</th><th>Served menu</th><th class="num">Served / Present</th><th>Status</th></tr></thead>
              <tbody>${d.meals.map((m) => `<tr class="${m.photo_reused_flag ? "row-bad" : m.served_as_planned ? "" : "row-warn"}">
                <td class="mono">${esc(m.date)}</td>
                <td style="text-transform:capitalize;"><strong>${esc(m.meal_type)}</strong></td>
                <td>${esc(m.actual_menu)}${m.served_as_planned ? "" : `<div class="subtle">Planned: ${esc(m.planned_menu || "—")} · ${esc(m.deviation_reason || "Deviation")}</div>`}</td>
                <td class="num">${m.people_served} / ${m.people_present}</td>
                <td>${m.photo_reused_flag ? `<span class="st-text st-red">Reused photo</span>` : m.served_as_planned ? `<span class="st-text st-green">On plan</span>` : `<span class="st-text st-amber">Deviated</span>`}</td>
              </tr>`).join("")}</tbody>
            </table></div>
          `}
          <div class="card-title">Low / amber stock alerts (${lowItems.length})</div>
          ${lowItems.length === 0 ? `<div class="banner green">All stock items have sufficient days of cover.</div>` : `
            <div class="table-wrap"><table>
              <thead><tr><th>Item</th><th class="num">Remaining</th><th class="num">Days cover</th><th>Status</th></tr></thead>
              <tbody>${lowItems.map((x) => `<tr class="${x.status === "low" ? "row-bad" : "row-warn"}">
                <td><strong>${esc(x.name)}</strong></td>
                <td class="num">${x.remaining_qty} ${esc(x.unit)}</td>
                <td class="num">${x.days_of_cover}d</td>
                <td><span class="st-text ${x.status === "low" ? "st-red" : "st-amber"}">${esc(x.label)}</span></td>
              </tr>`).join("")}</tbody>
            </table></div>
          `}
        `;
      }
      // Default: 14-check warning score breakdown
      return `
        <div class="card-title">14 weighted checks (Total: ${w.score} / 100)</div>
        <div class="table-wrap" style="margin-bottom:10px;">
          <table><thead><tr><th>#</th><th>Check</th><th class="num">Weight</th><th class="num">Points</th><th>Plain-language reason</th></tr></thead>
          <tbody>${w.checks.map((c) => `<tr class="${c.points >= 8 ? "row-bad" : c.points > 0 ? "row-warn" : ""}">
            <td>${c.id}</td><td><strong>${esc(c.label)}</strong></td><td class="num muted">${c.weight}</td><td class="num"><strong>${c.points}</strong></td><td class="subtle">${esc(c.reason)}</td>
          </tr>`).join("")}</tbody></table>
        </div>
      `;
    };

    const shellHtml = `
      <div class="banner ${w.level === "High" ? "red" : w.level === "Medium" ? "amber" : "green"}" style="margin-top:0;">
        <strong>${esc(w.level)} priority — score ${w.score} / 100</strong> · ${esc(st.city || "")}, ${esc(st.province || "")} · ${st.distance_km ?? 0} km · ${st.personnel_count || 0} personnel · ${esc(st.signal_quality || "")} signal<br>
        <span class="subtle">A warning score is not proof of wrongdoing. It only helps HQ choose where to look first.</span>
      </div>
      <div class="modal-tabs" id="ds-tabs">
        <button type="button" class="modal-tab-btn active" data-ds-tab="score">14-Check Score</button>
        <button type="button" class="modal-tab-btn" data-ds-tab="weekly">Weekly Performance</button>
        <button type="button" class="modal-tab-btn" data-ds-tab="expenses">Expenses &amp; Proofs (${d.purchases.length})</button>
        <button type="button" class="modal-tab-btn" data-ds-tab="meals_stock">Meals &amp; Stock Alerts</button>
      </div>
      <div id="ds-tab-body">${renderTabContent("score")}</div>
      <div class="btn-group" style="margin-top:14px;padding-top:12px;border-top:1px solid var(--border);">
        <button type="button" class="btn btn-secondary btn-sm" id="ds-print-btn">Print weekly report</button>
        ${rep ? `<button type="button" class="btn btn-primary btn-sm" id="ds-open-rep">Inspect submitted report #${rep.id}</button>` : ""}
        ${isHq ? `<button type="button" class="btn btn-secondary btn-sm" id="ds-goto-audit">Schedule audit visit</button>` : ""}
      </div>
    `;

    openModal(`${st.id} · ${st.name}`, `${st.city || ""}, ${st.province || ""} · Week ${d.week_start} to ${d.week_end}`, shellHtml);
    const box = document.querySelector(".modal-box");
    if (box) box.classList.add("modal-wide");

    document.querySelectorAll("[data-ds-tab]").forEach((btn) => {
      btn.onclick = () => {
        document.querySelectorAll("[data-ds-tab]").forEach((x) => x.classList.remove("active"));
        btn.classList.add("active");
        const bEl = document.getElementById("ds-tab-body");
        if (bEl) bEl.innerHTML = renderTabContent(btn.getAttribute("data-ds-tab"));
      };
    });
    const pb = document.getElementById("ds-print-btn");
    if (pb) pb.onclick = () => window.print();
    const orBtn = document.getElementById("ds-open-rep");
    if (orBtn && rep) orBtn.onclick = () => {
      closeModal();
      state.view = "station_report";
      renderApp();
    };
    const auBtn = document.getElementById("ds-goto-audit");
    if (auBtn) auBtn.onclick = () => {
      closeModal();
      state.view = "audit";
      renderApp();
    };
  } catch (err) { toast(err.message, "err"); }
}

// ============================================================
// WORKFLOW 15: AUDIT VISITS & FINDINGS
// ============================================================
async function viewAudit(root) {
  const wk = state.selectedWeek;
  const data = await api(`/api/audit?week_start=${encodeURIComponent(wk)}`);
  const isHq = state.user.role === "hq";
  const defaultWk = wk === "all" ? (state.meta.previous_week_start || "2026-12-21") : wk;
  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Audit &amp; inspections</h1>
        <p>Flags raised, HQ resolutions, inspector visits, and follow-up. Auditors add findings without altering original station records.</p>
      </div>
    </div>
    ${renderWeekFilterBar(wk, { allowAll: true })}
    <div class="kpi-grid">
      <div class="kpi amber"><div class="kpi-label">Open flags</div><div class="kpi-val">${data.counts.open}</div></div>
      <div class="kpi red"><div class="kpi-label">Overdue</div><div class="kpi-val">${data.counts.overdue}</div></div>
      <div class="kpi green"><div class="kpi-label">Resolved by HQ</div><div class="kpi-val">${data.counts.closed}</div></div>
      <div class="kpi teal"><div class="kpi-label">Visits completed / sched.</div><div class="kpi-val">${data.counts.completed || 0} / ${data.counts.scheduled || 0}</div></div>
    </div>
    <div class="card">
      <div class="card-title">Findings &amp; HQ resolutions (${data.findings.length})</div>
      ${data.findings.length === 0 ? `<div class="subtle">No findings recorded for the selected week.</div>` : `
        <div class="table-wrap">
          <table>
            <thead><tr><th>Station / Week</th><th>Finding</th><th>Severity</th><th>Owner / Deadline</th><th>Status &amp; resolution</th><th>Update</th></tr></thead>
            <tbody>
              ${data.findings.map((f) => `<tr class="${f.status === "overdue" ? "row-bad" : f.status === "open" ? "row-warn" : ""}">
                <td><strong>${esc(f.station_id)}</strong><div class="subtle">${esc(f.station_name)}</div><div class="mono subtle">${esc(f.week_start || "")}</div></td>
                <td>${esc(f.finding)}${f.source_type ? `<div class="subtle">Source: ${esc(String(f.source_type).replace(/_/g, " "))}</div>` : ""}</td>
                <td class="st-text ${f.severity === "high" ? "st-red" : f.severity === "medium" ? "st-amber" : "st-slate"}">${esc(f.severity)}</td>
                <td class="subtle">${esc(f.responsible_person)}<br>Due ${esc(f.deadline)}</td>
                <td>
                  <span class="st-text ${f.status === "closed" ? "st-green" : f.status === "overdue" ? "st-red" : "st-amber"}">${esc(f.status)}</span>
                  ${f.resolved_by ? `<div class="subtle" style="margin-top:3px;">By ${esc(f.resolved_by)}: ${esc(f.resolution_note || "Resolved")}</div>` : ""}
                </td>
                <td>
                  <select class="au-fstatus" data-fid="${f.id}" style="width:115px;">
                    <option value="open" ${f.status === "open" ? "selected" : ""}>Open</option>
                    <option value="overdue" ${f.status === "overdue" ? "selected" : ""}>Overdue</option>
                    <option value="closed" ${f.status === "closed" ? "selected" : ""}>Closed</option>
                  </select>
                </td>
              </tr>`).join("")}
            </tbody>
          </table>
        </div>
      `}
    </div>
    <div class="two-col">
      ${isHq ? `<div class="card">
        <div class="card-title"><span class="step-num">1</span> Schedule a surprise visit</div>
        <div class="form-row"><label for="av-st">Station</label><select id="av-st">${stationOptionsHtml("S19")}</select></div>
        <div class="form-row"><label for="av-date">Date</label><input type="date" id="av-date" value="${esc(wk === "all" ? (state.meta.today || "2026-12-29") : shiftDate(wk, 2))}" /></div>
        <div class="form-row"><label for="av-note">Note for audit team</label><input type="text" id="av-note" placeholder="Verify bills & weighing register" /></div>
        <button type="button" class="btn btn-primary" id="av-save-btn">Schedule surprise visit</button>
      </div>` : ""}
      <div class="card">
        <div class="card-title"><span class="step-num">${isHq ? "2" : "1"}</span> Add a finding (append-only)</div>
        <div class="form-grid">
          <div class="form-row"><label for="af-st">Station</label><select id="af-st">${stationOptionsHtml("S19")}</select></div>
          <div class="form-row"><label for="af-sev">Severity</label><select id="af-sev"><option value="high">High</option><option value="medium" selected>Medium</option><option value="low">Low</option></select></div>
        </div>
        <div class="form-row"><label for="af-text">Finding description</label><textarea id="af-text" placeholder="Describe proof checked and gap found"></textarea></div>
        <div class="form-grid">
          <div class="form-row"><label for="af-owner">Responsible person</label><input type="text" id="af-owner" placeholder="SI (S19)" /></div>
          <div class="form-row"><label for="af-due">Deadline</label><input type="date" id="af-due" value="${esc(shiftDate(defaultWk, 14))}" /></div>
        </div>
        <button type="button" class="btn btn-primary" id="af-save-btn">Add finding</button>
      </div>
    </div>
    <div class="card"><div class="card-title">Inspector visits (${data.visits.length})</div>
      ${data.visits.length === 0 ? `<div class="subtle">No inspection visits scheduled or completed in the selected week.</div>` : `
        <div class="table-wrap"><table><thead><tr><th>Station</th><th>Date / Week</th><th>Note &amp; summary</th><th>Inspector</th><th>Status</th><th>Action</th></tr></thead>
        <tbody>${data.visits.map((v) => `<tr>
          <td><strong>${esc(v.station_name)}</strong></td>
          <td class="mono">${esc(v.visit_date)}<div class="subtle">${esc(v.week_start || "")}</div></td>
          <td>${esc(v.note || "—")}${v.findings_summary ? `<div class="subtle" style="margin-top:3px;"><strong>Summary:</strong> ${esc(v.findings_summary)}</div>` : ""}</td>
          <td class="subtle">${esc(v.completed_by || v.scheduled_by)}</td>
          <td class="st-text ${v.status === "completed" ? "st-green" : v.status === "cancelled" ? "st-slate" : "st-amber"}">${esc(v.status)}</td>
          <td>${v.status === "scheduled" ? `<button type="button" class="btn btn-secondary btn-sm" data-vid-done="${v.id}">Mark completed</button>` : "—"}</td>
        </tr>`).join("")}</tbody></table></div>
      `}
    </div>
  `;
  bindWeekFilterBar(root, () => viewAudit(root));
  const afStEl = document.getElementById("af-st");
  const afOwnerEl = document.getElementById("af-owner");
  if (afStEl && afOwnerEl) {
    afStEl.onchange = () => { afOwnerEl.placeholder = `SI (${afStEl.value})`; };
  }
  root.querySelectorAll(".au-fstatus").forEach((sel) => {
    sel.onchange = async () => {
      const fid = sel.getAttribute("data-fid");
      if (sel.value === "closed") {
        openModal(
          "Resolve audit finding",
          `Finding #${fid} · Enter verification note before closing`,
          `<div class="form-row"><label for="af-res-note">Resolution note</label><textarea id="af-res-note" rows="3" placeholder="Verified corrective action and supporting proof.">Verified corrective action and supporting proof.</textarea></div>
           <div class="btn-group"><button type="button" class="btn btn-primary" id="af-res-confirm">Close finding</button><button type="button" class="btn btn-secondary" id="af-res-cancel">Cancel</button></div>`
        );
        document.getElementById("af-res-cancel").onclick = () => { closeModal(); viewAudit(root); };
        document.getElementById("af-res-confirm").onclick = async () => {
          const note = (document.getElementById("af-res-note")?.value || "").trim();
          try {
            const res = await api(`/api/audit/findings/${fid}`, { method: "PATCH", body: { status: "closed", resolution_note: note } });
            closeModal();
            toast(res.message, "ok");
            viewAudit(root);
          } catch (err) { toast(err.message, "err"); }
        };
        return;
      }
      try {
        const res = await api(`/api/audit/findings/${fid}`, { method: "PATCH", body: { status: sel.value, resolution_note: "" } });
        toast(res.message, "ok");
        viewAudit(root);
      } catch (err) { toast(err.message, "err"); }
    };
  });
  root.querySelectorAll("[data-vid-done]").forEach((btn) => {
    btn.onclick = () => {
      const vid = btn.getAttribute("data-vid-done");
      openModal(
        "Complete inspection visit",
        `Visit #${vid} · Record outcome summary`,
        `<div class="form-row"><label for="av-sum-note">Inspection summary</label><textarea id="av-sum-note" rows="3" placeholder="Verified bills, stock register, and weighing logs on site.">Verified bills, stock register, and weighing logs on site.</textarea></div>
         <div class="btn-group"><button type="button" class="btn btn-primary" id="av-sum-confirm">Mark completed</button><button type="button" class="btn btn-secondary" id="av-sum-cancel">Cancel</button></div>`
      );
      document.getElementById("av-sum-cancel").onclick = closeModal;
      document.getElementById("av-sum-confirm").onclick = async () => {
        const summary = (document.getElementById("av-sum-note")?.value || "").trim();
        try {
          const res = await api(`/api/audit/visits/${vid}`, { method: "PATCH", body: { status: "completed", findings_summary: summary } });
          closeModal();
          toast(res.message, "ok");
          viewAudit(root);
        } catch (err) { toast(err.message, "err"); }
      };
    };
  });
  const avBtn = document.getElementById("av-save-btn");
  if (avBtn) avBtn.onclick = async () => {
    try {
      const res = await api("/api/audit/visits", { method: "POST", body: { station_id: document.getElementById("av-st").value, visit_date: document.getElementById("av-date").value, note: document.getElementById("av-note").value.trim() } });
      toast(res.message, "ok");
      viewAudit(root);
    } catch (err) { toast(err.message, "err"); }
  };
  document.getElementById("af-save-btn").onclick = async () => {
    try {
      const res = await api("/api/audit/findings", {
        method: "POST",
        body: {
          station_id: document.getElementById("af-st").value,
          week_start: defaultWk,
          severity: document.getElementById("af-sev").value,
          finding: document.getElementById("af-text").value.trim(),
          responsible_person: document.getElementById("af-owner").value.trim(),
          deadline: document.getElementById("af-due").value,
        },
      });
      toast(res.message, "ok");
      viewAudit(root);
    } catch (err) { toast(err.message, "err"); }
  };
}

// ============================================================
// WORKFLOW 16: REPORTS, SECTION 10 TARGETS, CSV & AUDIT TRAIL
// ============================================================
async function viewReports(root) {
  const wk = state.selectedWeek === "all" ? (state.meta.previous_week_start || state.meta.week_start) : state.selectedWeek;
  const tab = state.subTabs.reports || "targets";
  const [rep, trail] = await Promise.all([
    api(`/api/reports?week_start=${encodeURIComponent(wk)}`),
    api(`/api/audit-trail?week_start=${encodeURIComponent(state.selectedWeek)}`),
  ]);
  const sm = rep.summary || {};
  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Reports &amp; success targets</h1>
        <p>Weekly performance for <strong>${esc(rep.week_start)} to ${esc(rep.week_end)}</strong> against Section 10 design targets.</p>
      </div>
      <button type="button" class="btn btn-primary" id="rep-csv-btn">Download CSV</button>
    </div>
    ${renderWeekFilterBar(wk)}
    ${!rep.week_has_data ? `<div class="banner info">No completed station activity recorded yet for week <strong>${esc(rep.week_start)} to ${esc(rep.week_end)}</strong>. Switch to <strong>Previous week</strong> for the complete weekly dataset.</div>` : ""}
    <div class="kpi-grid">
      <div class="kpi teal"><div class="kpi-label">Allocated by AO</div><div class="kpi-val">${fmtRs(sm.total_funds_allocated || 0)}</div><div class="kpi-sub">${(sm.total_person_days || 0).toLocaleString()} person-days</div></div>
      <div class="kpi amber"><div class="kpi-label">Spent (purchases)</div><div class="kpi-val">${fmtRs(sm.total_spent || 0)}</div><div class="kpi-sub">Closing stock: ${fmtRs(sm.total_stock_value || 0)}</div></div>
      <div class="kpi green"><div class="kpi-label">HQ flags raised / solved</div><div class="kpi-val">${sm.findings_raised || 0} / ${sm.findings_resolved || 0}</div><div class="kpi-sub">Sunday counts: ${sm.sunday_counts_done || 0} / ${rep.stations.length}</div></div>
      <div class="kpi"><div class="kpi-label">Inspector visits</div><div class="kpi-val">${sm.visits_completed || 0} done</div><div class="kpi-sub">${sm.visits_scheduled || 0} scheduled</div></div>
    </div>
    <div class="tabs">
      <button type="button" class="tab-btn ${tab === "targets" ? "active" : ""}" id="rp-tab-tgt">Targets &amp; ${rep.stations.length}-station report</button>
      <button type="button" class="tab-btn ${tab === "trail" ? "active" : ""}" id="rp-tab-trl">Immutable audit trail (${trail.entries.length})</button>
    </div>
    <div id="rp-body"></div>
  `;
  bindWeekFilterBar(root, () => viewReports(root));
  document.getElementById("rp-tab-tgt").onclick = () => { state.subTabs.reports = "targets"; viewReports(root); };
  document.getElementById("rp-tab-trl").onclick = () => { state.subTabs.reports = "trail"; viewReports(root); };
  document.getElementById("rep-csv-btn").onclick = async () => {
    try {
      const resp = await fetch(`/api/reports/export-csv?week_start=${encodeURIComponent(wk)}`, { headers: { Authorization: "Bearer " + state.token } });
      if (!resp.ok) throw new Error("CSV export failed");
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = `mmas_station_report_${wk}.csv`; a.click();
      URL.revokeObjectURL(url);
      toast(`Downloaded mmas_station_report_${wk}.csv`, "ok");
    } catch (err) { toast(err.message, "err"); }
  };

  const body = document.getElementById("rp-body");
  if (tab === "targets") {
    body.innerHTML = `
      <div class="card">
        <div class="card-title">Targets from the design (Section 10)</div>
        <div class="table-wrap">
          <table><thead><tr><th>Target</th><th class="num">Actual</th><th class="num">Goal</th><th>Result</th></tr></thead>
          <tbody>${rep.targets.map((t) => `<tr class="${t.met ? "" : "row-bad"}">
            <td><strong>${esc(t.label)}</strong></td>
            <td class="num">${t.actual}%</td>
            <td class="num muted">${esc(t.goal)}</td>
            <td><span class="st-text ${t.met ? "st-green" : "st-red"}">${t.met ? "✓ Met" : "× Not met"}</span></td>
          </tr>`).join("")}</tbody></table>
        </div>
        <p class="subtle" style="margin-top:8px;">Records flagged waiting for HQ review: <strong>${rep.pending_conflicts}</strong></p>
      </div>
      <div class="card">
        <div class="card-title">${rep.stations.length}-station weekly report (${esc(rep.week_start)} to ${esc(rep.week_end)})</div>
        <div class="table-wrap">
          <table><thead><tr><th>Station</th><th class="num">Att.</th><th class="num">Person-days</th><th class="num">Meals</th><th class="num">AO Funds</th><th class="num">Spent</th><th class="num">Stock val.</th><th class="num">Cost / meal</th><th class="num">Rating</th><th class="num">Score</th></tr></thead>
          <tbody>${rep.stations.map((s) => `<tr>
            <td><strong>${esc(s.station_id)}</strong> ${esc(s.short_name)}</td>
            <td class="num">${s.attendance_days}/7</td>
            <td class="num">${s.attendance_person_days}</td>
            <td class="num">${s.meals_logged_week}</td>
            <td class="num">${fmtRs(s.funds_approved_week)}</td>
            <td class="num">${fmtRs(s.total_spent)}</td>
            <td class="num">${fmtRs(s.closing_stock_value)}</td>
            <td class="num">${fmtRs(s.cost_per_meal)}</td>
            <td class="num">${s.avg_rating != null ? s.avg_rating.toFixed(1) : `<span class="subtle">&lt;5 hidden</span>`}</td>
            <td class="num"><span class="st-text ${s.warning_level === "High" ? "st-red" : s.warning_level === "Medium" ? "st-amber" : "st-green"}">${s.warning_score} ${esc(s.warning_level)}</span></td>
          </tr>`).join("")}</tbody></table>
        </div>
      </div>
    `;
  } else {
    body.innerHTML = `<div class="card"><div class="card-title">Immutable audit trail (who, what, when)</div>
      <div class="table-wrap"><table><thead><tr><th>Time (UTC)</th><th>Actor</th><th>Role</th><th>Action</th><th>Details</th></tr></thead>
      <tbody>${trail.entries.map((e) => `<tr><td class="mono">${esc(e.created_at)}</td><td><strong>${esc(e.actor)}</strong></td><td class="subtle">${esc(e.role)}</td><td class="mono">${esc(e.action)}</td><td class="subtle">${esc(e.details)}</td></tr>`).join("")}</tbody></table></div></div>`;
  }
}

// ============================================================
// WORKFLOW 17: OFFLINE QUEUE & SYNC STATUS
// ============================================================
async function viewSync(root) {
  const queue = getQueue();
  const logsData = await api(`/api/sync/logs?week_start=${encodeURIComponent(state.selectedWeek)}`);
  const isHq = ["hq", "auditor"].includes(state.user.role);
  const limitLabel = { strong: "24h", weak: "72h", offline: "120h" }[state.signalQuality] || "72h";

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Sync status</h1>
        <p>Work never stops without signal. Conflicting versions and future device clocks are always kept and flagged.</p>
      </div>
    </div>
    ${renderWeekFilterBar(state.selectedWeek, { allowAll: true })}
    <div class="kpi-grid">
      <div class="kpi amber"><div class="kpi-label">Records waiting</div><div class="kpi-val">${queue.length}</div><div class="kpi-sub">on this device</div></div>
      <div class="kpi"><div class="kpi-label">Signal simulator</div><div class="kpi-val" style="text-transform:capitalize;">${esc(state.signalQuality)}</div><div class="kpi-sub">allowed delay: ${limitLabel}</div></div>
      <div class="kpi"><div class="kpi-label">Last sync</div><div class="kpi-val" style="font-size:18px;">${esc(state.lastSync)}</div></div>
    </div>
    <div class="card">
      <div class="form-grid" style="margin-bottom:12px;">
        <div class="form-row" style="margin:0;">
          <label for="sy-sig">Signal quality</label>
          <select id="sy-sig">
            <option value="strong" ${state.signalQuality === "strong" ? "selected" : ""}>Strong (24h limit)</option>
            <option value="weak" ${state.signalQuality === "weak" ? "selected" : ""}>Weak (72h limit)</option>
            <option value="offline" ${state.signalQuality === "offline" ? "selected" : ""}>Offline / Remote (120h limit)</option>
          </select>
        </div>
        <div class="btn-group" style="padding-bottom:2px;">
          <button type="button" class="btn btn-secondary btn-sm" id="sy-add-norm">+ Queue normal entry</button>
          <button type="button" class="btn btn-secondary btn-sm" id="sy-add-conf">+ Queue locked-date conflict</button>
          <button type="button" class="btn btn-secondary btn-sm" id="sy-add-fut">+ Queue +8h future clock</button>
        </div>
      </div>
      ${queue.length === 0 ? `<div class="banner green">✓ Device queue is empty — all records uploaded to HQ.</div>` : `
        <div class="table-wrap" style="margin-bottom:12px;"><table><thead><tr><th>Record</th><th>Entered (device)</th><th>Status</th></tr></thead>
        <tbody>${queue.map((q) => `<tr><td><strong>${esc(q.label || q.record_type)}</strong></td><td class="mono">${esc(q.entered_at)}</td><td class="st-text st-amber">▲ Waiting for signal</td></tr>`).join("")}</tbody></table></div>
      `}
      <div class="btn-group">
        <button type="button" class="btn btn-primary" id="sy-send-btn" ${queue.length === 0 ? "disabled" : ""}>Send now</button>
        <span class="subtle">Your work is safe on this device until HQ confirms storage.</span>
      </div>
    </div>
    <div class="card">
      <div class="card-title">HQ sync ledger (server received timestamps)</div>
      <div class="table-wrap">
        <table><thead><tr><th>Station</th><th>Record</th><th>Device time / HQ received</th><th>Note</th><th>Status</th>${isHq ? "<th>Action</th>" : ""}</tr></thead>
        <tbody>${logsData.logs.map((l) => `<tr class="${l.status === "flagged" ? "row-bad" : ""}">
          <td><strong>${esc(l.station_id)}</strong></td>
          <td>${esc(l.record_type)}<div class="subtle">${esc(l.device_id)}</div></td>
          <td class="mono">${esc(l.entered_at.slice(0,19))}<br>${esc(l.received_at.slice(0,19))}</td>
          <td class="subtle">${esc(l.conflict_note)}${l.resolved_by ? `<div class="subtle">Reviewed by ${esc(l.resolved_by)}</div>` : ""}</td>
          <td><span class="st-text ${l.status === "flagged" ? "st-red" : "st-green"}">${esc(l.status)}</span></td>
          ${isHq ? `<td>${l.status === "flagged" ? `<button type="button" class="btn btn-secondary btn-sm" data-res-sync="${l.id}">Mark reviewed</button>` : "—"}</td>` : ""}
        </tr>`).join("")}</tbody></table>
      </div>
    </div>
  `;
  bindWeekFilterBar(root, () => viewSync(root));
  document.getElementById("sy-sig").onchange = (e) => {
    state.signalQuality = e.target.value;
    localStorage.setItem(SIGNAL_KEY, state.signalQuality);
    viewSync(root);
  };
  document.getElementById("sy-add-norm").onclick = () => {
    enqueueOffline({ record_type: "meal_log", label: "Meal log: lunch (offline)", payload: { date: "2026-12-27", meal_type: "dinner" } });
    renderApp();
  };
  document.getElementById("sy-add-conf").onclick = () => {
    enqueueOffline({ record_type: "attendance", label: "Attendance 26 Dec (locked conflict)", simulate_conflict: true, payload: { date: "2026-12-26" } });
    renderApp();
  };
  document.getElementById("sy-add-fut").onclick = () => {
    const fut = new Date(Date.now() + 8 * 3600 * 1000).toISOString();
    enqueueOffline({ record_type: "purchase", label: "Purchase: chicken (+8h clock skew)", entered_at: fut, payload: { item: "chicken", total: 2448 } });
    renderApp();
  };
  document.getElementById("sy-send-btn").onclick = async () => {
    try {
      const res = await api("/api/sync/upload", { method: "POST", body: { entries: queue, signal_quality: state.signalQuality } });
      saveQueue([]);
      state.lastSync = "Just now (" + res.received_at.slice(11, 16) + " UTC)";
      localStorage.setItem(LAST_SYNC_KEY, state.lastSync);
      toast(`Uploaded ${queue.length} entry/entries (${res.stored} stored, ${res.flagged} flagged).`, res.flagged > 0 ? "warn" : "ok");
      renderApp();
    } catch (err) { toast(err.message, "err"); }
  };
  root.querySelectorAll("[data-res-sync]").forEach((b) => {
    b.onclick = async () => {
      try {
        const res = await api(`/api/sync/${b.getAttribute("data-res-sync")}/resolve`, { method: "POST", body: { note: "Checked and cleared by HQ" } });
        toast(res.message, "ok");
        viewSync(root);
      } catch (err) { toast(err.message, "err"); }
    };
  });
}

// ============================================================
// COMPLETE STATION REPORT & HQ APPROVAL / AUDIT WITH PROOFS
// ============================================================
function stationReportStatusBadge(status) {
  if (status === "approved") return `<span class="st-text st-green">✓ Approved</span>`;
  if (status === "audit_flagged") return `<span class="st-text st-red">✕ Audit flagged</span>`;
  if (status === "returned") return `<span class="st-text st-amber">↩ Returned</span>`;
  return `<span class="st-text st-amber">▲ Submitted</span>`;
}

function renderStationReportSnapshotHtml(summary, proofs) {
  const b = summary.budget || {};
  const expenses = summary.expenses || [];
  const stocks = summary.stocks || [];
  const meals = summary.meals || [];
  const fb = summary.feedback || { total_count: 0, avg_rating: null, distribution: {}, by_meal: {} };
  const proofList = proofs || summary.proofs || [];
  const faceLabels = { "1": "Poor (1)", "2": "Not good (2)", "3": "OK (3)", "4": "Good (4)", "5": "Very good (5)" };

  const attSum = summary.attendance_summary || {};
  const fr = summary.fund_release || null;
  const auditFindings = summary.audit_findings || [];
  const auditVisits = summary.audit_visits || [];
  return `
    <div class="kpi-grid" style="margin-bottom:14px;">
      <div class="kpi"><div class="kpi-label">Total allocated budget</div><div class="kpi-val">${fmtRs(b.total_allocated || 0)}</div><div class="kpi-sub">${fr ? `AO released ${fmtRs(fr.released_amount)}` : "opening + funds released"}</div></div>
      <div class="kpi ${(b.total_purchases || 0) > (b.total_allocated || 0) ? "red" : "amber"}"><div class="kpi-label">Expenses (purchases)</div><div class="kpi-val">${fmtRs(summary.expenses_total || b.total_purchases || 0)}</div><div class="kpi-sub">${expenses.length} purchase record(s)</div></div>
      <div class="kpi ${(b.remaining_budget || 0) < 0 ? "red" : "green"}"><div class="kpi-label">Remaining budget</div><div class="kpi-val">${fmtRs(b.remaining_budget || 0)}</div><div class="kpi-sub">allocated minus spent</div></div>
      <div class="kpi teal"><div class="kpi-label">Attendance &amp; stock</div><div class="kpi-val">${attSum.days_logged ?? 0}/7 · ${fmtRs(b.current_stock_value || 0)}</div><div class="kpi-sub">${attSum.person_days ?? 0} person-days · meal cost ${fmtRs(summary.meals_total_cost || b.meal_stock_cost || 0)}</div></div>
    </div>
    ${(auditFindings.length || auditVisits.length) ? `
      <div class="banner info" style="margin-bottom:14px;">
        <strong>HQ audit &amp; inspections this week:</strong> ${auditFindings.length} finding(s) (${auditFindings.filter((f) => f.status === "closed").length} resolved) · ${auditVisits.length} inspector visit(s) (${auditVisits.filter((v) => v.status === "completed").length} completed).
      </div>
    ` : ""}

    <div class="card" style="margin-bottom:14px;">
      <div class="card-title">1. Expenses &amp; purchase proofs (${expenses.length})</div>
      ${expenses.length === 0 ? `<div class="subtle">No purchases recorded for this week.</div>` : `
        <div class="table-wrap"><table>
          <thead><tr><th>Date</th><th>Item</th><th>Shop</th><th>Qty</th><th>Total</th><th>Proof / Ref</th><th>Flags</th></tr></thead>
          <tbody>${expenses.map((p) => {
            const highPrice = p.usual_price && Number(p.unit_price) > Number(p.usual_price) * 1.25;
            const repeated = Boolean(p.is_repeated_flag);
            return `<tr class="${p.weak_proof || highPrice || repeated ? "row-warn" : ""}">
            <td class="mono">${esc(p.date)}</td>
            <td><strong>${esc(p.item_name)}</strong></td>
            <td>${esc(p.supplier_name)}</td>
            <td>${esc(p.qty)} ${esc(p.unit)}</td>
            <td><strong>${fmtRs(p.total_amount)}</strong></td>
            <td><span class="mono">${esc(p.proof_ref || p.bill_no || p.voucher_no || "—")}</span><div class="subtle">${esc(p.proof_type)}</div></td>
            <td>${p.weak_proof ? `<span class="st-text st-amber">Weak proof</span>` : `<span class="st-text st-green">✓ Bill</span>`}${highPrice ? ` <span class="st-text st-red">High price</span>` : ""}${repeated ? ` <span class="st-text st-red">Repeated</span>` : ""}</td>
          </tr>`;
          }).join("")}</tbody>
        </table></div>
      `}
    </div>

    <div class="card" style="margin-bottom:14px;">
      <div class="card-title">2. Stock ledger (${stocks.length} items)</div>
      <div class="table-wrap"><table>
        <thead><tr><th>Item</th><th>Opening</th><th>Delivered</th><th>Purchased</th><th>Used (meals)</th><th>Waste</th><th>Remaining</th><th>Cover</th><th>Value</th></tr></thead>
        <tbody>${stocks.map((s) => `<tr class="${s.status === "low" ? "row-bad" : s.status === "amber" ? "row-warn" : ""}">
          <td><strong>${esc(s.name)}</strong></td>
          <td>${s.opening_qty} ${esc(s.unit)}</td>
          <td>${s.deliveries_qty}</td>
          <td>${s.purchases_qty || 0}</td>
          <td>${s.food_used_qty}</td>
          <td>${s.waste_qty}</td>
          <td><strong>${s.remaining_qty} ${esc(s.unit)}</strong></td>
          <td><span class="st-text ${s.status === "low" ? "st-red" : s.status === "amber" ? "st-amber" : "st-green"}">${s.days_of_cover}d</span></td>
          <td>${fmtRs(s.stock_value || 0)}</td>
        </tr>`).join("")}</tbody>
      </table></div>
    </div>

    <div class="card" style="margin-bottom:14px;">
      <div class="card-title">3. Logged meals &amp; stock deductions (${meals.length})</div>
      ${meals.length === 0 ? `<div class="subtle">No meals logged for this week.</div>` : `
        <div class="table-wrap"><table>
          <thead><tr><th>Date</th><th>Meal</th><th>Planned vs actual</th><th>Served</th><th>Stock items used</th><th>Meal cost</th><th>Photo</th></tr></thead>
          <tbody>${meals.map((m) => `<tr class="${m.photo_reused_flag ? "row-bad" : m.served_as_planned ? "" : "row-warn"}">
            <td class="mono">${esc(m.date)}</td>
            <td style="text-transform:capitalize;"><strong>${esc(m.meal_type)}</strong></td>
            <td>${esc(m.actual_menu)}${m.served_as_planned ? "" : `<div class="subtle">Planned: ${esc(m.planned_menu || "—")} · ${esc(m.deviation_reason || "Deviation")}</div>`}</td>
            <td><strong>${m.people_served}</strong></td>
            <td>${(m.deductions || []).length > 0 ? (m.deductions || []).map((d) => `<div class="subtle">${esc(d.item_name)}: −${Number(d.qty_used).toFixed(2)} ${esc(d.unit)}</div>`).join("") : `<span class="subtle">${m.stock_items_used || 0} item(s)</span>`}</td>
            <td><strong>${fmtRs(m.meal_stock_cost || 0)}</strong></td>
            <td>${m.photo_reused_flag ? `<span class="st-text st-red">Reused flag</span>` : m.has_photo ? `<span class="st-text st-green">✓ Attached</span>` : `<span class="subtle">None</span>`}</td>
          </tr>`).join("")}</tbody>
        </table></div>
      `}
    </div>

    <div class="card" style="margin-bottom:14px;">
      <div class="card-title">4. Anonymous meal feedback (zero user identifiers)</div>
      <div class="kpi-grid" style="margin-bottom:10px;">
        <div class="kpi"><div class="kpi-label">Total anonymous ratings</div><div class="kpi-val">${fb.total_count}</div></div>
        <div class="kpi"><div class="kpi-label">Overall average</div><div class="kpi-val">${fb.avg_rating !== null && fb.avg_rating !== undefined ? `${fb.avg_rating} / 5` : "Hidden"}</div><div class="kpi-sub">${fb.avg_rating !== null && fb.avg_rating !== undefined ? "privacy threshold met (5+)" : esc(fb.hidden_reason || "Needs at least 5 ratings")}</div></div>
        ${["breakfast", "lunch", "dinner"].map((mt) => {
          const info = (fb.by_meal || {})[mt] || { count: 0, avg: null };
          return `<div class="kpi"><div class="kpi-label" style="text-transform:capitalize;">${mt}</div><div class="kpi-val">${info.count}</div><div class="kpi-sub">${info.avg !== null && info.avg !== undefined ? `avg ${info.avg}/5` : "avg hidden (<5)"}</div></div>`;
        }).join("")}
      </div>
      <div class="table-wrap"><table>
        <thead><tr><th>Rating</th><th>Count</th></tr></thead>
        <tbody>${["5", "4", "3", "2", "1"].map((k) => `<tr><td>${faceLabels[k]}</td><td><strong>${(fb.distribution || {})[k] || 0}</strong></td></tr>`).join("")}</tbody>
      </table></div>
    </div>

    <div class="card">
      <div class="card-title">5. Attached proofs bundle (${proofList.length})</div>
      ${proofList.length === 0 ? `<div class="subtle">No proofs attached for this week.</div>` : `
        <div class="table-wrap"><table>
          <thead><tr><th>Type</th><th>Date</th><th>Description</th><th>Reference</th><th>Status</th></tr></thead>
          <tbody>${proofList.map((pr) => `<tr class="${pr.weak_proof ? "row-warn" : ""}">
            <td style="text-transform:capitalize;"><strong>${esc(String(pr.kind || "").replace(/_/g, " "))}</strong></td>
            <td class="mono">${esc(pr.date || "—")}</td>
            <td>${esc(pr.title)}${pr.second_checker ? `<div class="subtle">2nd checker: ${esc(pr.second_checker)}</div>` : ""}${pr.photo_data && String(pr.photo_data).startsWith("data:image/") ? `<div style="margin-top:6px;"><img src="${pr.photo_data}" alt="Proof attachment" style="max-width:220px;max-height:140px;border:1px solid var(--border);border-radius:6px;" /></div>` : pr.photo_data ? `<div class="subtle">Attached document (${esc(pr.reference || "file")})</div>` : ""}</td>
            <td class="mono">${esc(pr.reference || "—")}</td>
            <td>${pr.weak_proof ? `<span class="st-text st-amber">Needs HQ check</span>` : `<span class="st-text st-green">✓ Verified</span>`}</td>
          </tr>`).join("")}</tbody>
        </table></div>
      `}
    </div>
  `;
}

async function viewStationReport(root) {
  const isSI = state.user.role === "station_in_charge";
  const canReview = ["hq", "auditor"].includes(state.user.role);
  const weekStart = state.selectedWeek === "all" ? (state.meta.previous_week_start || "2026-12-21") : state.selectedWeek;

  if (isSI) {
    const tab = state.subTabs.station_report || "generate";
    const sid = state.user.station_id || state.selectedStation || "S11";
    const [preview, hist] = await Promise.all([
      api(`/api/reports/station-preview?station_id=${encodeURIComponent(sid)}&week_start=${encodeURIComponent(weekStart)}`),
      api(`/api/reports/station?week_start=${encodeURIComponent(state.selectedWeek)}`),
    ]);
    if (!root || !root.isConnected) return;

    root.innerHTML = `
      <div class="page-head">
        <div>
          <h1>Station report</h1>
          <p>Complete weekly report of expenses, stocks, meals, and anonymous feedback with all proofs for HQ approval and audit.</p>
        </div>
        <div class="btn-group">
          <button type="button" class="btn btn-secondary btn-sm" id="sr-print-btn">Print report</button>
        </div>
      </div>
      ${renderWeekFilterBar(state.selectedWeek, { allowAll: true })}
      <div class="tabs">
        <button type="button" class="tab-btn ${tab === "generate" ? "active" : ""}" data-sr-tab="generate">Generate &amp; send report</button>
        <button type="button" class="tab-btn ${tab === "history" ? "active" : ""}" data-sr-tab="history">Submitted reports (${(hist.reports || []).length})</button>
      </div>
      <div id="sr-body"></div>
    `;
    bindWeekFilterBar(root, () => viewStationReport(root));
    root.querySelectorAll("[data-sr-tab]").forEach((b) => {
      b.onclick = () => { state.subTabs.station_report = b.getAttribute("data-sr-tab"); viewStationReport(root); };
    });
    const printBtn = root.querySelector("#sr-print-btn");
    if (printBtn) printBtn.onclick = () => window.print();

    const body = root.querySelector("#sr-body");
    if (!body) return;
    if (tab === "generate") {
      body.innerHTML = `
        <div class="banner teal">Previewing <strong>${esc(preview.station.id)} · ${esc(preview.station.name)}</strong> for week <strong>${esc(preview.week_start)} to ${esc(preview.week_end)}</strong>. Submitting freezes a snapshot with ${(preview.proofs || []).length} proof record(s) and sends it directly to HQ for approval &amp; audit.</div>
        ${renderStationReportSnapshotHtml(preview, preview.proofs)}
        <div class="card" style="margin-top:14px;">
          <div class="card-title">Send complete report to HQ for approval &amp; auditing</div>
          <div class="form-grid" style="margin-bottom:10px;">
            <div class="form-row" style="margin:0;">
              <label for="sr-title">Report title</label>
              <input id="sr-title" value="Weekly Station Report — ${esc(preview.station.id)} (${esc(preview.week_start)})" />
            </div>
            <div class="form-row" style="margin:0;">
              <label for="sr-proof-file">Optional extra proof file (image or PDF)</label>
              <input id="sr-proof-file" type="file" accept="image/*,.pdf" />
              ${state.reportProofName ? `<div class="subtle">Ready to attach: <strong>${esc(state.reportProofName)}</strong></div>` : ""}
            </div>
          </div>
          <div class="form-row">
            <label for="sr-notes">Cover note for HQ / audit team</label>
            <textarea id="sr-notes" rows="2" placeholder="Explain any weak proofs, deviations, shortages, or budget variance..."></textarea>
          </div>
          <div class="btn-group">
            <button type="button" class="btn btn-primary" id="sr-submit-btn">Send complete report to HQ</button>
          </div>
        </div>
      `;
      const proofFileEl = root.querySelector("#sr-proof-file");
      if (proofFileEl) proofFileEl.onchange = (e) => {
        const file = e.target.files && e.target.files[0];
        if (!file) { state.reportProofName = ""; state.reportProofData = ""; return; }
        if (file.size > 2_500_000) {
          toast("File too large. Choose a file under 2.5 MB.", "err");
          e.target.value = "";
          return;
        }
        const reader = new FileReader();
        reader.onload = () => {
          state.reportProofName = file.name;
          state.reportProofData = String(reader.result || "");
          toast(`Attached ${file.name} to report.`, "ok");
        };
        reader.readAsDataURL(file);
      };
      const submitBtn = root.querySelector("#sr-submit-btn");
      if (submitBtn) submitBtn.onclick = async () => {
        try {
          const titleEl = root.querySelector("#sr-title");
          const notesEl = root.querySelector("#sr-notes");
          const res = await api("/api/reports/station/submit", {
            method: "POST",
            body: {
              station_id: preview.station.id,
              week_start: preview.week_start,
              title: titleEl ? titleEl.value.trim() : "",
              notes: notesEl ? notesEl.value.trim() : "",
              extra_proof_name: state.reportProofName || "",
              extra_proof_data: state.reportProofData || "",
            },
          });
          state.reportProofName = "";
          state.reportProofData = "";
          toast(res.message, "ok");
          state.subTabs.station_report = "history";
          viewStationReport(root);
        } catch (err) { toast(err.message, "err"); }
      };
    } else {
      const rows = hist.reports || [];
      body.innerHTML = `
        <div class="card">
          <div class="card-title">Reports submitted by ${esc(sid)}</div>
          ${rows.length === 0 ? `<div class="subtle">No reports submitted yet. Use "Generate &amp; send report" to submit this week's complete package to HQ.</div>` : `
            <div class="table-wrap"><table>
              <thead><tr><th>Report</th><th>Week</th><th>Expenses</th><th>Remaining</th><th>Meals / Feedback</th><th>Proofs</th><th>Status</th><th>HQ note</th><th>Action</th></tr></thead>
              <tbody>${rows.map((r) => `<tr>
                <td><strong>#${r.id} · ${esc(r.title)}</strong><div class="subtle">Sent ${esc((r.submitted_at || "").slice(0, 16).replace("T", " "))}</div></td>
                <td class="mono">${esc(r.week_start)}</td>
                <td>${fmtRs(r.expenses_total || 0)}</td>
                <td>${fmtRs(r.remaining_budget || 0)}</td>
                <td>${r.meals_count || 0} meals / ${r.feedback_count || 0} ratings</td>
                <td>${r.proof_count || 0}${r.weak_proof_count ? ` <span class="st-text st-amber">(${r.weak_proof_count} weak)</span>` : ""}</td>
                <td>${stationReportStatusBadge(r.status)}</td>
                <td class="subtle">${esc(r.review_note || "—")}</td>
                <td><button type="button" class="btn btn-secondary btn-sm" data-sr-view="${r.id}">View snapshot</button></td>
              </tr>`).join("")}</tbody>
            </table></div>
          `}
        </div>
      `;
      body.querySelectorAll("[data-sr-view]").forEach((b) => {
        b.onclick = async () => {
          try {
            const detail = await api(`/api/reports/station/${b.getAttribute("data-sr-view")}`);
            const rep = detail.report;
            openModal(`Report #${rep.id} — ${rep.station_id}`, `${rep.week_start} to ${rep.week_end} · ${rep.status.replace(/_/g, " ")}`, `
              <div class="banner ${rep.status === "approved" ? "green" : rep.status === "audit_flagged" ? "red" : "teal"}">
                <strong>${esc(rep.title)}</strong> · ${esc(rep.week_start)} to ${esc(rep.week_end)} · Status: <strong>${esc(rep.status.replace(/_/g, " "))}</strong>
                ${rep.review_note ? `<div class="subtle" style="margin-top:4px;">Review note (${esc(rep.reviewed_by || "HQ")}): ${esc(rep.review_note)}</div>` : ""}
              </div>
              ${rep.notes ? `<div class="card" style="margin-bottom:12px;"><div class="card-title">Station cover note</div><div>${esc(rep.notes)}</div></div>` : ""}
              ${renderStationReportSnapshotHtml(rep.summary || {}, rep.proofs || [])}
            `);
          } catch (err) { toast(err.message, "err"); }
        };
      });
    }
    return;
  }

  // HQ / Auditor / Accounts view of submitted station reports
  const filterStatus = state.subTabs.station_report_filter || "";
  const qsParts = [];
  if (filterStatus) qsParts.push(`status=${encodeURIComponent(filterStatus)}`);
  qsParts.push(`week_start=${encodeURIComponent(state.selectedWeek)}`);
  const data = await api(`/api/reports/station?${qsParts.join("&")}`);
  if (!root || !root.isConnected) return;
  const counts = data.counts || { submitted: 0, approved: 0, returned: 0, audit_flagged: 0 };
  const rows = data.reports || [];

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Station reports</h1>
        <p>Inspect complete weekly station packages (expenses, stock ledger, meals, anonymous feedback, and proofs). Only HQ Officer (DC) can give final approval.</p>
      </div>
    </div>
    ${renderWeekFilterBar(state.selectedWeek, { allowAll: true })}
    <div class="kpi-grid">
      <div class="kpi amber"><div class="kpi-label">Waiting review</div><div class="kpi-val">${counts.submitted}</div></div>
      <div class="kpi green"><div class="kpi-label">Approved</div><div class="kpi-val">${counts.approved}</div></div>
      <div class="kpi red"><div class="kpi-label">Audit flagged</div><div class="kpi-val">${counts.audit_flagged}</div></div>
      <div class="kpi"><div class="kpi-label">Returned</div><div class="kpi-val">${counts.returned}</div></div>
    </div>
    <div class="tabs">
      ${[["", "All"], ["submitted", "Submitted"], ["approved", "Approved"], ["audit_flagged", "Audit flagged"], ["returned", "Returned"]].map(([val, lbl]) => `
        <button type="button" class="tab-btn ${filterStatus === val ? "active" : ""}" data-sr-filter="${val}">${lbl}</button>
      `).join("")}
    </div>
    <div class="card">
      ${rows.length === 0 ? `<div class="subtle">No station reports match this filter yet. Station in-charge (SI) sends reports from their Station report screen.</div>` : `
        <div class="table-wrap"><table>
          <thead><tr><th>Report</th><th>Station</th><th>Week</th><th>Expenses / Rem.</th><th>Meals / Feedback</th><th>Proofs</th><th>Status</th><th>Action</th></tr></thead>
          <tbody>${rows.map((r) => `<tr>
            <td><strong>#${r.id} · ${esc(r.title)}</strong><div class="subtle">By ${esc(r.submitted_by)}</div></td>
            <td><strong>${esc(r.station_id)}</strong><div class="subtle">${esc(r.station_name)}</div></td>
            <td class="mono">${esc(r.week_start)}</td>
            <td>${fmtRs(r.expenses_total || 0)}<div class="subtle">Rem: ${fmtRs(r.remaining_budget || 0)}</div></td>
            <td>${r.meals_count || 0} meals / ${r.feedback_count || 0} ratings</td>
            <td>${r.proof_count || 0}${r.weak_proof_count ? ` <span class="st-text st-amber">(${r.weak_proof_count} weak)</span>` : ""}</td>
            <td>${stationReportStatusBadge(r.status)}</td>
            <td><button type="button" class="btn btn-primary btn-sm" data-sr-inspect="${r.id}">${canReview ? "Inspect &amp; review" : "View"}</button></td>
          </tr>`).join("")}</tbody>
        </table></div>
      `}
    </div>
  `;
  bindWeekFilterBar(root, () => viewStationReport(root));
  root.querySelectorAll("[data-sr-filter]").forEach((b) => {
    b.onclick = () => { state.subTabs.station_report_filter = b.getAttribute("data-sr-filter"); viewStationReport(root); };
  });
  root.querySelectorAll("[data-sr-inspect]").forEach((b) => {
    b.onclick = async () => {
      try {
        const detail = await api(`/api/reports/station/${b.getAttribute("data-sr-inspect")}`);
        const rep = detail.report;
        const canApprove = state.user.role === "hq";
        openModal(`Inspect report #${rep.id} — ${rep.station_id}`, `${rep.station_name} · ${rep.week_start} to ${rep.week_end}`, `
          <div class="banner ${rep.status === "approved" ? "green" : rep.status === "audit_flagged" ? "red" : "teal"}">
            <strong>${esc(rep.station_name)}</strong> · Week ${esc(rep.week_start)} to ${esc(rep.week_end)} · Submitted by ${esc(rep.submitted_by)}
            ${rep.review_note ? `<div class="subtle" style="margin-top:4px;">Current review note (${esc(rep.reviewed_by || "HQ")}): ${esc(rep.review_note)}</div>` : ""}
          </div>
          ${rep.notes ? `<div class="card" style="margin-bottom:12px;"><div class="card-title">Station cover note</div><div>${esc(rep.notes)}</div></div>` : ""}
          ${renderStationReportSnapshotHtml(rep.summary || {}, rep.proofs || [])}
          ${canReview ? `
            <div class="card" style="margin-top:14px;">
              <div class="card-title">HQ / Audit decision</div>
              <div class="form-row">
                <label for="sr-rev-note">Review note (required if returning or flagging for audit)</label>
                <textarea id="sr-rev-note" rows="2" placeholder="Record audit observations or approval remarks...">${esc(rep.review_note || "")}</textarea>
              </div>
              <div class="btn-group">
                ${canApprove ? `<button type="button" class="btn btn-primary" id="sr-act-approve">Approve report</button>` : `<span class="subtle">Final approval requires HQ Officer (DC).</span>`}
                <button type="button" class="btn btn-secondary" id="sr-act-return">Return for correction</button>
                <button type="button" class="btn btn-danger" id="sr-act-flag">Flag for audit</button>
              </div>
            </div>
          ` : ""}
        `);
        if (canReview) {
          const submitReview = async (status) => {
            try {
              const note = (document.getElementById("sr-rev-note") || {}).value || "";
              const res = await api(`/api/reports/station/${rep.id}/review`, {
                method: "POST",
                body: { status, review_note: note.trim() },
              });
              toast(res.message, status === "approved" ? "ok" : "warn");
              closeModal();
              viewStationReport(root);
            } catch (err) { toast(err.message, "err"); }
          };
          const ab = document.getElementById("sr-act-approve");
          if (ab) ab.onclick = () => submitReview("approved");
          const rb = document.getElementById("sr-act-return");
          if (rb) rb.onclick = () => submitReview("returned");
          const fb = document.getElementById("sr-act-flag");
          if (fb) fb.onclick = () => submitReview("audit_flagged");
        }
      } catch (err) { toast(err.message, "err"); }
    };
  });
}

