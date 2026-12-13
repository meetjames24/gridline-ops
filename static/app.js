(() => {
  const SVG_NS = "http://www.w3.org/2000/svg";
  const GRID_COLS = ["A", "B", "C", "D", "E", "F", "G", "H"];

  const zuluClock = document.getElementById("zuluClock");
  const statusDot = document.getElementById("statusDot");
  const statusText = document.getElementById("statusText");
  const providerSelect = document.getElementById("providerSelect");
  const modelSelect = document.getElementById("modelSelect");
  const exportBtn = document.getElementById("exportBtn");
  const clearBtn = document.getElementById("clearBtn");

  const missionSelect = document.getElementById("missionSelect");
  const priorityBadge = document.getElementById("priorityBadge");
  const windowBadge = document.getElementById("windowBadge");
  const sectorLabel = document.getElementById("sectorLabel");
  const cursorGrid = document.getElementById("cursorGrid");
  const dropHint = document.getElementById("dropHint");

  const mapStage = document.getElementById("mapStage");
  const opsMap = document.getElementById("opsMap");
  const layerTerrain = document.getElementById("layerTerrain");
  const layerGrid = document.getElementById("layerGrid");
  const layerHazards = document.getElementById("layerHazards");
  const layerRoutes = document.getElementById("layerRoutes");
  const layerMarkers = document.getElementById("layerMarkers");
  const layerSelection = document.getElementById("layerSelection");
  const resetMapBtn = document.getElementById("resetMapBtn");

  const inspCallsign = document.getElementById("inspCallsign");
  const inspGrid = document.getElementById("inspGrid");
  const inspSub = document.getElementById("inspSub");
  const inspDetail = document.getElementById("inspDetail");
  const inspActions = document.getElementById("inspActions");
  const inspQueryBtn = document.getElementById("inspQueryBtn");
  const inspRemoveBtn = document.getElementById("inspRemoveBtn");

  const rosterCount = document.getElementById("rosterCount");
  const rosterList = document.getElementById("rosterList");

  const bannerTitle = document.getElementById("bannerTitle");
  const bannerBrief = document.getElementById("bannerBrief");
  const runFastDemoBtn = document.getElementById("runFastDemoBtn");
  const runDeepDemoBtn = document.getElementById("runDeepDemoBtn");
  const runChatDemoBtn = document.getElementById("runChatDemoBtn");

  const chatLog = document.getElementById("chatLog");
  const emptyState = document.getElementById("emptyState");
  const modeChatBtn = document.getElementById("modeChatBtn");
  const modeFastTreeBtn = document.getElementById("modeFastTreeBtn");
  const modeTreeBtn = document.getElementById("modeTreeBtn");
  const noThinkToggle = document.getElementById("noThinkToggle");
  const attachMapToggle = document.getElementById("attachMapToggle");
  const optionsWrap = document.getElementById("optionsWrap");
  const optionsSelect = document.getElementById("optionsSelect");
  const contextInput = document.getElementById("contextInput");
  const promptInput = document.getElementById("promptInput");
  const sendBtn = document.getElementById("sendBtn");

  let missions = [];
  let activeMission = null;
  let customMarkers = [];
  let customHazards = [];
  let customSeq = 1;
  let selectedId = null;
  let dropMode = null;

  const layersVisible = {
    routes: true,
    hazards: true,
    grid: true,
    labels: true,
  };

  let currentMode = "chat";
  let history = [];
  let busy = false;
  let providerMap = {};

  function getClockSuffix() {
    const prov = providerSelect ? (providerSelect.value || "local") : "local";
    if (prov === "claude") return "CLAUDE CLI ENGINE";
    if (prov === "gemini") return "GEMINI CLI ENGINE";
    return "OFFLINE PUBLIC SAFETY & FIELD CARE ENGINE";
  }

  function updateClock() {
    const now = new Date();
    const hh = String(now.getUTCHours()).padStart(2, "0");
    const mm = String(now.getUTCMinutes()).padStart(2, "0");
    const ss = String(now.getUTCSeconds()).padStart(2, "0");
    zuluClock.textContent = `UTC ${hh}:${mm}:${ss}Z \u2022 ${getClockSuffix()}`;
  }
  setInterval(updateClock, 1000);
  updateClock();

  function coordsToGrid(x, y) {
    const col = Math.max(0, Math.min(7, Math.floor(x / (720 / 8))));
    const row = Math.max(0, Math.min(5, Math.floor(y / (460 / 6))));
    return `${GRID_COLS[col]}${row + 1}`;
  }

  function svgEl(tag, attrs = {}, text = null) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      el.setAttribute(k, String(v));
    }
    if (text !== null) el.textContent = text;
    return el;
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function allCallsigns() {
    if (!activeMission) return [];
    const ids = new Set();
    for (const m of [...activeMission.markers, ...customMarkers]) {
      ids.add(m.callsign);
    }
    for (const h of [...activeMission.hazards, ...customHazards]) {
      ids.add(h.label);
    }
    return [...ids].sort((a, b) => b.length - a.length);
  }

  function linkCallsignsInHtml(html) {
    const tokens = allCallsigns();
    if (!tokens.length) return html;
    const escapedTokens = tokens.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    const rx = new RegExp(`\\b(${escapedTokens.join("|")})\\b`, "g");
    return html
      .split(/(<[^>]+>)/g)
      .map((part) => {
        if (part.startsWith("<")) return part;
        return part.replace(
          rx,
          '<button type="button" class="callsign-link" data-callsign="$1">$1</button>'
        );
      })
      .join("");
  }

  function formatInline(escaped) {
    const formatted = escaped
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\*([^*]+)\*/g, "<em>$1</em>");
    return linkCallsignsInHtml(formatted);
  }

  function renderMarkdown(raw) {
    const text = String(raw || "").replace(/\r\n/g, "\n");
    const lines = text.split("\n");
    const out = [];
    let i = 0;

    while (i < lines.length) {
      const line = lines[i];

      if (line.trim().startsWith("```")) {
        const codeLines = [];
        i++;
        while (i < lines.length && !lines[i].trim().startsWith("```")) {
          codeLines.push(escapeHtml(lines[i]));
          i++;
        }
        i++;
        out.push("<pre><code>" + codeLines.join("\n") + "</code></pre>");
        continue;
      }

      const headingMatch = line.match(/^(#{1,4})\s+(.*)$/);
      if (headingMatch) {
        const lvl = headingMatch[1].length;
        out.push(`<h${lvl}>${formatInline(escapeHtml(headingMatch[2]))}</h${lvl}>`);
        i++;
        continue;
      }

      if (
        line.includes("|") &&
        i + 1 < lines.length &&
        /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[i + 1])
      ) {
        const parseRow = (r) =>
          r.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => formatInline(escapeHtml(c.trim())));
        const headers = parseRow(line);
        i += 2;
        let html = "<table><thead><tr>" + headers.map((h) => `<th>${h}</th>`).join("") + "</tr></thead><tbody>";
        while (i < lines.length && lines[i].includes("|") && lines[i].trim() !== "") {
          const cells = parseRow(lines[i]);
          html += "<tr>" + cells.map((c) => `<td>${c}</td>`).join("") + "</tr>";
          i++;
        }
        html += "</tbody></table>";
        out.push(html);
        continue;
      }

      if (/^\s*[-*]\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
          const rawItem = lines[i].replace(/^\s*[-*]\s+/, "");
          const isBranch = /^\s*(?:\*\*)?IF\b/i.test(rawItem) && rawItem.includes("->");
          items.push(
            `<li${isBranch ? ' class="branch-line"' : ""}>${formatInline(escapeHtml(rawItem))}</li>`
          );
          i++;
        }
        out.push("<ul>" + items.join("") + "</ul>");
        continue;
      }

      if (/^\s*\d+[.)]\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*\d+[.)]\s+/.test(lines[i])) {
          items.push("<li>" + formatInline(escapeHtml(lines[i].replace(/^\s*\d+[.)]\s+/, ""))) + "</li>");
          i++;
        }
        out.push("<ol>" + items.join("") + "</ol>");
        continue;
      }

      if (/^\s*IF\b.*->/.test(line)) {
        out.push(`<div class="branch-line">${formatInline(escapeHtml(line))}</div>`);
        i++;
        continue;
      }

      if (line.trim() === "") {
        i++;
        continue;
      }

      const para = [];
      while (
        i < lines.length &&
        lines[i].trim() !== "" &&
        !/^(#{1,4})\s+/.test(lines[i]) &&
        !/^\s*[-*]\s+/.test(lines[i]) &&
        !/^\s*\d+[.)]\s+/.test(lines[i]) &&
        !lines[i].trim().startsWith("```")
      ) {
        para.push(formatInline(escapeHtml(lines[i])));
        i++;
      }
      out.push("<p>" + para.join("<br />") + "</p>");
    }

    return out.join("\n");
  }

  function getCombinedMarkers() {
    if (!activeMission) return [];
    return [...activeMission.markers, ...customMarkers];
  }

  function getCombinedHazards() {
    if (!activeMission) return [];
    return [...activeMission.hazards, ...customHazards];
  }

  function renderGridLayer() {
    layerGrid.innerHTML = "";
    layerGrid.style.display = layersVisible.grid ? "block" : "none";
    if (!layersVisible.grid) return;

    const colW = 720 / 8;
    const rowH = 460 / 6;

    for (let c = 1; c < 8; c++) {
      layerGrid.appendChild(svgEl("line", {
        x1: c * colW, y1: 0, x2: c * colW, y2: 460,
        stroke: "#162131", "stroke-width": 1,
      }));
    }
    for (let r = 1; r < 6; r++) {
      layerGrid.appendChild(svgEl("line", {
        x1: 0, y1: r * rowH, x2: 720, y2: r * rowH,
        stroke: "#162131", "stroke-width": 1,
      }));
    }
    for (let c = 0; c < 8; c++) {
      layerGrid.appendChild(svgEl("text", {
        x: c * colW + 8, y: 452,
        fill: "#475569", "font-size": 10, "font-family": "ui-monospace, monospace",
      }, GRID_COLS[c]));
    }
    for (let r = 0; r < 6; r++) {
      layerGrid.appendChild(svgEl("text", {
        x: 6, y: r * rowH + 16,
        fill: "#475569", "font-size": 10, "font-family": "ui-monospace, monospace",
      }, String(r + 1)));
    }
  }

  function renderTerrainLayer() {
    layerTerrain.innerHTML = "";
    if (!activeMission) return;
    for (const item of activeMission.terrain || []) {
      if (item.kind === "water") {
        layerTerrain.appendChild(svgEl("path", {
          d: item.d, fill: "#0a1626", stroke: "#1b3654", "stroke-width": 1.4,
        }));
      } else if (item.kind === "ridge") {
        layerTerrain.appendChild(svgEl("path", {
          d: item.d, fill: "none", stroke: "#233247", "stroke-width": 1.5, "stroke-dasharray": "6 4",
        }));
      } else if (item.kind === "compound") {
        layerTerrain.appendChild(svgEl("path", {
          d: item.d, fill: "rgba(18, 27, 40, 0.6)", stroke: "#2d4059", "stroke-width": 1.8,
        }));
      } else {
        layerTerrain.appendChild(svgEl("path", {
          d: item.d, fill: "none", stroke: "#1f2b3d", "stroke-width": 3, "stroke-linecap": "round",
        }));
      }
      if (item.label && layersVisible.labels) {
        layerTerrain.appendChild(svgEl("text", {
          x: item.lx || 40, y: item.ly || 40,
          fill: "#3b516e", "font-size": 10, "font-family": "ui-monospace, monospace", "letter-spacing": "0.14em",
        }, item.label));
      }
    }
  }

  function renderHazardsLayer() {
    layerHazards.innerHTML = "";
    layerHazards.style.display = layersVisible.hazards ? "block" : "none";
    if (!layersVisible.hazards) return;

    for (const h of getCombinedHazards()) {
      const g = svgEl("g", { class: "map-entity", "data-id": h.id });
      g.appendChild(svgEl("circle", {
        cx: h.x, cy: h.y, r: h.r,
        fill: "url(#hazardHatch)", stroke: "#f43f5e", "stroke-width": 1.4, "stroke-dasharray": "5 4", opacity: 0.9,
      }));
      g.appendChild(svgEl("circle", {
        cx: h.x, cy: h.y, r: 4, fill: "#f43f5e",
      }));
      if (layersVisible.labels) {
        g.appendChild(svgEl("text", {
          x: h.x, y: h.y - h.r + 14,
          "text-anchor": "middle", fill: "#fda4af", "font-size": 9.5, "font-weight": 700,
          "font-family": "ui-monospace, monospace",
        }, h.label));
      }
      g.addEventListener("click", (e) => {
        e.stopPropagation();
        selectEntity(h.id);
      });
      layerHazards.appendChild(g);
    }
  }

  function renderRoutesLayer() {
    layerRoutes.innerHTML = "";
    layerRoutes.style.display = layersVisible.routes ? "block" : "none";
    if (!layersVisible.routes || !activeMission) return;

    for (const r of activeMission.routes || []) {
      const pts = r.points.map((p) => `${p[0]},${p[1]}`).join(" ");
      const isPrimary = r.kind === "primary";
      layerRoutes.appendChild(svgEl("polyline", {
        points: pts,
        fill: "none",
        stroke: isPrimary ? "#38bdf8" : "#f59e0b",
        "stroke-width": isPrimary ? 2.4 : 1.8,
        "stroke-opacity": isPrimary ? 0.55 : 0.7,
        "stroke-dasharray": isPrimary ? "none" : "6 4",
        "marker-end": isPrimary ? "url(#arrowPrimary)" : "url(#arrowFallback)",
      }));
      if (isPrimary) {
        layerRoutes.appendChild(svgEl("polyline", {
          points: pts,
          fill: "none",
          stroke: "#bae6fd",
          "stroke-width": 1.6,
          "stroke-opacity": 0.75,
          class: "route-flow",
        }));
      }
    }
  }

  function drawLabelPill(group, x, y, text, strokeColor) {
    const labelY = y - 16 < 20 ? y + 23 : y - 15;
    const width = Math.max(46, text.length * 6.5 + 10);
    group.appendChild(svgEl("rect", {
      x: x - width / 2, y: labelY - 10, width, height: 14, rx: 3,
      fill: "rgba(7, 10, 15, 0.88)", stroke: strokeColor, "stroke-width": 0.8,
    }));
    group.appendChild(svgEl("text", {
      x, y: labelY, "text-anchor": "middle", fill: "#f8fafc",
      "font-size": 9.5, "font-weight": 700, "font-family": "ui-monospace, monospace",
    }, text));
  }

  function renderMarkersLayer() {
    layerMarkers.innerHTML = "";
    for (const m of getCombinedMarkers()) {
      const g = svgEl("g", { class: "map-entity", "data-id": m.id });
      const x = m.x;
      const y = m.y;

      if (m.kind === "unit") {
        g.appendChild(svgEl("circle", {
          cx: x, cy: y, r: 12, fill: "none", stroke: "#38bdf8", "stroke-width": 1.2, class: "pulse-ring",
        }));
        if (typeof m.heading === "number") {
          const rad = ((m.heading - 90) * Math.PI) / 180;
          g.appendChild(svgEl("line", {
            x1: x, y1: y, x2: x + Math.cos(rad) * 18, y2: y + Math.sin(rad) * 18,
            stroke: "#7dd3fc", "stroke-width": 1.6,
          }));
        }
        g.appendChild(svgEl("polygon", {
          points: `${x},${y - 8} ${x + 8},${y} ${x},${y + 8} ${x - 8},${y}`,
          fill: "#38bdf8", stroke: "#07111e", "stroke-width": 1.6,
        }));
        if (layersVisible.labels) drawLabelPill(g, x, y, m.callsign, "#38bdf8");
      } else if (m.kind === "station") {
        const hex = [0, 60, 120, 180, 240, 300]
          .map((deg) => {
            const rad = (deg * Math.PI) / 180;
            return `${x + Math.cos(rad) * 9},${y + Math.sin(rad) * 9}`;
          })
          .join(" ");
        g.appendChild(svgEl("polygon", {
          points: hex, fill: "rgba(16, 185, 129, 0.25)", stroke: "#10b981", "stroke-width": 2,
        }));
        g.appendChild(svgEl("circle", { cx: x, cy: y, r: 3, fill: "#10b981" }));
        if (layersVisible.labels) drawLabelPill(g, x, y, m.callsign, "#10b981");
      } else {
        g.appendChild(svgEl("polygon", {
          points: `${x},${y - 9} ${x + 8},${y + 6} ${x - 8},${y + 6}`,
          fill: "rgba(245, 158, 11, 0.28)", stroke: "#f59e0b", "stroke-width": 1.8,
        }));
        if (layersVisible.labels) drawLabelPill(g, x, y, m.callsign, "#f59e0b");
      }

      g.addEventListener("click", (e) => {
        e.stopPropagation();
        selectEntity(m.id);
      });
      layerMarkers.appendChild(g);
    }
  }

  function renderSelectionLayer() {
    layerSelection.innerHTML = "";
    if (!selectedId) return;
    const entity = findEntity(selectedId);
    if (!entity) return;
    const x = entity.x;
    const y = entity.y;
    const pad = entity.r ? Math.min(entity.r + 6, 36) : 17;
    const corners = [
      `M ${x - pad},${y - pad + 7} L ${x - pad},${y - pad} L ${x - pad + 7},${y - pad}`,
      `M ${x + pad - 7},${y - pad} L ${x + pad},${y - pad} L ${x + pad},${y - pad + 7}`,
      `M ${x - pad},${y + pad - 7} L ${x - pad},${y + pad} L ${x - pad + 7},${y + pad}`,
      `M ${x + pad - 7},${y + pad} L ${x + pad},${y + pad} L ${x + pad},${y + pad - 7}`,
    ];
    for (const d of corners) {
      layerSelection.appendChild(svgEl("path", {
        d, fill: "none", stroke: "#f8fafc", "stroke-width": 1.8,
      }));
    }
  }

  function findEntity(idOrCallsign) {
    const markers = getCombinedMarkers();
    const hazards = getCombinedHazards();
    return (
      markers.find((m) => m.id === idOrCallsign || m.callsign === idOrCallsign) ||
      hazards.find((h) => h.id === idOrCallsign || h.label === idOrCallsign) ||
      null
    );
  }

  function renderInspector() {
    const entity = selectedId ? findEntity(selectedId) : null;
    if (!entity) {
      inspCallsign.textContent = "SELECT A UNIT";
      inspGrid.textContent = "--";
      inspSub.textContent = "Click any field unit, station, or hazard zone on the map or roster.";
      inspDetail.textContent = "";
      inspActions.style.display = "none";
      return;
    }

    const label = entity.callsign || entity.label;
    const grid = coordsToGrid(entity.x, entity.y);
    inspCallsign.textContent = label;
    inspGrid.textContent = `GRID ${grid}`;
    inspSub.textContent = entity.role ? `${entity.role} \u2022 ${entity.status || "ACTIVE"}` : "ACTIVE HAZARD ZONE";
    inspDetail.textContent = entity.detail || "";
    inspActions.style.display = "flex";
    inspRemoveBtn.style.display = entity.custom ? "inline-block" : "none";
  }

  function renderRoster() {
    rosterList.innerHTML = "";
    const markers = getCombinedMarkers();
    const hazards = getCombinedHazards();
    rosterCount.textContent = `${markers.length} UNITS/STATIONS \u2022 ${hazards.length} HAZARDS`;

    const allItems = [
      ...markers.map((m) => ({
        id: m.id,
        title: m.callsign,
        kind: m.kind,
        status: m.status || m.role,
        grid: coordsToGrid(m.x, m.y),
      })),
      ...hazards.map((h) => ({
        id: h.id,
        title: h.label,
        kind: "hazard",
        status: "HAZARD ZONE",
        grid: coordsToGrid(h.x, h.y),
      })),
    ];

    for (const item of allItems) {
      const row = document.createElement("div");
      row.className = "roster-item" + (item.id === selectedId ? " selected" : "");
      row.innerHTML = `
        <div class="roster-left">
          <span class="kind-dot ${escapeHtml(item.kind)}"></span>
          <span class="roster-callsign">${escapeHtml(item.title)}</span>
          <span class="roster-status">${escapeHtml(item.status)}</span>
        </div>
        <span class="roster-grid">${escapeHtml(item.grid)}</span>
      `;
      row.addEventListener("click", () => selectEntity(item.id));
      rosterList.appendChild(row);
    }
  }

  function renderMap() {
    renderTerrainLayer();
    renderGridLayer();
    renderHazardsLayer();
    renderRoutesLayer();
    renderMarkersLayer();
    renderSelectionLayer();
    renderInspector();
    renderRoster();
  }

  function selectEntity(idOrCallsign) {
    const found = findEntity(idOrCallsign);
    selectedId = found ? found.id : null;
    renderSelectionLayer();
    renderInspector();
    renderRoster();
  }

  function selectMission(missionId) {
    activeMission = missions.find((m) => m.id === missionId) || missions[0];
    if (!activeMission) return;
    customMarkers = [];
    customHazards = [];
    selectedId = activeMission.markers[0]?.id || null;

    priorityBadge.textContent = activeMission.priority_level;
    priorityBadge.className = "badge priority " + activeMission.priority_level.toLowerCase().replace(/\s+/g, "-");
    windowBadge.textContent = activeMission.window;
    sectorLabel.textContent = activeMission.sector;
    bannerTitle.textContent = `${activeMission.code} — ${activeMission.title}`;
    bannerBrief.textContent = activeMission.brief;
    contextInput.value = activeMission.default_context || "";
    renderMap();
  }

  function buildMapState() {
    if (!activeMission || !attachMapToggle.checked) return null;
    return {
      mission_id: activeMission.id,
      code: activeMission.code,
      sector: activeMission.sector,
      priority_level: activeMission.priority_level,
      window: activeMission.window,
      selected_id: selectedId,
      routes: activeMission.routes,
      markers: getCombinedMarkers().map((m) => ({
        ...m,
        grid: coordsToGrid(m.x, m.y),
      })),
      hazards: getCombinedHazards().map((h) => ({
        ...h,
        grid: coordsToGrid(h.x, h.y),
      })),
    };
  }

  function setMode(mode) {
    currentMode = mode;
    modeChatBtn.classList.toggle("active", mode === "chat");
    modeFastTreeBtn.classList.toggle("active", mode === "two_pass");
    modeTreeBtn.classList.toggle("active", mode === "three_pass");
    optionsWrap.style.display = (mode === "two_pass" || mode === "three_pass") ? "inline-flex" : "none";
  }

  modeChatBtn.addEventListener("click", () => setMode("chat"));
  modeFastTreeBtn.addEventListener("click", () => setMode("two_pass"));
  modeTreeBtn.addEventListener("click", () => setMode("three_pass"));

  function setDropMode(kind) {
    dropMode = dropMode === kind ? null : kind;
    mapStage.classList.toggle("drop-armed", Boolean(dropMode));
    for (const btn of document.querySelectorAll(".drop-btn")) {
      btn.classList.toggle("armed", btn.dataset.drop === dropMode);
    }
    dropHint.textContent = dropMode
      ? `ARMED: Click map to place custom ${dropMode.toUpperCase()} marker`
      : "Click unit to inspect \u2022 Drop tools place field waypoints";
  }

  for (const btn of document.querySelectorAll(".drop-btn")) {
    btn.addEventListener("click", () => setDropMode(btn.dataset.drop));
  }

  for (const btn of document.querySelectorAll("[data-layer]")) {
    btn.addEventListener("click", () => {
      const layer = btn.dataset.layer;
      layersVisible[layer] = !layersVisible[layer];
      btn.classList.toggle("active", layersVisible[layer]);
      renderMap();
    });
  }

  resetMapBtn.addEventListener("click", () => {
    customMarkers = [];
    customHazards = [];
    setDropMode(null);
    if (activeMission) selectedId = activeMission.markers[0]?.id || null;
    renderMap();
  });

  function clientToSvgCoords(evt) {
    const rect = opsMap.getBoundingClientRect();
    const x = Math.max(18, Math.min(702, ((evt.clientX - rect.left) / rect.width) * 720));
    const y = Math.max(18, Math.min(442, ((evt.clientY - rect.top) / rect.height) * 460));
    return { x: Math.round(x), y: Math.round(y) };
  }

  opsMap.addEventListener("mousemove", (evt) => {
    const { x, y } = clientToSvgCoords(evt);
    cursorGrid.textContent = `GRID ${coordsToGrid(x, y)} (${x},${y})`;
  });

  opsMap.addEventListener("click", (evt) => {
    if (!dropMode || !activeMission) return;
    const { x, y } = clientToSvgCoords(evt);
    const grid = coordsToGrid(x, y);
    const num = customSeq++;

    if (dropMode === "hazard") {
      const id = `HAZ-X${num}`;
      customHazards.push({
        id,
        label: `HAZARD-X${num}`,
        x,
        y,
        r: 48,
        custom: true,
        detail: `Dispatcher-marked hazard zone placed at Grid ${grid}.`,
      });
      selectedId = id;
    } else {
      const prefix = dropMode === "unit" ? "UNIT" : "CHK";
      const callsign = `${prefix}-X${num}`;
      customMarkers.push({
        id: callsign,
        kind: dropMode,
        callsign,
        role: dropMode === "unit" ? "Dispatcher-Assigned Field Unit" : "Dispatcher-Placed Checkpoint",
        status: `STAGED @ ${grid}`,
        x,
        y,
        custom: true,
        detail: `Custom ${dropMode} placed on dispatch map at Grid ${grid}.`,
      });
      selectedId = callsign;
    }
    setDropMode(null);
    renderMap();
  });

  inspRemoveBtn.addEventListener("click", () => {
    if (!selectedId) return;
    customMarkers = customMarkers.filter((m) => m.id !== selectedId);
    customHazards = customHazards.filter((h) => h.id !== selectedId);
    selectedId = activeMission?.markers[0]?.id || null;
    renderMap();
  });

  inspQueryBtn.addEventListener("click", () => {
    const entity = selectedId ? findEntity(selectedId) : null;
    if (!entity) return;
    const label = entity.callsign || entity.label;
    const grid = coordsToGrid(entity.x, entity.y);
    promptInput.value = `Assess ${label} at Grid ${grid}: what are its immediate safety constraints, recommended next route, and backup trigger?`;
    promptInput.focus();
  });

  function appendMessage(role, contentHtml, meta = {}) {
    if (emptyState) emptyState.style.display = "none";
    const card = document.createElement("div");
    card.className = "msg " + role;

    const roleBar = document.createElement("div");
    roleBar.className = "msg-role";
    roleBar.textContent = role === "user" ? "DISPATCH QUERY" : (meta.badge || "GRIDLINE ENGINE");
    card.appendChild(roleBar);

    const body = document.createElement("div");
    body.className = "msg-body";
    body.innerHTML = contentHtml;
    card.appendChild(body);

    if (meta.traceHtml) {
      const details = document.createElement("details");
      details.className = "trace-box";
      const summary = document.createElement("summary");
      summary.textContent = "Inspect Pass 1 Framing & Pass 2 Pre-Mortems";
      details.appendChild(summary);
      const traceDiv = document.createElement("div");
      traceDiv.className = "msg-body";
      traceDiv.innerHTML = meta.traceHtml;
      details.appendChild(traceDiv);
      card.appendChild(details);
    }

    if (meta.statsText) {
      const stats = document.createElement("div");
      stats.className = "stats-bar";
      stats.textContent = meta.statsText;
      card.appendChild(stats);
    }

    chatLog.appendChild(card);
    chatLog.scrollTop = chatLog.scrollHeight;
    return card;
  }

  function buildTraceHtml(data) {
    const parts = [];
    if (data.enumeration) {
      parts.push(`<h4>Pass 1 — Objective &amp; Framing</h4><p>${escapeHtml(data.enumeration.objective || "")}</p>`);
      if (Array.isArray(data.enumeration.options)) {
        parts.push("<ul>" + data.enumeration.options.map((o) =>
          `<li><strong>${escapeHtml(o.id)}: ${escapeHtml(o.name)}</strong> — ${escapeHtml(o.summary)}</li>`
        ).join("") + "</ul>");
      }
    }
    if (Array.isArray(data.premortems) && data.premortems.length > 0) {
      parts.push("<h4>Pass 2 — Structured Risk Pre-Mortems</h4>");
      for (const pm of data.premortems) {
        parts.push(`<h3>${escapeHtml(pm.option_id)}: ${escapeHtml(pm.option_name)}</h3>`);
        parts.push(renderMarkdown(pm.analysis_markdown || ""));
      }
    }
    return parts.join("\n");
  }

  async function sendPrompt(overrideText = null, overrideMode = null) {
    if (busy) return;
    const text = (overrideText !== null ? overrideText : promptInput.value).trim();
    if (!text) return;

    const mode = overrideMode || currentMode;
    if (overrideMode) setMode(overrideMode);
    const context = contextInput.value.trim();
    const provider = providerSelect.value || "local";
    const model = modelSelect.value || (provider === "local" ? "qwen3:8b" : "default");
    const noThink = noThinkToggle.checked;
    const options = parseInt(optionsSelect.value || "3", 10);
    const mapState = buildMapState();

    if (overrideText === null) promptInput.value = "";

    const mapTag = mapState ? `\n\n*Map Synced:* ${mapState.code} (${mapState.markers.length} units/stations, ${mapState.hazards.length} hazards)` : "";
    const userHtml = renderMarkdown((context ? `${text}\n\n*Constraints:* ${context}` : text) + mapTag);
    appendMessage("user", userHtml);

    const providerTag = provider === "claude" ? "CLAUDE" : (provider === "gemini" ? "GEMINI" : "LOCAL");
    const modeBadge = mode === "three_pass" ? "3-Pass Tree" : (mode === "two_pass" ? "2-Pass Tree" : "Dispatch Chat");
    const initialMsg = mode === "chat" ? "Streaming dispatch assessment..." : `Executing ${modeBadge}...`;
    busy = true;
    sendBtn.disabled = true;

    const loadingCard = appendMessage(
      "assistant",
      `<div class="stream-preview"></div><div class="loading-dots">${initialMsg}</div>`,
      { badge: `${providerTag} // ${model} // ${modeBadge}` }
    );
    const streamPreviewEl = loadingCard.querySelector(".stream-preview");
    const loadingEl = loadingCard.querySelector(".loading-dots");
    let lastRenderedLen = 0;

    try {
      const resp = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          mode,
          provider,
          message: text,
          history,
          context,
          options,
          model,
          no_think: noThink,
          map_state: mapState,
        }),
      });
      const startData = await resp.json();
      if (!resp.ok || !startData.job_id) {
        loadingCard.remove();
        appendMessage("assistant", `<p style="color:var(--crimson);">${escapeHtml(startData.error || "Request failed")}</p>`);
        return;
      }

      const jobId = startData.job_id;
      let data = null;
      while (true) {
        await new Promise((r) => setTimeout(r, 250));
        const pollResp = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`);
        const job = await pollResp.json();
        if (!pollResp.ok) {
          throw new Error(job.error || "Job status lookup failed");
        }
        if (job.partial_markdown && job.partial_markdown.length > lastRenderedLen && streamPreviewEl) {
          lastRenderedLen = job.partial_markdown.length;
          streamPreviewEl.innerHTML = renderMarkdown(job.partial_markdown);
          chatLog.scrollTop = chatLog.scrollHeight;
        }
        if (job.status_text && loadingEl) {
          loadingEl.textContent = job.status_text;
        }
        if (job.done) {
          if (job.error) {
            loadingCard.remove();
            appendMessage("assistant", `<p style="color:var(--crimson);">${escapeHtml(job.error)}</p>`);
            return;
          }
          data = job.result;
          break;
        }
      }

      loadingCard.remove();
      const traceHtml = (mode === "three_pass" || mode === "two_pass") ? buildTraceHtml(data) : "";
      appendMessage("assistant", renderMarkdown(data.markdown), {
        badge: `${providerTag} // ${model} // ${modeBadge}`,
        traceHtml,
        statsText: data.stats_text || "",
      });

      history.push({ role: "user", content: context ? `${text}\nConstraints: ${context}` : text });
      history.push({ role: "assistant", content: data.markdown });
      if (history.length > 20) history = history.slice(-20);

      if (mode === "three_pass" || mode === "two_pass") {
        exportBtn.disabled = false;
      }
    } catch (err) {
      loadingCard.remove();
      appendMessage("assistant", `<p style="color:var(--crimson);">Network error: ${escapeHtml(err.message)}</p>`);
    } finally {
      busy = false;
      sendBtn.disabled = false;
      promptInput.focus();
    }
  }

  chatLog.addEventListener("click", (evt) => {
    const btn = evt.target.closest(".callsign-link");
    if (btn && btn.dataset.callsign) {
      selectEntity(btn.dataset.callsign);
    }
  });

  runFastDemoBtn.addEventListener("click", () => {
    if (activeMission) sendPrompt(activeMission.default_prompt, "two_pass");
  });
  runDeepDemoBtn.addEventListener("click", () => {
    if (activeMission) sendPrompt(activeMission.default_prompt, "three_pass");
  });
  runChatDemoBtn.addEventListener("click", () => {
    if (activeMission) sendPrompt(activeMission.default_prompt, "chat");
  });

  sendBtn.addEventListener("click", () => sendPrompt());
  promptInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendPrompt();
    }
  });

  clearBtn.addEventListener("click", () => {
    history = [];
    chatLog.innerHTML = "";
    chatLog.appendChild(emptyState);
    emptyState.style.display = "block";
    exportBtn.disabled = true;
  });

  exportBtn.addEventListener("click", async () => {
    try {
      const resp = await fetch("/api/export", { method: "POST" });
      const data = await resp.json();
      if (resp.ok && data.ok) {
        exportBtn.textContent = "Exported!";
        setTimeout(() => { exportBtn.textContent = "Export JSONL"; }, 1800);
      } else {
        alert(data.error || "Export failed");
      }
    } catch (err) {
      alert("Export error: " + err.message);
    }
  });

  function applyProviderSelection(providerId) {
    const info = providerMap[providerId] || { available: false, models: ["default"], default_model: "default", error: "not configured" };
    modelSelect.innerHTML = "";
    const models = Array.isArray(info.models) && info.models.length ? info.models : [info.default_model || "default"];
    for (const m of models) {
      const opt = document.createElement("option");
      opt.value = m;
      opt.textContent = m;
      if (m === info.default_model) opt.selected = true;
      modelSelect.appendChild(opt);
    }

    const noThinkWrap = noThinkToggle.closest("label");
    if (noThinkWrap) {
      noThinkToggle.disabled = providerId !== "local";
      noThinkWrap.style.opacity = providerId === "local" ? "1" : "0.45";
    }

    updateProviderStatusPill(providerId, info);
    updateClock();
  }

  function updateProviderStatusPill(providerId, info) {
    const selectedModel = modelSelect.value || info.default_model || "default";
    if (info && info.available) {
      statusDot.className = "dot ok";
      if (providerId === "claude") {
        statusText.textContent = `CLAUDE CLI // ${selectedModel}`;
      } else if (providerId === "gemini") {
        statusText.textContent = `GEMINI CLI // ${selectedModel}`;
      } else {
        statusText.textContent = `LOCAL // ${selectedModel}`;
      }
    } else {
      statusDot.className = "dot err";
      if (providerId === "claude") {
        statusText.textContent = "CLAUDE CLI MISSING";
      } else if (providerId === "gemini") {
        statusText.textContent = "GEMINI CLI MISSING";
      } else {
        statusText.textContent = `DISCONNECTED (${(info && info.error) || "check backend"})`;
      }
    }
  }

  async function loadHealth() {
    try {
      const resp = await fetch("/api/health");
      const data = await resp.json();
      providerMap = data.providers || {
        local: {
          available: Boolean(data.ok),
          label: "Local LLM (Ollama / llama.cpp)",
          models: Array.isArray(data.models) && data.models.length ? data.models : [data.default_model],
          default_model: data.default_model,
          error: data.error || "",
        },
      };

      providerSelect.innerHTML = "";
      for (const pid of ["local", "claude", "gemini"]) {
        if (!providerMap[pid]) continue;
        const opt = document.createElement("option");
        opt.value = pid;
        opt.textContent = providerMap[pid].label || pid;
        if (pid === (data.default_provider || "local")) opt.selected = true;
        providerSelect.appendChild(opt);
      }

      applyProviderSelection(providerSelect.value || "local");
    } catch (_err) {
      statusDot.className = "dot err";
      statusText.textContent = "SERVER ERROR";
    }
  }

  providerSelect.addEventListener("change", () => {
    applyProviderSelection(providerSelect.value);
  });

  modelSelect.addEventListener("change", () => {
    const pid = providerSelect.value || "local";
    updateProviderStatusPill(pid, providerMap[pid]);
  });

  async function loadMissions() {
    const resp = await fetch("/api/missions");
    const data = await resp.json();
    missions = data.missions || [];
    missionSelect.innerHTML = "";
    for (const m of missions) {
      const opt = document.createElement("option");
      opt.value = m.id;
      opt.textContent = `${m.code} — ${m.title}`;
      missionSelect.appendChild(opt);
    }
    if (missions.length) {
      selectMission(missions[0].id);
    }
  }

  missionSelect.addEventListener("change", () => {
    selectMission(missionSelect.value);
  });

  loadHealth();
  loadMissions();
})();
