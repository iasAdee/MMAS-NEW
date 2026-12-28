/* Offline-ready interactive SVG map of Pakistan for MMAS HQ Overview.
 * Uses real [lon, lat] coordinates projected with cos(30°) equirectangular scaling.
 * Supports smooth zoom/pan, province/corridor focus presets, anti-overlap clustering
 * with leader lines to true coordinates, metric-driven circle colors & sizing,
 * rich hover tooltips, and click-to-open weekly performance reports.
 */
(function () {
  "use strict";

  const MAP_W = 680;
  const MAP_H = 600;
  const LON_MIN = 60.4;
  const LON_MAX = 78.2;
  const LAT_MIN = 23.2;
  const LAT_MAX = 37.3;
  const COS_MID = Math.cos((30.2 * Math.PI) / 180); // ~0.864

  const X_SPAN = (LON_MAX - LON_MIN) * COS_MID;
  const Y_SPAN = LAT_MAX - LAT_MIN;
  const SCALE = Math.min((MAP_W - 24) / X_SPAN, (MAP_H - 24) / Y_SPAN);
  const PAD_X = (MAP_W - X_SPAN * SCALE) / 2;
  const PAD_Y = (MAP_H - Y_SPAN * SCALE) / 2;

  function project(lon, lat) {
    const x = PAD_X + (lon - LON_MIN) * COS_MID * SCALE;
    const y = PAD_Y + (LAT_MAX - lat) * SCALE;
    return [x, y];
  }

  function toPath(coords, close = true) {
    if (!coords || !coords.length) return "";
    return (
      coords
        .map((c, i) => {
          const [x, y] = project(c[0], c[1]);
          return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
        })
        .join(" ") + (close ? " Z" : "")
    );
  }

  // Approximate accurate [lon, lat] outlines of Pakistan & provinces
  const PAKISTAN_BORDER = [
    [61.62, 25.18], [62.35, 25.12], [63.48, 25.25], [64.62, 25.22], [65.58, 25.38],
    [66.42, 25.42], [66.68, 24.90], [67.02, 24.80], [67.42, 24.18], [67.95, 23.76],
    [68.42, 23.78], [69.08, 24.14], [70.20, 24.30], [70.95, 24.34], [71.10, 24.78],
    [70.82, 25.60], [70.30, 26.40], [69.65, 26.96], [69.52, 27.35], [70.18, 27.95],
    [70.72, 28.02], [71.30, 28.24], [72.05, 28.72], [72.90, 29.20], [73.48, 29.88],
    [73.96, 30.52], [74.42, 31.12], [74.56, 31.64], [74.88, 32.02], [74.52, 32.56],
    [74.08, 32.82], [73.76, 33.42], [74.16, 33.85], [74.42, 34.48], [75.15, 34.58],
    [75.88, 34.62], [76.50, 34.58], [77.08, 34.86], [77.62, 35.42], [77.12, 35.82],
    [76.42, 36.12], [75.66, 36.70], [74.88, 37.05], [74.12, 36.96], [73.32, 36.88],
    [72.42, 36.82], [71.75, 36.90], [71.22, 36.02], [71.45, 35.34], [71.06, 34.55],
    [70.82, 34.04], [70.18, 33.92], [69.85, 33.50], [70.15, 33.04], [69.52, 32.72],
    [69.34, 32.02], [69.20, 31.42], [68.42, 31.26], [67.68, 31.46], [66.85, 31.26],
    [66.22, 30.82], [66.15, 29.88], [64.96, 29.52], [63.52, 29.46], [62.20, 29.58],
    [60.88, 29.84], [61.22, 28.60], [61.78, 27.60], [62.28, 26.86], [62.08, 25.92],
    [61.62, 25.18],
  ];

  const PROVINCE_POLYS = [
    {
      key: "Balochistan",
      cls: "balochistan",
      coords: [
        [61.62, 25.18], [62.35, 25.12], [63.48, 25.25], [64.62, 25.22], [65.58, 25.38],
        [66.42, 25.42], [66.68, 24.90], [67.00, 25.12], [67.18, 25.88], [67.35, 26.82],
        [67.50, 27.65], [68.05, 28.15], [68.90, 28.35], [69.38, 28.58], [69.55, 29.38],
        [69.92, 30.18], [70.20, 31.02], [70.06, 31.45], [69.34, 32.02], [69.20, 31.42],
        [68.42, 31.26], [67.68, 31.46], [66.85, 31.26], [66.22, 30.82], [66.15, 29.88],
        [64.96, 29.52], [63.52, 29.46], [62.20, 29.58], [60.88, 29.84], [61.22, 28.60],
        [61.78, 27.60], [62.28, 26.86], [62.08, 25.92],
      ],
    },
    {
      key: "Sindh",
      cls: "sindh",
      coords: [
        [66.68, 24.90], [67.02, 24.80], [67.42, 24.18], [67.95, 23.76], [68.42, 23.78],
        [69.08, 24.14], [70.20, 24.30], [70.95, 24.34], [71.10, 24.78], [70.82, 25.60],
        [70.30, 26.40], [69.65, 26.96], [69.52, 27.35], [69.92, 28.05], [69.95, 28.42],
        [69.38, 28.58], [68.90, 28.35], [68.05, 28.15], [67.50, 27.65], [67.35, 26.82],
        [67.18, 25.88], [67.00, 25.12],
      ],
    },
    {
      key: "Punjab",
      cls: "punjab",
      coords: [
        [69.38, 28.58], [69.95, 28.42], [70.18, 27.95], [70.72, 28.02], [71.30, 28.24],
        [72.05, 28.72], [72.90, 29.20], [73.48, 29.88], [73.96, 30.52], [74.42, 31.12],
        [74.56, 31.64], [74.88, 32.02], [74.52, 32.56], [74.08, 32.82], [73.68, 33.42],
        [73.32, 33.86], [72.72, 33.82], [72.22, 33.78], [71.75, 33.24], [71.50, 32.70],
        [71.15, 32.15], [70.82, 31.65], [70.40, 31.22], [70.06, 31.45], [70.20, 31.02],
        [69.92, 30.18], [69.55, 29.38],
      ],
    },
    {
      key: "KP",
      cls: "kp",
      coords: [
        [69.34, 32.02], [70.06, 31.45], [70.40, 31.22], [70.82, 31.65], [71.15, 32.15],
        [71.50, 32.70], [71.75, 33.24], [72.22, 33.78], [72.72, 33.82], [73.12, 34.25],
        [73.48, 34.86], [73.85, 35.15], [73.22, 35.58], [72.72, 35.88], [72.18, 36.22],
        [71.75, 36.90], [71.22, 36.02], [71.45, 35.34], [71.06, 34.55], [70.82, 34.04],
        [70.18, 33.92], [69.85, 33.50], [70.15, 33.04], [69.52, 32.72],
      ],
    },
    {
      key: "GB / AJK",
      cls: "north",
      coords: [
        [73.12, 34.25], [73.32, 33.86], [73.68, 33.42], [74.16, 33.85], [74.42, 34.48],
        [75.15, 34.58], [75.88, 34.62], [76.50, 34.58], [77.08, 34.86], [77.62, 35.42],
        [77.12, 35.82], [76.42, 36.12], [75.66, 36.70], [74.88, 37.05], [74.12, 36.96],
        [73.32, 36.88], [72.42, 36.82], [71.75, 36.90], [72.18, 36.22], [72.72, 35.88],
        [73.22, 35.58], [73.85, 35.15], [73.48, 34.86],
      ],
    },
  ];

  // Indus River + main Punjab tributaries
  const INDUS_RIVER = [
    [76.10, 34.88], [75.62, 35.30], [74.65, 35.72], [73.75, 35.52], [73.10, 34.95],
    [72.88, 34.35], [72.70, 34.09], [72.36, 33.76], [71.91, 33.47], [71.55, 32.96],
    [71.38, 32.43], [70.92, 31.83], [70.68, 30.70], [70.85, 30.06], [70.52, 28.81],
    [69.58, 28.43], [69.10, 27.95], [68.85, 27.69], [68.38, 27.52], [68.02, 27.02],
    [67.86, 26.43], [68.11, 26.02], [68.33, 25.38], [68.15, 24.75], [67.62, 24.08],
  ];
  const CHENAB_RIVER = [
    [74.50, 32.72], [73.85, 32.42], [73.02, 32.15], [72.35, 31.25], [71.48, 30.22], [70.52, 28.81],
  ];
  const SUTLEJ_RIVER = [
    [74.58, 31.10], [73.75, 30.40], [72.70, 29.85], [71.65, 29.38], [70.90, 29.18], [70.52, 28.81],
  ];

  const REF_CITIES = [
    { name: "Islamabad", lon: 73.05, lat: 33.68 },
    { name: "Peshawar", lon: 71.52, lat: 34.01 },
    { name: "Lahore", lon: 74.35, lat: 31.52 },
    { name: "Quetta", lon: 66.98, lat: 30.18 },
    { name: "Multan", lon: 71.52, lat: 30.15, hideNear: true },
    { name: "Gwadar", lon: 62.33, lat: 25.13 },
  ];

  const FOCUS_PRESETS = [
    { id: "all", label: "All Pakistan", x: 0, y: 0, w: MAP_W, h: MAP_H },
    { id: "kp_north", label: "KP & North", lon1: 70.0, lon2: 74.2, lat1: 31.2, lat2: 35.6 },
    { id: "punjab", label: "Punjab", lon1: 69.5, lon2: 74.8, lat1: 28.2, lat2: 34.2 },
    { id: "sindh", label: "Sindh", lon1: 66.4, lon2: 70.4, lat1: 24.2, lat2: 28.8 },
    { id: "balochistan", label: "Balochistan", lon1: 61.2, lon2: 69.8, lat1: 24.5, lat2: 31.4 },
    { id: "sukkur", label: "Sukkur / Upper Sindh", lon1: 67.3, lon2: 70.0, lat1: 26.0, lat2: 28.7 },
    { id: "karachi_hub", label: "Karachi & Hub", lon1: 66.55, lon2: 67.45, lat1: 24.65, lat2: 25.35 },
  ];

  function getPresetViewBox(presetId) {
    const p = FOCUS_PRESETS.find((f) => f.id === presetId) || FOCUS_PRESETS[0];
    if (typeof p.x === "number") return { x: p.x, y: p.y, w: p.w, h: p.h };
    const [x1, y1] = project(p.lon1, p.lat2);
    const [x2, y2] = project(p.lon2, p.lat1);
    const bw = Math.max(40, x2 - x1);
    const bh = Math.max(40, y2 - y1);
    const aspect = MAP_W / MAP_H;
    let w = bw;
    let h = bh;
    if (w / h > aspect) {
      h = w / aspect;
    } else {
      w = h * aspect;
    }
    const cx = (x1 + x2) / 2;
    const cy = (y1 + y2) / 2;
    return { x: cx - w / 2, y: cy - h / 2, w, h };
  }

  function colorForStation(st, colorBy) {
    if (colorBy === "budget_used_pct") {
      const v = Number(st.budget_used_pct || 0);
      if (v >= 85) return { fill: "#dc2626", stroke: "#991b1b", tag: `${v}%` };
      if (v >= 45) return { fill: "#d97706", stroke: "#92400e", tag: `${v}%` };
      return { fill: "#15803d", stroke: "#166534", tag: `${v}%` };
    }
    if (colorBy === "weak_proof_count") {
      const v = Number(st.weak_proof_count || 0) + Number(st.high_price_count || 0) + Number(st.repeated_bill_count || 0);
      if (v >= 2) return { fill: "#dc2626", stroke: "#991b1b", tag: `${v}` };
      if (v === 1) return { fill: "#d97706", stroke: "#92400e", tag: `${v}` };
      return { fill: "#15803d", stroke: "#166534", tag: "0" };
    }
    if (colorBy === "deviations_count") {
      const v = Number(st.deviations_count || 0);
      if (v >= 2) return { fill: "#dc2626", stroke: "#991b1b", tag: `${v}` };
      if (v === 1) return { fill: "#d97706", stroke: "#92400e", tag: `${v}` };
      return { fill: "#15803d", stroke: "#166534", tag: `${v}` };
    }
    if (colorBy === "shortage_count") {
      const v = Number(st.shortage_count || 0);
      if (v >= 1 || Number(st.max_shortage_pct || 0) > 1) return { fill: "#dc2626", stroke: "#991b1b", tag: `${st.max_shortage_pct || 0}%` };
      return { fill: "#15803d", stroke: "#166534", tag: "OK" };
    }
    if (colorBy === "report_status") {
      const r = st.latest_report_status || "none";
      if (r === "approved") return { fill: "#15803d", stroke: "#166534", tag: "APR" };
      if (r === "submitted") return { fill: "#0f766e", stroke: "#115e59", tag: "SUB" };
      if (r === "audit_flagged") return { fill: "#dc2626", stroke: "#991b1b", tag: "FLG" };
      if (r === "returned") return { fill: "#d97706", stroke: "#92400e", tag: "RET" };
      return { fill: "#64748b", stroke: "#334155", tag: "—" };
    }
    if (colorBy === "signal_quality") {
      const q = st.signal_quality || "good";
      if (q === "remote") return { fill: "#dc2626", stroke: "#991b1b", tag: "REM" };
      if (q === "weak") return { fill: "#d97706", stroke: "#92400e", tag: "WK" };
      return { fill: "#15803d", stroke: "#166534", tag: "GD" };
    }
    // Default: warning score
    const sc = Number(st.score || 0);
    if (sc >= 22) return { fill: "#dc2626", stroke: "#991b1b", tag: `${sc}` };
    if (sc >= 9) return { fill: "#d97706", stroke: "#92400e", tag: `${sc}` };
    return { fill: "#15803d", stroke: "#166534", tag: `${sc}` };
  }

  function legendForColorBy(colorBy) {
    if (colorBy === "budget_used_pct") {
      return [
        ["#dc2626", "≥85% budget used"],
        ["#d97706", "45–84% used"],
        ["#15803d", "<45% used"],
      ];
    }
    if (colorBy === "weak_proof_count") {
      return [
        ["#dc2626", "2+ proof/price flags"],
        ["#d97706", "1 flag"],
        ["#15803d", "0 flags"],
      ];
    }
    if (colorBy === "deviations_count") {
      return [
        ["#dc2626", "2+ deviations"],
        ["#d97706", "1 deviation"],
        ["#15803d", "On menu"],
      ];
    }
    if (colorBy === "shortage_count") {
      return [
        ["#dc2626", "Shortage (>1%)"],
        ["#15803d", "No shortage"],
      ];
    }
    if (colorBy === "report_status") {
      return [
        ["#15803d", "Approved"],
        ["#0f766e", "Submitted"],
        ["#d97706", "Returned"],
        ["#dc2626", "Audit flagged"],
        ["#64748b", "Not submitted"],
      ];
    }
    if (colorBy === "signal_quality") {
      return [
        ["#15803d", "Good (24h)"],
        ["#d97706", "Weak (72h)"],
        ["#dc2626", "Remote (120h)"],
      ];
    }
    return [
      ["#dc2626", "High warning (≥22)"],
      ["#d97706", "Medium (9–21)"],
      ["#15803d", "Low (<9)"],
    ];
  }

  function radiusForStation(st, sizeBy, zoomScale) {
    let base = 10.5;
    if (sizeBy === "uniform") base = 9.5;
    else if (sizeBy === "personnel_count") {
      base = 7.5 + Math.min(8, (Number(st.personnel_count || 30) - 24) * 0.26);
    } else if (sizeBy === "weekly_spend") {
      base = 7.5 + Math.min(9, Math.sqrt(Number(st.weekly_spend || 0)) * 0.045);
    } else {
      base = 8.2 + Math.min(8.5, Number(st.score || 0) * 0.24);
    }
    return Math.max(4, base * zoomScale);
  }

  // Spread overlapping markers in SVG space using deterministic force-free radial rings
  function layoutMarkers(stations, minDist) {
    const pts = stations.map((s) => {
      const [tx, ty] = project(s.lon, s.lat);
      return { s, tx, ty, x: tx, y: ty, displaced: false };
    });

    // Simple iterative repulsion around true anchors
    for (let iter = 0; iter < 18; iter++) {
      for (let i = 0; i < pts.length; i++) {
        for (let j = i + 1; j < pts.length; j++) {
          const dx = pts[j].x - pts[i].x;
          const dy = pts[j].y - pts[i].y;
          const d = Math.hypot(dx, dy);
          if (d < minDist) {
            const angle = d > 0.01 ? Math.atan2(dy, dx) : ((i + j) * 1.618) % (Math.PI * 2);
            const push = (minDist - d) * 0.52;
            const px = Math.cos(angle) * push;
            const py = Math.sin(angle) * push;
            pts[i].x -= px;
            pts[i].y -= py;
            pts[j].x += px;
            pts[j].y += py;
          }
        }
      }
      // Pull lightly back toward true coordinate
      for (const p of pts) {
        p.x += (p.tx - p.x) * 0.14;
        p.y += (p.ty - p.y) * 0.14;
      }
    }
    for (const p of pts) {
      p.displaced = Math.hypot(p.x - p.tx, p.y - p.ty) > minDist * 0.35;
    }
    return pts;
  }

  function renderPakistanMap(container, opts) {
    const {
      allStations = [],
      visibleIds = new Set(),
      selectedId = null,
      highlightProvince = "",
      colorBy = "score",
      sizeBy = "score",
      labelMode = "both",
      viewState = { x: 0, y: 0, w: MAP_W, h: MAP_H, preset: "all" },
      onSelect,
      onViewChange,
    } = opts;

    const zoomFactor = viewState.w / MAP_W; // smaller = more zoomed in
    const zoomScale = Math.max(0.26, Math.min(1.05, zoomFactor));
    const minDist = 24 * zoomScale;
    const markers = layoutMarkers(allStations, minDist);

    // Graticule lines every 2° lon/lat
    let grat = "";
    for (let lon = 62; lon <= 78; lon += 2) {
      const [x1, y1] = project(lon, LAT_MIN);
      const [x2, y2] = project(lon, LAT_MAX);
      grat += `<line class="pk-graticule" x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" />`;
    }
    for (let lat = 24; lat <= 36; lat += 2) {
      const [x1, y1] = project(LON_MIN, lat);
      const [x2, y2] = project(LON_MAX, lat);
      grat += `<line class="pk-graticule" x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" />`;
    }

    const provLabels = [
      { text: "BALOCHISTAN", lon: 65.2, lat: 28.1 },
      { text: "SINDH", lon: 69.2, lat: 25.9 },
      { text: "PUNJAB", lon: 72.5, lat: 30.8 },
      { text: "KP", lon: 71.1, lat: 33.8 },
      { text: "GB / AJK", lon: 74.6, lat: 35.8 },
    ];

    const [seaX, seaY] = project(64.4, 24.1);
    const fontScale = Math.max(0.24, Math.min(1.0, zoomFactor));

    const provSvg = PROVINCE_POLYS.map((p) => {
      const hl =
        highlightProvince &&
        (p.key.toLowerCase() === highlightProvince.toLowerCase() ||
          (highlightProvince === "KP" && p.key === "KP"));
      return `<path class="pk-prov ${p.cls}${hl ? " highlighted" : ""}" d="${toPath(p.coords)}" style="stroke-width:${(0.95 * fontScale).toFixed(2)}" />`;
    }).join("");

    const refCitySvg = REF_CITIES.map((c) => {
      const [cx, cy] = project(c.lon, c.lat);
      return `<circle class="pk-city-dot" cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${(2.1 * fontScale).toFixed(2)}" />
        <text class="pk-city-label" x="${(cx + 4 * fontScale).toFixed(1)}" y="${(cy + 3 * fontScale).toFixed(1)}" style="font-size:${(8.5 * fontScale).toFixed(2)}px">${esc(c.name)}</text>`;
    }).join("");

    const leaderSvg = markers
      .filter((m) => m.displaced && visibleIds.has(m.s.station_id))
      .map(
        (m) =>
          `<line class="pk-leader" x1="${m.tx.toFixed(1)}" y1="${m.ty.toFixed(1)}" x2="${m.x.toFixed(1)}" y2="${m.y.toFixed(1)}" style="stroke-width:${(0.95 * fontScale).toFixed(2)}" />` +
          `<circle class="pk-true-pin" cx="${m.tx.toFixed(1)}" cy="${m.ty.toFixed(1)}" r="${(2.0 * fontScale).toFixed(2)}" />`
      )
      .join("");

    // Draw dimmed markers first, then active/high-priority markers on top
    const orderedMarkers = [...markers].sort((a, b) => {
      const av = visibleIds.has(a.s.station_id) ? 1 : 0;
      const bv = visibleIds.has(b.s.station_id) ? 1 : 0;
      if (av !== bv) return av - bv;
      return Number(a.s.score || 0) - Number(b.s.score || 0);
    });

    const markerSvg = orderedMarkers
      .map((m) => {
        const s = m.s;
        const vis = visibleIds.has(s.station_id);
        const sel = selectedId === s.station_id;
        const col = colorForStation(s, colorBy);
        const r = radiusForStation(s, sizeBy, zoomScale);
        const haloR = r * 1.48;
        const showPulse = vis && colorBy === "score" && Number(s.score || 0) >= 22;
        const scoreFont = Math.max(2.6, Math.min(9.5, r * 0.92));
        const idFont = Math.max(2.4, Math.min(8.4, 8.2 * fontScale));
        const insideText = labelMode === "score" || labelMode === "both" ? col.tag : "";
        const belowText = labelMode === "id" || labelMode === "both" ? s.station_id : "";

        return `
          <g class="pk-marker${vis ? "" : " pk-marker-dim"}${sel ? " selected" : ""}" data-pk-sid="${esc(s.station_id)}" tabindex="0" role="button" aria-label="${esc(s.station_id)} ${esc(s.station_name)} score ${s.score}">
            ${showPulse ? `<circle class="pk-pulse" cx="${m.x.toFixed(1)}" cy="${m.y.toFixed(1)}" r="${r.toFixed(1)}" stroke="${col.fill}" style="stroke-width:${(1.8 * fontScale).toFixed(2)}" />` : ""}
            <circle class="pk-marker-halo" cx="${m.x.toFixed(1)}" cy="${m.y.toFixed(1)}" r="${haloR.toFixed(1)}" fill="${col.fill}" />
            <circle class="pk-marker-core" cx="${m.x.toFixed(1)}" cy="${m.y.toFixed(1)}" r="${r.toFixed(1)}" fill="${col.fill}" style="stroke-width:${((sel ? 2.4 : 1.7) * fontScale).toFixed(2)}" />
            ${insideText ? `<text class="pk-marker-score" x="${m.x.toFixed(1)}" y="${m.y.toFixed(1)}" style="font-size:${scoreFont.toFixed(2)}px">${esc(insideText)}</text>` : ""}
            ${belowText ? `<text class="pk-marker-label" x="${m.x.toFixed(1)}" y="${(m.y + r + idFont * 1.05).toFixed(1)}" style="font-size:${idFont.toFixed(2)}px">${esc(belowText)}</text>` : ""}
          </g>
        `;
      })
      .join("");

    container.innerHTML = `
      <svg class="pk-map-svg" viewBox="${viewState.x.toFixed(2)} ${viewState.y.toFixed(2)} ${viewState.w.toFixed(2)} ${viewState.h.toFixed(2)}" preserveAspectRatio="xMidYMid meet" aria-label="Interactive map of Pakistan showing all DES and MES station locations">
        ${grat}
        <path class="pk-country" d="${toPath(PAKISTAN_BORDER)}" style="stroke-width:${(2.1 * fontScale).toFixed(2)}" />
        ${provSvg}
        <path class="pk-river-sub" d="${toPath(CHENAB_RIVER, false)}" style="stroke-width:${(1.0 * fontScale).toFixed(2)}" />
        <path class="pk-river-sub" d="${toPath(SUTLEJ_RIVER, false)}" style="stroke-width:${(0.9 * fontScale).toFixed(2)}" />
        <path class="pk-river" d="${toPath(INDUS_RIVER, false)}" style="stroke-width:${(1.85 * fontScale).toFixed(2)}" />
        ${provLabels.map((pl) => {
          const [px, py] = project(pl.lon, pl.lat);
          return `<text class="pk-prov-label" x="${px.toFixed(1)}" y="${py.toFixed(1)}" text-anchor="middle" style="font-size:${(10.5 * fontScale).toFixed(2)}px">${pl.text}</text>`;
        }).join("")}
        <text class="pk-sea-label" x="${seaX.toFixed(1)}" y="${seaY.toFixed(1)}" text-anchor="middle" style="font-size:${(11 * fontScale).toFixed(2)}px">ARABIAN SEA</text>
        ${refCitySvg}
        ${leaderSvg}
        ${markerSvg}
      </svg>
      <div class="pk-tooltip hidden" id="pk-map-tip"></div>
    `;

    const svg = container.querySelector("svg");
    const tip = container.querySelector("#pk-map-tip");
    const byId = new Map(allStations.map((s) => [s.station_id, s]));

    // Hover tooltip + click handler
    container.querySelectorAll("[data-pk-sid]").forEach((el) => {
      const sid = el.getAttribute("data-pk-sid");
      const st = byId.get(sid);
      if (!st) return;

      const showTip = (ev) => {
        const rect = container.getBoundingClientRect();
        const topReason = (st.top_reasons && st.top_reasons[0]) ? `${st.top_reasons[0].reason} (+${st.top_reasons[0].points})` : "No active warning flags";
        const repBadge = st.latest_report_status && st.latest_report_status !== "none"
          ? st.latest_report_status.replace(/_/g, " ")
          : "Not submitted";
        tip.innerHTML = `
          <div class="pk-tooltip-title">${esc(st.station_id)} · ${esc(st.short_name)}</div>
          <div style="color:#cbd5e1;font-size:11.5px;">${esc(st.city)}, ${esc(st.province)} · ${esc(st.station_type)} · ${esc(st.signal_quality)} signal</div>
          <div class="pk-tooltip-grid">
            <div>Score: <strong>${st.score}</strong> (${esc(st.level)})</div>
            <div>Staff: <strong>${st.personnel_count}</strong></div>
            <div>Week spend: <strong>${fmtRs(st.weekly_spend || 0)}</strong></div>
            <div>Budget used: <strong>${st.budget_used_pct || 0}%</strong></div>
            <div>Meals logged: <strong>${st.meals_logged || 0}</strong></div>
            <div>Weak proofs: <strong>${st.weak_proof_count || 0}</strong></div>
            <div>Shortages: <strong>${st.shortage_count || 0}</strong></div>
            <div>Report: <strong style="text-transform:capitalize;">${esc(repBadge)}</strong></div>
          </div>
          <div class="pk-tooltip-reason">▸ ${esc(topReason)}</div>
          <div style="color:#94a3b8;font-size:10.5px;margin-top:4px;">Click circle for full score &amp; weekly report</div>
        `;
        tip.classList.remove("hidden");
        const mx = ev.clientX - rect.left;
        const my = ev.clientY - rect.top;
        const left = mx + 14 + 260 > rect.width ? Math.max(8, mx - 266) : mx + 14;
        const top = my + 14 + 190 > rect.height ? Math.max(8, my - 190) : my + 14;
        tip.style.left = `${left}px`;
        tip.style.top = `${top}px`;
      };

      el.addEventListener("mousemove", showTip);
      el.addEventListener("mouseenter", showTip);
      el.addEventListener("mouseleave", () => tip.classList.add("hidden"));
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        if (typeof onSelect === "function") onSelect(sid);
      });
      el.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          if (typeof onSelect === "function") onSelect(sid);
        }
      });
    });

    // Pan by drag
    let dragStart = null;
    container.onpointerdown = (ev) => {
      if (ev.target.closest("[data-pk-sid]")) return;
      dragStart = { clientX: ev.clientX, clientY: ev.clientY, vx: viewState.x, vy: viewState.y };
      container.classList.add("dragging");
      try { container.setPointerCapture(ev.pointerId); } catch (_) {}
    };
    container.onpointermove = (ev) => {
      if (!dragStart) return;
      const rect = svg.getBoundingClientRect();
      const dx = ((ev.clientX - dragStart.clientX) / Math.max(1, rect.width)) * viewState.w;
      const dy = ((ev.clientY - dragStart.clientY) / Math.max(1, rect.height)) * viewState.h;
      const nx = Math.max(-MAP_W * 0.4, Math.min(MAP_W * 1.15 - viewState.w, dragStart.vx - dx));
      const ny = Math.max(-MAP_H * 0.4, Math.min(MAP_H * 1.15 - viewState.h, dragStart.vy - dy));
      viewState.x = nx;
      viewState.y = ny;
      svg.setAttribute("viewBox", `${nx.toFixed(2)} ${ny.toFixed(2)} ${viewState.w.toFixed(2)} ${viewState.h.toFixed(2)}`);
    };
    const endDrag = () => {
      if (!dragStart) return;
      dragStart = null;
      container.classList.remove("dragging");
      if (typeof onViewChange === "function") onViewChange({ ...viewState });
    };
    container.onpointerup = endDrag;
    container.onpointercancel = endDrag;

    // Mouse wheel zoom centered on cursor
    container.onwheel = (ev) => {
      ev.preventDefault();
      const factor = ev.deltaY > 0 ? 1.2 : 1 / 1.2;
      const nw = Math.max(38, Math.min(MAP_W * 1.25, viewState.w * factor));
      const nh = (nw / MAP_W) * MAP_H;
      const rect = svg.getBoundingClientRect();
      const rx = (ev.clientX - rect.left) / Math.max(1, rect.width);
      const ry = (ev.clientY - rect.top) / Math.max(1, rect.height);
      const next = {
        x: viewState.x + (viewState.w - nw) * rx,
        y: viewState.y + (viewState.h - nh) * ry,
        w: nw,
        h: nh,
        preset: "custom",
      };
      if (typeof onViewChange === "function") onViewChange(next, true);
    };
  }

  window.MMASMap = {
    MAP_W,
    MAP_H,
    FOCUS_PRESETS,
    getPresetViewBox,
    legendForColorBy,
    colorForStation,
    renderPakistanMap,
  };
})();
