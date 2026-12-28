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
          <p>Sign in to see the jobs allowed for your role. Sample data across 31 DES/MES stations.</p>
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
                <option value="station_in_charge">Station in-charge</option>
                <option value="cook">Cook / Sepoy</option>
                <option value="committee">Committee member</option>
                <option value="accounts">Accounts officer</option>
                <option value="hq">HQ officer (DC Messing)</option>
                <option value="auditor">Audit inspector</option>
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
        <p>${esc(fmtShortDate(data.today))} · ${esc(state.user.station_id ? "Station " + state.user.station_id : "All " + (state.meta?.stations?.length || 31) + " stations")}</p>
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
    <div class="tabs">
      <button type="button" class="tab-btn ${tab === "daily" ? "active" : ""}" id="att-tab-daily">Daily attendance</button>
      <button type="button" class="tab-btn ${tab === "correction" ? "active" : ""}" id="att-tab-corr">Request a correction</button>
    </div>
    <div id="att-body"></div>
  `;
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
            <input type="date" id="att-date" value="${esc(data.date)}" />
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
    document.getElementById("att-date").onchange = (e) => { state.attDate = e.target.value; viewAttendance(root); };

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
  const [corrData, scData] = await Promise.all([
    api(`/api/corrections?station_id=${encodeURIComponent(sid)}`),
    api(`/api/sunday-count?station_id=${encodeURIComponent(sid)}&week_start=${encodeURIComponent(state.meta.week_start)}`),
  ]);
  const pending = corrData.corrections.filter((c) => c.status === "pending");

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Committee checks</h1>
        <p>Your independent second check makes station records trustworthy.</p>
      </div>
    </div>
    <div class="tabs">
      <button type="button" class="tab-btn ${tab === "corrections" ? "active" : ""}" id="com-tab-corr">Corrections to check (${pending.length})</button>
      <button type="button" class="tab-btn ${tab === "sunday" ? "active" : ""}" id="com-tab-sun">Sunday count</button>
    </div>
    <div id="com-body"></div>
  `;
  document.getElementById("com-tab-corr").onclick = () => { state.subTabs.committee = "corrections"; viewCommittee(root); };
  document.getElementById("com-tab-sun").onclick = () => { state.subTabs.committee = "sunday"; viewCommittee(root); };
  const body = document.getElementById("com-body");

  if (tab === "corrections") {
    if (pending.length === 0) {
      body.innerHTML = `<div class="card"><div class="banner green">✓ No pending attendance corrections waiting for your check.</div></div>`;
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
// WORKFLOW 4: FUND APPROVAL (ALL 25 STATIONS)
// ============================================================
async function viewFunds(root) {
  const wk = state.meta.week_start;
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
  const tab = state.subTabs.purchases || (state.user.role === "hq" ? "shops" : "new");
  const [pData, sData] = await Promise.all([
    api(`/api/purchases?station_id=${encodeURIComponent(sid)}`),
    api(state.user.role === "hq" ? "/api/suppliers" : `/api/suppliers?station_id=${encodeURIComponent(sid)}`),
  ]);
  const stationShops = sData.suppliers.filter((s) => s.station_id === sid);
  const canEnter = state.user.role === "station_in_charge";
  const isHq = state.user.role === "hq";

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Purchases &amp; shops</h1>
        <p>Every purchase carries proof; no-bill entries create a numbered weak-proof voucher with a second checker.</p>
      </div>
      ${stationPickerBar(sid, "pur-st-sel")}
    </div>
    <div class="tabs">
      <button type="button" class="tab-btn ${tab === "new" ? "active" : ""}" id="p-tab-new">New purchase</button>
      <button type="button" class="tab-btn ${tab === "history" ? "active" : ""}" id="p-tab-hist">Recent purchases (${pData.purchases.length})</button>
      <button type="button" class="tab-btn ${tab === "shops" ? "active" : ""}" id="p-tab-shops">Shops &amp; price history (${sData.suppliers.length})</button>
    </div>
    <div id="p-body"></div>
  `;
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
          <div class="form-row"><label for="pur-date">Date</label><input type="date" id="pur-date" value="${esc(state.meta.today)}" /></div>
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
      document.getElementById("pur-total").textContent = fmtRs(qty * pr);
      const warn = document.getElementById("pur-price-warn");
      const diffPct = ((pr - usual) / Math.max(1, usual)) * 100;
      if (diffPct > 25) {
        warn.className = "banner red";
        warn.textContent = `▲ Warning: price is ${diffPct.toFixed(0)}% above usual local rate (Rs ${usual}). This will be visible to HQ.`;
      } else {
        warn.className = "banner green";
        warn.textContent = `✓ Usual price here is about Rs ${usual}`;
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
  const tab = state.subTabs.ration || "stock";
  const [stData, delData] = await Promise.all([
    api(`/api/stock?station_id=${encodeURIComponent(sid)}`),
    api(`/api/ration/deliveries?station_id=${encodeURIComponent(sid)}`),
  ]);
  const canDeliver = ["station_in_charge", "committee"].includes(state.user.role);
  const canWaste = ["station_in_charge", "cook"].includes(state.user.role);

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Ration and stock</h1>
        <p>Stock as of ${esc(fmtShortDate(stData.as_of))}. Days of cover = how long remaining stock lasts at today's headcount.</p>
      </div>
      ${stationPickerBar(sid, "rat-st-sel")}
    </div>
    <div class="tabs">
      <button type="button" class="tab-btn ${tab === "stock" ? "active" : ""}" id="r-tab-stock">Stock now (${stData.summary.low_count} low)</button>
      <button type="button" class="tab-btn ${tab === "delivery" ? "active" : ""}" id="r-tab-del">Receive a delivery</button>
      <button type="button" class="tab-btn ${tab === "waste" ? "active" : ""}" id="r-tab-waste">Waste log</button>
    </div>
    <div id="r-body"></div>
  `;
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
    body.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi red"><div class="kpi-label">Low (&lt;2 days)</div><div class="kpi-val">${stData.summary.low_count}</div></div>
        <div class="kpi amber"><div class="kpi-label">Getting low (&lt;4 days)</div><div class="kpi-val">${stData.summary.amber_count}</div></div>
        <div class="kpi green"><div class="kpi-label">Enough (4+ days)</div><div class="kpi-val">${stData.summary.enough_count}</div></div>
      </div>
      <div class="card"><div class="card-title">Bulk ration staples</div>${bulk.map(renderRow).join("")}</div>
      <div class="card"><div class="card-title">Other mess stock</div>${others.map(renderRow).join("")}</div>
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
async function viewMenuPlanner(root) {
  const isHq = state.user.role === "hq";
  if (!state.menuResult) {
    state.menuParams.station_id = state.user.station_id || state.menuParams.station_id || "S11";
    state.menuResult = await api("/api/menus/generate", { method: "POST", body: state.menuParams });
  }
  const r = state.menuResult;
  const st = r.station;
  const w = r.weather;
  const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const mp = state.menuParams;

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Menu planner</h1>
        <p>Climate-, location-, nutrition-, budget-, and stock-aware weekly meal recommendation engine.</p>
      </div>
      ${isHq ? `<div class="btn-group">
        <button type="button" class="btn btn-secondary" id="mn-save-draft">Save as draft</button>
        <button type="button" class="btn btn-primary" id="mn-save-app">Save and approve</button>
      </div>` : `<span class="subtle">Station view — click any dish to inspect factor scores</span>`}
    </div>

    <div class="card">
      <div class="form-grid">
        <div class="form-row"><label for="mp-st">Station</label><select id="mp-st" ${["station_in_charge", "cook"].includes(state.user.role) ? "disabled" : ""}>${stationOptionsHtml(mp.station_id)}</select></div>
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
        <button type="button" class="btn btn-primary" id="mp-regen-btn">Generate recommendations</button>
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

  document.getElementById("mp-regen-btn").onclick = async () => {
    const allergens = [];
    if (document.getElementById("mp-nodairy").checked) allergens.push("dairy");
    if (document.getElementById("mp-noegg").checked) allergens.push("eggs");
    state.menuParams = {
      station_id: document.getElementById("mp-st").value,
      week_start: state.meta.week_start,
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
    viewMenuPlanner(root);
  };

  if (isHq) {
    const saveMenu = async (status) => {
      try {
        const res = await api("/api/menus/save", {
          method: "POST",
          body: {
            station_id: state.menuParams.station_id,
            week_start: state.menuParams.week_start,
            status,
            target_calories: state.menuParams.target_calories,
            budget_per_day: state.menuParams.budget_per_day,
            location_importance: state.menuParams.location_importance,
            activity_profile: state.menuParams.activity_profile,
            weather_mode: state.menuParams.weather_mode,
            weather: r.weather,
            plan: r.plan,
            shopping_list: r.shopping_list,
            stats: r.stats,
          },
        });
        toast(res.message, "ok");
      } catch (err) { toast(err.message, "err"); }
    };
    document.getElementById("mn-save-draft").onclick = () => saveMenu("draft");
    document.getElementById("mn-save-app").onclick = () => saveMenu("approved");
  }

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
      openModal(`${day} · ${mt.toUpperCase()}`, `Factor breakdown & alternatives for ${st.name}`, html);
      document.querySelectorAll("[data-swap-id]").forEach((sb) => {
        sb.onclick = () => {
          const picked = alts.find((x) => x.id === sb.getAttribute("data-swap-id"));
          if (picked) {
            state.menuResult.plan[day][mt] = picked;
            // Recompute day totals
            const m = state.menuResult.plan[day];
            const dt = state.menuResult.daily_totals.find((x) => x.day === day);
            if (dt) {
              dt.calories = m.breakfast.calories + m.lunch.calories + m.dinner.calories;
              dt.cost_rs = m.breakfast.cost_rs + m.lunch.cost_rs + m.dinner.cost_rs;
              dt.cal_within_12 = Math.abs(dt.calories - state.menuParams.target_calories) / state.menuParams.target_calories <= 0.12;
            }
            closeModal();
            toast(`Swapped ${day} ${mt} to ${picked.name}.`, "ok");
            viewMenuPlanner(root);
          }
        };
      });
    };
  });
}

// ============================================================
// WORKFLOW 11: MEAL SERVICE LOG (COOK / SEPOY)
// ============================================================
async function viewMeals(root) {
  const sid = state.user.station_id || state.selectedStation;
  const data = await api(`/api/meals?station_id=${encodeURIComponent(sid)}&date=${encodeURIComponent(state.meta.today)}`);
  const loggedMap = {};
  data.logs.forEach((l) => { loggedMap[l.meal_type] = l; });
  const slot = state.mealSlot;
  const existing = loggedMap[slot];
  const planned = data.planned_menu[slot] || "Approved meal";
  const canLog = state.user.role === "cook";

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Log a meal</h1>
        <p>Record what was served, how many ate, and a photo of the food.</p>
      </div>
      <div class="subtle">Present today: <strong>${data.people_present}</strong></div>
    </div>
    <div class="card">
      <div class="card-title"><span class="step-num">1</span> Which meal?</div>
      <div class="meal-slots">
        ${[["breakfast","Breakfast 7–9 am"], ["lunch","Lunch 12–2 pm"], ["dinner","Dinner 7–9 pm"]].map(([k, lbl]) => `
          <button type="button" class="slot-btn ${slot === k ? "active" : ""} ${loggedMap[k] ? "done" : ""}" data-slot="${k}">
            ${loggedMap[k] ? "✓ " : ""}${lbl}
          </button>`).join("")}
      </div>

      ${existing ? `
        <div class="banner green">✓ ${slot.toUpperCase()} already logged for ${esc(data.date)} — ${existing.people_served} served (${esc(existing.actual_menu)}).
        ${existing.photo_reused_flag ? `<br><span class="st-text st-red">▲ Photo fingerprint matched an earlier upload.</span>` : ""}</div>
      ` : `
        <div class="card-title"><span class="step-num">2</span> What was served for ${slot}?</div>
        <div class="banner info"><strong>Approved menu for today:</strong> ${esc(planned)}</div>
        <div class="radio-row">
          <label class="radio-label"><input type="radio" name="ml-plan" value="yes" checked /> Yes, as planned</label>
          <label class="radio-label"><input type="radio" name="ml-plan" value="no" /> No, it was different</label>
        </div>
        <div id="ml-dev-fields" class="hidden form-grid">
          <div class="form-row"><label for="ml-actual">Actual menu served</label><input type="text" id="ml-actual" placeholder="e.g. Daal moong + roti" /></div>
          <div class="form-row"><label for="ml-reason">Reason for change</label><input type="text" id="ml-reason" placeholder="e.g. Fresh chicken delayed" /></div>
        </div>
        <div class="card-title" style="margin-top:10px;"><span class="step-num">3</span> How many people ate?</div>
        <div class="form-row" style="max-width:220px;">
          <input type="number" id="ml-served" value="${data.people_present}" />
          <div id="ml-hc-warn" class="subtle">Matches present headcount (${data.people_present}).</div>
        </div>
        <div class="card-title" style="margin-top:10px;"><span class="step-num">4</span> Photo of the food</div>
        <input type="file" id="ml-photo" accept="image/*" />
        ${state.mealPhoto ? `<img src="${esc(state.mealPhoto)}" class="photo-preview" alt="Meal preview" />` : ""}
        <div id="ml-msg"></div>
        <button type="button" class="btn btn-primary" id="ml-save-btn" style="margin-top:12px;" ${canLog ? "" : "disabled"}>Save ${slot}</button>
      `}
    </div>
  `;
  root.querySelectorAll("[data-slot]").forEach((b) => { b.onclick = () => { state.mealSlot = b.getAttribute("data-slot"); viewMeals(root); }; });
  if (!existing) {
    document.querySelectorAll('input[name="ml-plan"]').forEach((r) => {
      r.onchange = () => document.getElementById("ml-dev-fields").classList.toggle("hidden", r.value === "yes");
    });
    document.getElementById("ml-served").oninput = (e) => {
      const n = Number(e.target.value) || 0;
      const pct = Math.abs(n - data.people_present) / Math.max(1, data.people_present);
      const w = document.getElementById("ml-hc-warn");
      if (pct > 0.15) { w.className = "st-text st-red"; w.textContent = `▲ Differs >15% from present staff (${data.people_present}).`; }
      else { w.className = "subtle"; w.textContent = `Within 15% of present headcount (${data.people_present}).`; }
    };
    document.getElementById("ml-photo").onchange = (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const rd = new FileReader();
      rd.onload = () => { state.mealPhoto = String(rd.result || ""); viewMeals(root); };
      rd.readAsDataURL(file);
    };
    document.getElementById("ml-save-btn").onclick = async () => {
      const asPlanned = document.querySelector('input[name="ml-plan"]:checked').value === "yes";
      try {
        const res = await api("/api/meals", {
          method: "POST",
          body: {
            station_id: sid,
            date: data.date,
            meal_type: slot,
            served_as_planned: asPlanned,
            actual_menu: asPlanned ? "" : document.getElementById("ml-actual").value.trim(),
            deviation_reason: asPlanned ? "" : document.getElementById("ml-reason").value.trim(),
            people_served: Number(document.getElementById("ml-served").value),
            photo_data: state.mealPhoto,
          },
        });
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
// WORKFLOW 14: HQ OVERVIEW & 14-CHECK DOSSIER
// ============================================================
async function viewHqOverview(root) {
  const data = await api("/api/hq/overview");
  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>HQ overview</h1>
        <p>Where to look first. Scores are prompts to check, never proof.</p>
      </div>
    </div>
    <div class="kpi-grid">
      <div class="kpi red"><div class="kpi-label">High priority (≥22)</div><div class="kpi-val">${data.summary.high}</div></div>
      <div class="kpi amber"><div class="kpi-label">Medium (9–21)</div><div class="kpi-val">${data.summary.medium}</div></div>
      <div class="kpi green"><div class="kpi-label">Low (&lt;9)</div><div class="kpi-val">${data.summary.low}</div></div>
      <div class="kpi"><div class="kpi-label">Pending shops / sync</div><div class="kpi-val">${data.summary.pending_shops} / ${data.summary.flagged_sync}</div><div class="kpi-sub">${data.summary.overdue_findings} overdue finding(s)</div></div>
    </div>
    <div class="card">
      <div class="card-title">All ${data.stations.length} stations · click any station for 14-check breakdown</div>
      <div class="station-grid">
        ${data.stations.map((s) => `
          <button type="button" class="st-tile ${s.level.toLowerCase()}" data-st-id="${esc(s.station_id)}">
            <div class="st-tile-top"><span>${esc(s.station_id)}</span><span>${esc(s.level)}</span></div>
            <div class="st-tile-name">${esc(s.short_name)}</div>
            <div class="st-tile-score">${s.score}</div>
          </button>`).join("")}
      </div>
    </div>
    <div class="card">
      <div class="card-title">Look at these first</div>
      <div class="alert-list">
        ${data.look_first.map((s) => `
          <div class="alert-card ${s.level.toLowerCase()}" data-st-id="${esc(s.station_id)}">
            <div style="font-weight:700;font-size:14.5px;">${esc(s.station_id)} ${esc(s.station_name)} — ${esc(s.level)} warning, score ${s.score}</div>
            ${s.top_reasons.slice(0, 3).map((r) => `<div class="muted" style="font-size:13px;margin-top:3px;">• ${esc(r.reason)} (+${r.points})</div>`).join("")}
          </div>`).join("")}
      </div>
      <div class="banner info" style="margin-top:14px;margin-bottom:0;">${esc(data.disclaimer)}</div>
    </div>
  `;
  root.querySelectorAll("[data-st-id]").forEach((el) => {
    el.onclick = () => openStationDossier(el.getAttribute("data-st-id"));
  });
}

async function openStationDossier(sid) {
  try {
    const d = await api(`/api/hq/station/${encodeURIComponent(sid)}`);
    const w = d.warning;
    const html = `
      <div class="banner ${w.level === "High" ? "red" : w.level === "Medium" ? "amber" : "green"}">
        <strong>${esc(w.level)} priority — score ${w.score} / 100</strong><br>
        A warning score is not proof of wrongdoing. It only helps HQ choose where to look first.
      </div>
      <div class="card-title">14 weighted checks</div>
      <div class="table-wrap" style="margin-bottom:14px;">
        <table><thead><tr><th>#</th><th>Check</th><th class="num">Weight</th><th class="num">Points</th><th>Plain-language reason</th></tr></thead>
        <tbody>${w.checks.map((c) => `<tr class="${c.points >= 8 ? "row-bad" : c.points > 0 ? "row-warn" : ""}">
          <td>${c.id}</td><td><strong>${esc(c.label)}</strong></td><td class="num muted">${c.weight}</td><td class="num"><strong>${c.points}</strong></td><td class="subtle">${esc(c.reason)}</td>
        </tr>`).join("")}</tbody></table>
      </div>
      <div class="two-col">
        <div>
          <div class="card-title">Recent deliveries</div>
          <div class="table-wrap"><table><thead><tr><th>Date</th><th>Item</th><th class="num">Short %</th></tr></thead>
          <tbody>${d.deliveries.slice(0,5).map((x) => `<tr><td>${esc(x.date)}</td><td>${esc(x.item_name)}</td><td class="num ${x.is_shortage_flag ? "st-text st-red" : ""}">${x.shortage_pct}%</td></tr>`).join("")}</tbody></table></div>
        </div>
        <div>
          <div class="card-title">Anonymous meal feedback</div>
          <div class="banner info">${d.feedback.hidden ? `${d.feedback.count} ratings — hidden below 5 threshold` : `Average ${d.feedback.average} / 5 across ${d.feedback.count} anonymous ratings`}</div>
        </div>
      </div>
    `;
    openModal(`${d.station.id} · ${d.station.name}`, `${d.station.city || ""}, ${d.station.province} · ${d.station.distance_km ?? 0} km · ${d.station.personnel_count} personnel · ${d.station.signal_quality} signal`, html);
  } catch (err) { toast(err.message, "err"); }
}

// ============================================================
// WORKFLOW 15: AUDIT VISITS & FINDINGS
// ============================================================
async function viewAudit(root) {
  const data = await api("/api/audit");
  const isHq = state.user.role === "hq";
  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Audit</h1>
        <p>Visits, findings, and follow-up. Auditors add findings without altering original station records.</p>
      </div>
    </div>
    <div class="kpi-grid">
      <div class="kpi amber"><div class="kpi-label">Open</div><div class="kpi-val">${data.counts.open}</div></div>
      <div class="kpi red"><div class="kpi-label">Overdue</div><div class="kpi-val">${data.counts.overdue}</div></div>
      <div class="kpi"><div class="kpi-label">Scheduled visits</div><div class="kpi-val">${data.counts.scheduled}</div></div>
      <div class="kpi green"><div class="kpi-label">Closed</div><div class="kpi-val">${data.counts.closed}</div></div>
    </div>
    <div class="card">
      <div class="card-title">Findings board</div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Station</th><th>Finding</th><th>Severity</th><th>Owner / Deadline</th><th>Status</th><th>Update</th></tr></thead>
          <tbody>
            ${data.findings.map((f) => `<tr class="${f.status === "overdue" ? "row-bad" : f.status === "open" ? "row-warn" : ""}">
              <td><strong>${esc(f.station_id)}</strong><div class="subtle">${esc(f.station_name)}</div></td>
              <td>${esc(f.finding)}</td>
              <td class="st-text ${f.severity === "high" ? "st-red" : f.severity === "medium" ? "st-amber" : "st-slate"}">${esc(f.severity)}</td>
              <td class="subtle">${esc(f.responsible_person)}<br>Due ${esc(f.deadline)}</td>
              <td><span class="st-text ${f.status === "closed" ? "st-green" : f.status === "overdue" ? "st-red" : "st-amber"}">${esc(f.status)}</span></td>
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
    </div>
    <div class="two-col">
      ${isHq ? `<div class="card">
        <div class="card-title"><span class="step-num">1</span> Schedule a surprise visit</div>
        <div class="form-row"><label for="av-st">Station</label><select id="av-st">${stationOptionsHtml("S13")}</select></div>
        <div class="form-row"><label for="av-date">Date</label><input type="date" id="av-date" value="2026-12-30" /></div>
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
          <div class="form-row"><label for="af-owner">Responsible person</label><input type="text" id="af-owner" placeholder="Subedar Saleem (S19)" /></div>
          <div class="form-row"><label for="af-due">Deadline</label><input type="date" id="af-due" value="2027-01-10" /></div>
        </div>
        <button type="button" class="btn btn-primary" id="af-save-btn">Add finding</button>
      </div>
    </div>
    <div class="card"><div class="card-title">Scheduled &amp; past visits</div>
      <div class="table-wrap"><table><thead><tr><th>Station</th><th>Date</th><th>Note</th><th>Scheduled by</th><th>Status</th></tr></thead>
      <tbody>${data.visits.map((v) => `<tr><td><strong>${esc(v.station_name)}</strong></td><td>${esc(v.visit_date)}</td><td>${esc(v.note || "—")}</td><td class="subtle">${esc(v.scheduled_by)}</td><td class="st-text ${v.status === "completed" ? "st-green" : "st-slate"}">${esc(v.status)}</td></tr>`).join("")}</tbody></table></div>
    </div>
  `;
  root.querySelectorAll(".au-fstatus").forEach((sel) => {
    sel.onchange = async () => {
      try {
        const res = await api(`/api/audit/findings/${sel.getAttribute("data-fid")}`, { method: "PATCH", body: { status: sel.value } });
        toast(res.message, "ok");
        viewAudit(root);
      } catch (err) { toast(err.message, "err"); }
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
  const tab = state.subTabs.reports || "targets";
  const [rep, trail] = await Promise.all([
    api("/api/reports"),
    api("/api/audit-trail"),
  ]);
  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Reports &amp; success targets</h1>
        <p>Weekly and monthly performance against the Section 10 design targets.</p>
      </div>
      <button type="button" class="btn btn-primary" id="rep-csv-btn">Download CSV</button>
    </div>
    <div class="tabs">
      <button type="button" class="tab-btn ${tab === "targets" ? "active" : ""}" id="rp-tab-tgt">Targets &amp; ${rep.stations.length}-station report</button>
      <button type="button" class="tab-btn ${tab === "trail" ? "active" : ""}" id="rp-tab-trl">Immutable audit trail (${trail.entries.length})</button>
    </div>
    <div id="rp-body"></div>
  `;
  document.getElementById("rp-tab-tgt").onclick = () => { state.subTabs.reports = "targets"; viewReports(root); };
  document.getElementById("rp-tab-trl").onclick = () => { state.subTabs.reports = "trail"; viewReports(root); };
  document.getElementById("rep-csv-btn").onclick = async () => {
    try {
      const resp = await fetch("/api/reports/export-csv", { headers: { Authorization: "Bearer " + state.token } });
      if (!resp.ok) throw new Error("CSV export failed");
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = "mmas_station_report.csv"; a.click();
      URL.revokeObjectURL(url);
      toast("Downloaded mmas_station_report.csv", "ok");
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
        <div class="card-title">${rep.stations.length}-station monthly report</div>
        <div class="table-wrap">
          <table><thead><tr><th>Station</th><th class="num">Personnel</th><th class="num">Est. meals</th><th class="num">Spent</th><th class="num">Cost / meal</th><th class="num">Avg rating</th><th class="num">Score</th></tr></thead>
          <tbody>${rep.stations.map((s) => `<tr>
            <td><strong>${esc(s.station_id)}</strong> ${esc(s.short_name)}</td>
            <td class="num">${s.personnel_count}</td>
            <td class="num">${s.meals_logged_month.toLocaleString()}</td>
            <td class="num">${fmtRs(s.total_spent)}</td>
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
  const logsData = await api("/api/sync/logs");
  const isHq = ["hq", "auditor"].includes(state.user.role);
  const limitLabel = { strong: "24h", weak: "72h", offline: "120h" }[state.signalQuality] || "72h";

  root.innerHTML = `
    <div class="page-head">
      <div>
        <h1>Sync status</h1>
        <p>Work never stops without signal. Conflicting versions and future device clocks are always kept and flagged.</p>
      </div>
    </div>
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
          <td class="subtle">${esc(l.conflict_note)}</td>
          <td><span class="st-text ${l.status === "flagged" ? "st-red" : "st-green"}">${esc(l.status)}</span></td>
          ${isHq ? `<td>${l.status === "flagged" ? `<button type="button" class="btn btn-secondary btn-sm" data-res-sync="${l.id}">Mark reviewed</button>` : "—"}</td>` : ""}
        </tr>`).join("")}</tbody></table>
      </div>
    </div>
  `;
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
