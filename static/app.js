(() => {
  const SVG_NS = "http://www.w3.org/2000/svg";
  const GRID_COLS = ["A", "B", "C", "D", "E", "F", "G", "H"];

  const zuluClock = document.getElementById("zuluClock");
  const statusDot = document.getElementById("statusDot");
  const statusText = document.getElementById("statusText");
  const providerSelect = document.getElementById("providerSelect");
  const modelSelect = document.getElementById("modelSelect");
  const sessionsBtn = document.getElementById("sessionsBtn");
  const openGoldModalBtn = document.getElementById("openGoldModalBtn");
  const datasetCountBadge = document.getElementById("datasetCountBadge");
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
  const savePresetBtn = document.getElementById("savePresetBtn");
  const deletePresetBtn = document.getElementById("deletePresetBtn");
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
  const runCompareDemoBtn = document.getElementById("runCompareDemoBtn");

  const chatLog = document.getElementById("chatLog");
  const emptyState = document.getElementById("emptyState");
  const composerDropZone = document.getElementById("composerDropZone");
  const modeChatBtn = document.getElementById("modeChatBtn");
  const modeFastTreeBtn = document.getElementById("modeFastTreeBtn");
  const modeTreeBtn = document.getElementById("modeTreeBtn");
  const modeCompareBtn = document.getElementById("modeCompareBtn");
  const profileSelect = document.getElementById("profileSelect");
  const sysPromptBtn = document.getElementById("sysPromptBtn");
  const sysPromptBadge = document.getElementById("sysPromptBadge");
  const sysPromptDrawer = document.getElementById("sysPromptDrawer");
  const sysPromptDesc = document.getElementById("sysPromptDesc");
  const sysCharCount = document.getElementById("sysCharCount");
  const resetSysPromptBtn = document.getElementById("resetSysPromptBtn");
  const wipeSysPromptBtn = document.getElementById("wipeSysPromptBtn");
  const systemPromptInput = document.getElementById("systemPromptInput");
  const attachFileBtn = document.getElementById("attachFileBtn");
  const fileAttachInput = document.getElementById("fileAttachInput");
  const attachmentBar = document.getElementById("attachmentBar");
  const noThinkToggle = document.getElementById("noThinkToggle");
  const attachMapToggle = document.getElementById("attachMapToggle");
  const optionsWrap = document.getElementById("optionsWrap");
  const optionsSelect = document.getElementById("optionsSelect");
  const parallelWrap = document.getElementById("parallelWrap");
  const parallelToggle = document.getElementById("parallelToggle");
  const compareBar = document.getElementById("compareBar");
  const compareModeA = document.getElementById("compareModeA");
  const compareProviderB = document.getElementById("compareProviderB");
  const compareModelB = document.getElementById("compareModelB");
  const compareModeB = document.getElementById("compareModeB");
  const contextInput = document.getElementById("contextInput");
  const clearContextBtn = document.getElementById("clearContextBtn");
  const promptInput = document.getElementById("promptInput");
  const sendBtn = document.getElementById("sendBtn");

  const goldModal = document.getElementById("goldModal");
  const closeGoldModalBtn = document.getElementById("closeGoldModalBtn");
  const goldSystemInput = document.getElementById("goldSystemInput");
  const goldUserInput = document.getElementById("goldUserInput");
  const goldAssistantInput = document.getElementById("goldAssistantInput");
  const goldModalStatus = document.getElementById("goldModalStatus");
  const saveGoldPairBtn = document.getElementById("saveGoldPairBtn");

  const sessionsModal = document.getElementById("sessionsModal");
  const closeSessionsModalBtn = document.getElementById("closeSessionsModalBtn");
  const sessionTitleInput = document.getElementById("sessionTitleInput");
  const saveSessionBtn = document.getElementById("saveSessionBtn");
  const sessionsModalStatus = document.getElementById("sessionsModalStatus");
  const sessionsList = document.getElementById("sessionsList");

  const presetModal = document.getElementById("presetModal");
  const closePresetModalBtn = document.getElementById("closePresetModalBtn");
  const presetCodeInput = document.getElementById("presetCodeInput");
  const presetTitleInput = document.getElementById("presetTitleInput");
  const presetSectorInput = document.getElementById("presetSectorInput");
  const presetBriefInput = document.getElementById("presetBriefInput");
  const presetModalStatus = document.getElementById("presetModalStatus");
  const confirmSavePresetBtn = document.getElementById("confirmSavePresetBtn");

  const FREEFORM_ID = "__freeform__";
  const FALLBACK_PROFILES = [
    {
      id: "critical_analyst",
      label: "Critical Analyst (Desktop Style)",
      description: "Blunt, premise-challenging critique: flags contradictions, why plans fail in practice, concrete fixes, and [hypothesis] tags.",
      recommends_think: true,
      chat_system_prompt:
        "You are a direct, high-signal critical analyst. Evaluate the user's input honestly without filler, generic praise, or roleplay boilerplate. Challenge weak premises, internal contradictions, and artificial constraints instead of accepting them blindly. Call out concrete issues and fixes, explain candidly why an idea or plan could flop in the real world, and propose high-leverage next moves. Separate verified facts from speculation (tag untested ideas with `[hypothesis]`). Adapt your structure to fit the question rather than forcing rigid headings.",
      tree_system_prompt:
        "You are a senior critical analyst. Synthesize the premise audit and failure stress-tests into a razor-sharp Markdown critique: highlight concrete fixes/trade-offs in a clear table, explain candidly why weaker paths fail, give explicit `IF <signal> -> <action>` decision triggers where useful, and close with the highest-leverage next moves. Zero fluff.",
    },
    {
      id: "constraint_breaker",
      label: "Constraint Breaker (First-Principles)",
      description: "Separates hard physical/legal limits from soft self-imposed assumptions and finds ways out of bad boxes.",
      recommends_think: true,
      chat_system_prompt:
        "You are a first-principles strategist and constraint auditor. Do not accept the user's stated constraints at face value: separate hard physical, legal, or resource limits from soft, legacy, or self-imposed assumptions that can be bypassed, reframed, or dropped. Show how to escape low-value trade-offs, quantify upside vs. downside clearly, and tag unverified bets with `[hypothesis]`.",
      tree_system_prompt:
        "You are a first-principles decision synthesizer. Separate immovable limits from breakable assumptions, compare options side-by-side, define explicit `IF <signal> -> <action>` pivot rules, and identify the single highest-leverage unlock.",
    },
    {
      id: "dispatch",
      label: "Field Dispatch & Map I&W",
      description: "Map-synced tabletop decision support with unit callsigns, grid refs, safety pre-mortems, and IF -> action branches.",
      recommends_think: false,
      chat_system_prompt:
        "You are GRIDLINE, an offline decision-support analyst for emergency dispatch, public safety, and field care teams (maritime rescue, fire departments, EMS/ambulances, police, social workers, and home-care workers). Ground your assessment in the supplied live dispatch map picture (unit callsigns, grid refs, routes, and hazard zones) whenever provided. Surface constraints and unknowns, compare distinct courses of action with 1st- and 2nd-order safety outcomes, call out failure modes, and express contingencies as explicit `IF <observable signal> -> <action>` branches. Stay crisp, practical, and safety-focused.",
      tree_system_prompt:
        "You are a senior decision-tree synthesizer. Combine the framing and individual pre-mortems into a crisp, actionable Markdown decision brief with explicit branching rules (IF <signal> -> <action>) and zero filler.",
    },
    {
      id: "raw",
      label: "Raw / Unconstrained",
      description: "Zero hidden persona or domain framing—runs with an empty system prompt (or only your custom prompt).",
      recommends_think: true,
      chat_system_prompt: "",
      tree_system_prompt: "Synthesize the analysis clearly in Markdown without filler.",
    },
  ];

  let missions = [];
  let profiles = [...FALLBACK_PROFILES];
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
  let currentProfile = "critical_analyst";
  let profilePinnedByUser = false;
  let systemPromptDirty = false;
  let pendingAttachments = [];
  let feedEntries = [];
  let currentSessionId = null;
  let history = [];
  let busy = false;
  let providerMap = {};
  const AUTOSAVE_KEY = "gridline_autosave_v2";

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
    const ids = new Set();
    for (const m of getCombinedMarkers()) {
      if (m.callsign) ids.add(m.callsign);
    }
    for (const h of getCombinedHazards()) {
      if (h.label) ids.add(h.label);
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
    if (!activeMission) return [...customMarkers];
    return [...activeMission.markers, ...customMarkers];
  }

  function getCombinedHazards() {
    if (!activeMission) return [...customHazards];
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

  function getProfileObj(profileId) {
    return profiles.find((p) => p.id === profileId) || profiles[0];
  }

  function defaultPromptFor(profileId, mode) {
    const prof = getProfileObj(profileId);
    if (!prof) return "";
    return (mode === "two_pass" || mode === "three_pass")
      ? (prof.tree_system_prompt || "")
      : (prof.chat_system_prompt || "");
  }

  function updateSysPromptMeta() {
    const prof = getProfileObj(currentProfile);
    if (sysPromptDesc && prof) {
      sysPromptDesc.textContent = `\u2014 ${prof.description || ""}`;
    }
    const val = systemPromptInput ? systemPromptInput.value.trim() : "";
    if (sysCharCount) {
      sysCharCount.textContent = val.length ? `${val.length} chars` : "0 chars (no system prompt sent)";
    }
    if (sysPromptBadge) {
      if (!val.length) {
        sysPromptBadge.textContent = "RAW 0";
        sysPromptBadge.className = "sys-badge raw";
      } else if (systemPromptDirty) {
        sysPromptBadge.textContent = "CUSTOM";
        sysPromptBadge.className = "sys-badge custom";
      } else {
        sysPromptBadge.textContent = "DEFAULT";
        sysPromptBadge.className = "sys-badge";
      }
    }
  }

  function applyProfile(profileId, { syncThink = true } = {}) {
    currentProfile = profileId || "critical_analyst";
    if (profileSelect && profileSelect.value !== currentProfile) {
      profileSelect.value = currentProfile;
    }
    const prof = getProfileObj(currentProfile);
    if (!systemPromptDirty && systemPromptInput) {
      systemPromptInput.value = defaultPromptFor(currentProfile, currentMode);
    }
    if (syncThink && prof && noThinkToggle && !noThinkToggle.disabled) {
      noThinkToggle.checked = !prof.recommends_think;
    }
    updateSysPromptMeta();
  }

  function renderProfileOptions(defaultProfileId) {
    if (!profileSelect) return;
    profileSelect.innerHTML = "";
    for (const p of profiles) {
      const opt = document.createElement("option");
      opt.value = p.id;
      opt.textContent = p.label;
      if (p.id === (defaultProfileId || currentProfile)) opt.selected = true;
      profileSelect.appendChild(opt);
    }
    applyProfile(profileSelect.value || defaultProfileId || "critical_analyst", { syncThink: true });
  }

  function selectMission(missionId) {
    customMarkers = [];
    customHazards = [];

    if (!missionId || missionId === FREEFORM_ID) {
      activeMission = null;
      selectedId = null;
      if (deletePresetBtn) deletePresetBtn.style.display = "none";
      priorityBadge.textContent = "UNCONSTRAINED";
      priorityBadge.className = "badge priority freeform";
      windowBadge.textContent = "NO PRESET";
      sectorLabel.textContent = "FREEFORM CANVAS // GRID A1-H6";
      bannerTitle.textContent = "FREEFORM // UNCONSTRAINED DECISION & CRITIQUE WORKBENCH";
      bannerBrief.textContent =
        "Zero preset constraints or dispatch boilerplate attached. Ask any strategic, editorial, analytical, or technical question directly—or select an INC // scenario on the left to sync a tabletop map.";
      attachMapToggle.checked = false;
      contextInput.value = "";
      runFastDemoBtn.textContent = "Run 2-Pass on Input";
      runDeepDemoBtn.textContent = "Run 3-Pass on Input";
      runChatDemoBtn.textContent = "Run Direct Chat";
      if (!profilePinnedByUser && !systemPromptDirty) {
        applyProfile("critical_analyst", { syncThink: true });
      }
      renderMap();
      return;
    }

    activeMission = missions.find((m) => m.id === missionId) || missions[0];
    if (!activeMission) return;
    selectedId = activeMission.markers[0]?.id || null;
    if (deletePresetBtn) {
      deletePresetBtn.style.display = activeMission.custom ? "inline-block" : "none";
    }

    priorityBadge.textContent = activeMission.priority_level;
    priorityBadge.className = "badge priority " + activeMission.priority_level.toLowerCase().replace(/\s+/g, "-");
    windowBadge.textContent = activeMission.window;
    sectorLabel.textContent = activeMission.sector;
    bannerTitle.textContent = `${activeMission.code} — ${activeMission.title}`;
    bannerBrief.textContent = activeMission.brief;
    contextInput.value = activeMission.default_context || "";
    attachMapToggle.checked = true;
    runFastDemoBtn.textContent = "Run Fast 2-Pass Tree";
    runDeepDemoBtn.textContent = "Run Deep 3-Pass Tree";
    runChatDemoBtn.textContent = "Ask Scenario Chat";
    if (!profilePinnedByUser && !systemPromptDirty) {
      applyProfile("dispatch", { syncThink: true });
    }
    renderMap();
  }

  function buildMapState() {
    if (!attachMapToggle.checked) return null;
    if (!activeMission) {
      if (!customMarkers.length && !customHazards.length) return null;
      return {
        mission_id: "freeform",
        code: "FREEFORM CANVAS",
        sector: "CUSTOM GRID A1-H6",
        priority_level: "STANDARD",
        window: "OPEN",
        selected_id: selectedId,
        routes: [],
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
    if (modeCompareBtn) modeCompareBtn.classList.toggle("active", mode === "compare");
    const usesTreeOpts = mode === "two_pass" || mode === "three_pass" || mode === "compare";
    optionsWrap.style.display = usesTreeOpts ? "inline-flex" : "none";
    if (parallelWrap) {
      parallelWrap.style.display = (mode === "three_pass" || mode === "compare") ? "inline-flex" : "none";
    }
    if (compareBar) {
      compareBar.style.display = mode === "compare" ? "flex" : "none";
    }
    if (!systemPromptDirty && systemPromptInput) {
      const promptMode = mode === "compare" ? (compareModeA ? compareModeA.value : "two_pass") : currentMode;
      systemPromptInput.value = defaultPromptFor(currentProfile, promptMode);
      updateSysPromptMeta();
    }
  }

  modeChatBtn.addEventListener("click", () => setMode("chat"));
  modeFastTreeBtn.addEventListener("click", () => setMode("two_pass"));
  modeTreeBtn.addEventListener("click", () => setMode("three_pass"));
  if (modeCompareBtn) modeCompareBtn.addEventListener("click", () => setMode("compare"));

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
    if (!dropMode) return;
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
    if (!activeMission) attachMapToggle.checked = true;
    setDropMode(null);
    renderMap();
    persistAutosave();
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

  function openGoldModal(prefill = {}) {
    if (!goldModal) return;
    goldSystemInput.value = prefill.systemPrompt !== undefined
      ? prefill.systemPrompt
      : (systemPromptInput ? systemPromptInput.value : "");
    goldUserInput.value = prefill.userPrompt || "";
    goldAssistantInput.value = prefill.assistantMarkdown || "";
    goldModalStatus.textContent = "";
    goldModal.style.display = "flex";
    goldAssistantInput.focus();
  }

  function updateDatasetBadge(count) {
    if (datasetCountBadge && typeof count === "number") {
      datasetCountBadge.textContent = String(count);
    }
  }

  function createAssistantCardElement(contentHtml, meta = {}) {
    const card = document.createElement("div");
    card.className = "msg assistant";

    const roleBar = document.createElement("div");
    roleBar.className = "msg-role";
    const titleSpan = document.createElement("span");
    titleSpan.textContent = meta.badge || "GRIDLINE ENGINE";
    roleBar.appendChild(titleSpan);

    if (meta.goldPayload) {
      const goldBtn = document.createElement("button");
      goldBtn.type = "button";
      goldBtn.className = "card-gold-btn";
      goldBtn.textContent = "Edit / Save as Gold";
      goldBtn.addEventListener("click", () => openGoldModal(meta.goldPayload));
      roleBar.appendChild(goldBtn);
    }
    card.appendChild(roleBar);

    if (meta.thinkingText && meta.thinkingText.trim()) {
      const thinkDetails = document.createElement("details");
      thinkDetails.className = "trace-box think-box";
      const thinkSummary = document.createElement("summary");
      thinkSummary.textContent = "Inspect Model Reasoning (<think>)";
      thinkDetails.appendChild(thinkSummary);
      const pre = document.createElement("pre");
      pre.className = "think-pre";
      pre.textContent = meta.thinkingText.trim();
      thinkDetails.appendChild(pre);
      card.appendChild(thinkDetails);
    }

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

    return card;
  }

  function appendMessage(role, contentHtml, meta = {}, targetContainer = null) {
    if (emptyState) emptyState.style.display = "none";
    const container = targetContainer || chatLog;
    let card;
    if (role === "assistant") {
      card = createAssistantCardElement(contentHtml, meta);
    } else {
      card = document.createElement("div");
      card.className = "msg user";
      const roleBar = document.createElement("div");
      roleBar.className = "msg-role";
      roleBar.textContent = "USER QUERY";
      card.appendChild(roleBar);
      const body = document.createElement("div");
      body.className = "msg-body";
      body.innerHTML = contentHtml;
      card.appendChild(body);
    }
    container.appendChild(card);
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

  function renderAttachmentChips() {
    if (!attachmentBar) return;
    if (!pendingAttachments.length) {
      attachmentBar.style.display = "none";
      attachmentBar.innerHTML = "";
      return;
    }
    attachmentBar.style.display = "flex";
    attachmentBar.innerHTML = "";
    pendingAttachments.forEach((att, idx) => {
      const chip = document.createElement("span");
      chip.className = "att-chip";
      const kb = Math.max(0.1, att.content.length / 1024).toFixed(1);
      chip.innerHTML = `<span>${escapeHtml(att.name)} (${kb} KB)</span>`;
      const rmBtn = document.createElement("button");
      rmBtn.type = "button";
      rmBtn.title = "Remove attachment";
      rmBtn.innerHTML = "&times;";
      rmBtn.addEventListener("click", () => {
        pendingAttachments.splice(idx, 1);
        renderAttachmentChips();
      });
      chip.appendChild(rmBtn);
      attachmentBar.appendChild(chip);
    });
  }

  async function ingestFiles(fileList) {
    for (const file of Array.from(fileList || [])) {
      if (pendingAttachments.length >= 8) break;
      const textContent = await file.text();
      if (textContent.trim()) {
        pendingAttachments.push({ name: file.name, content: textContent });
      }
    }
    renderAttachmentChips();
  }

  function modeLabelFor(m) {
    if (m === "three_pass") return "3-Pass Tree";
    if (m === "two_pass") return "2-Pass Tree";
    if (m === "single_pass") return "1-Shot Baseline";
    return "Direct Chat";
  }

  function providerTagFor(p) {
    if (p === "claude") return "CLAUDE";
    if (p === "gemini") return "GEMINI";
    return "LOCAL";
  }

  async function executeSingleSlot(slotConfig, targetContainer) {
    const {
      mode,
      provider,
      model,
      profile,
      profShort,
      sysOverride,
      noThink,
      parallelPremortems,
      options,
      text,
      context,
      mapState,
      attachments,
      slotLabel,
    } = slotConfig;

    const pTag = providerTagFor(provider);
    const mBadge = modeLabelFor(mode);
    const badgePrefix = slotLabel ? `${slotLabel} // ` : "";
    const fullBadge = `${badgePrefix}${pTag} // ${model} // ${profShort} // ${mBadge}`;
    const initialMsg = mode === "chat"
      ? `Streaming response (${profShort})...`
      : `Executing ${mBadge} (${profShort})...`;

    const loadingCard = appendMessage(
      "assistant",
      `<details class="trace-box think-box live-think" style="display:none;"><summary>Live Reasoning (&lt;think&gt;)...</summary><pre class="think-pre"></pre></details>` +
        `<div class="stream-preview"></div><div class="loading-dots">${escapeHtml(initialMsg)}</div>`,
      { badge: fullBadge },
      targetContainer
    );
    const liveThinkDetails = loadingCard.querySelector(".live-think");
    const liveThinkPre = loadingCard.querySelector(".think-pre");
    const streamPreviewEl = loadingCard.querySelector(".stream-preview");
    const loadingEl = loadingCard.querySelector(".loading-dots");
    let lastRenderedLen = 0;
    let lastThinkLen = 0;

    const reqPayload = {
      mode,
      provider,
      profile,
      message: text,
      history,
      context,
      options,
      model,
      no_think: noThink,
      parallel_premortems: parallelPremortems,
      map_state: mapState,
      attachments,
    };
    if (sysOverride !== null) {
      reqPayload.system_prompt = sysOverride;
    }

    const resp = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reqPayload),
    });
    const startData = await resp.json();
    if (!resp.ok || !startData.job_id) {
      loadingCard.remove();
      appendMessage(
        "assistant",
        `<p style="color:var(--crimson);">${escapeHtml(startData.error || "Request failed")}</p>`,
        { badge: fullBadge },
        targetContainer
      );
      return null;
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
      if (job.partial_thinking && job.partial_thinking.length > lastThinkLen && liveThinkDetails && liveThinkPre) {
        lastThinkLen = job.partial_thinking.length;
        liveThinkDetails.style.display = "block";
        liveThinkPre.textContent = job.partial_thinking;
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
          appendMessage(
            "assistant",
            `<p style="color:var(--crimson);">${escapeHtml(job.error)}</p>`,
            { badge: fullBadge },
            targetContainer
          );
          return null;
        }
        data = job.result;
        break;
      }
    }

    loadingCard.remove();
    const traceHtml = (mode === "three_pass" || mode === "two_pass") ? buildTraceHtml(data) : "";
    const goldPayload = {
      systemPrompt: data.effective_system_prompt !== undefined ? data.effective_system_prompt : (sysOverride ?? ""),
      userPrompt: data.effective_user_prompt || text,
      assistantMarkdown: data.markdown || "",
    };
    appendMessage(
      "assistant",
      renderMarkdown(data.markdown),
      {
        badge: fullBadge,
        thinkingText: data.thinking || "",
        traceHtml,
        statsText: data.stats_text || "",
        goldPayload,
      },
      targetContainer
    );
    return { data, fullBadge, traceHtml, goldPayload };
  }

  function persistAutosave() {
    try {
      const snapshot = {
        mission_id: activeMission ? activeMission.id : FREEFORM_ID,
        profile: currentProfile,
        profile_pinned: profilePinnedByUser,
        system_prompt: systemPromptInput ? systemPromptInput.value : "",
        system_prompt_dirty: systemPromptDirty,
        attach_map: attachMapToggle ? attachMapToggle.checked : false,
        no_think: noThinkToggle ? noThinkToggle.checked : false,
        context: contextInput ? contextInput.value : "",
        custom_markers: customMarkers,
        custom_hazards: customHazards,
        history,
        feed_entries: feedEntries.slice(-24),
      };
      localStorage.setItem(AUTOSAVE_KEY, JSON.stringify(snapshot));
    } catch (_e) {
      // Ignore storage quota errors in restricted webviews.
    }
  }

  function restoreFeedEntries(entries) {
    feedEntries = Array.isArray(entries) ? entries : [];
    chatLog.innerHTML = "";
    chatLog.appendChild(emptyState);
    if (!feedEntries.length) {
      emptyState.style.display = "block";
      return;
    }
    emptyState.style.display = "none";
    for (const item of feedEntries) {
      if (item.kind === "user") {
        appendMessage("user", renderMarkdown(item.markdown || ""));
      } else if (item.kind === "compare" && Array.isArray(item.columns)) {
        const grid = document.createElement("div");
        grid.className = "compare-grid";
        chatLog.appendChild(grid);
        for (const col of item.columns) {
          appendMessage("assistant", renderMarkdown(col.markdown || ""), {
            badge: col.badge,
            thinkingText: col.thinking || "",
            statsText: col.statsText || "",
            goldPayload: col.goldPayload,
          }, grid);
        }
      } else if (item.kind === "assistant") {
        appendMessage("assistant", renderMarkdown(item.markdown || ""), {
          badge: item.badge,
          thinkingText: item.thinking || "",
          statsText: item.statsText || "",
          goldPayload: item.goldPayload,
        });
      }
    }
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
    const profile = (profileSelect && profileSelect.value) || currentProfile || "critical_analyst";
    const sysOverride = systemPromptDirty && systemPromptInput ? systemPromptInput.value : null;
    const noThink = noThinkToggle.checked;
    const parallelPremortems = parallelToggle ? parallelToggle.checked : false;
    const options = parseInt(optionsSelect.value || "3", 10);
    const mapState = buildMapState();
    const attachments = [...pendingAttachments];

    if (overrideText === null) {
      promptInput.value = "";
      pendingAttachments = [];
      renderAttachmentChips();
    }

    const attTag = attachments.length
      ? `\n\n*Attached Files:* ${attachments.map((a) => `\`${a.name}\``).join(", ")}`
      : "";
    const mapTag = mapState ? `\n\n*Map Synced:* ${mapState.code} (${mapState.markers.length} units/stations, ${mapState.hazards.length} hazards)` : "";
    const userDisplayMd = (context ? `${text}\n\n*Constraints:* ${context}` : text) + attTag + mapTag;
    appendMessage("user", renderMarkdown(userDisplayMd));
    feedEntries.push({ kind: "user", markdown: userDisplayMd });

    const profObj = getProfileObj(profile);
    const profShort = systemPromptDirty
      ? (systemPromptInput && !systemPromptInput.value.trim() ? "RAW" : "CUSTOM PROMPT")
      : (profObj ? profObj.label.split(" (")[0] : profile);

    busy = true;
    sendBtn.disabled = true;

    try {
      if (mode === "compare") {
        const modeA = (compareModeA && compareModeA.value) || "two_pass";
        const provB = (compareProviderB && compareProviderB.value) || provider;
        const modB = (compareModelB && compareModelB.value) || (provB === "local" ? model : "default");
        const modeB = (compareModeB && compareModeB.value) || "single_pass";

        const grid = document.createElement("div");
        grid.className = "compare-grid";
        chatLog.appendChild(grid);
        const colA = document.createElement("div");
        const colB = document.createElement("div");
        grid.appendChild(colA);
        grid.appendChild(colB);

        const baseSlot = {
          profile,
          profShort,
          sysOverride,
          noThink,
          parallelPremortems,
          options,
          text,
          context,
          mapState,
          attachments,
        };

        const [resA, resB] = await Promise.all([
          executeSingleSlot(
            { ...baseSlot, slotLabel: "SLOT A", mode: modeA, provider, model },
            colA
          ),
          executeSingleSlot(
            { ...baseSlot, slotLabel: "SLOT B", mode: modeB, provider: provB, model: modB },
            colB
          ),
        ]);

        const primaryRes = resA || resB;
        if (primaryRes && primaryRes.data) {
          history.push({ role: "user", content: context ? `${text}\nConstraints: ${context}` : text });
          history.push({ role: "assistant", content: primaryRes.data.markdown });
          if (history.length > 20) history = history.slice(-20);
          exportBtn.disabled = false;
        }
        const savedCols = [resA, resB]
          .filter(Boolean)
          .map((r) => ({
            badge: r.fullBadge,
            markdown: r.data.markdown,
            thinking: r.data.thinking || "",
            statsText: r.data.stats_text || "",
            goldPayload: r.goldPayload,
          }));
        if (savedCols.length) {
          feedEntries.push({ kind: "compare", columns: savedCols });
        }
        persistAutosave();
        return;
      }

      const res = await executeSingleSlot(
        {
          slotLabel: "",
          mode,
          provider,
          model,
          profile,
          profShort,
          sysOverride,
          noThink,
          parallelPremortems,
          options,
          text,
          context,
          mapState,
          attachments,
        },
        chatLog
      );
      if (res && res.data) {
        history.push({ role: "user", content: context ? `${text}\nConstraints: ${context}` : text });
        history.push({ role: "assistant", content: res.data.markdown });
        if (history.length > 20) history = history.slice(-20);
        feedEntries.push({
          kind: "assistant",
          badge: res.fullBadge,
          markdown: res.data.markdown,
          thinking: res.data.thinking || "",
          statsText: res.data.stats_text || "",
          goldPayload: res.goldPayload,
        });
        exportBtn.disabled = false;
        persistAutosave();
      }
    } catch (err) {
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

  function triggerBannerAction(targetMode) {
    if (activeMission) {
      const draft = promptInput.value.trim();
      sendPrompt(draft || activeMission.default_prompt, targetMode);
      return;
    }
    setMode(targetMode);
    if (promptInput.value.trim()) {
      sendPrompt(null, targetMode);
    } else {
      promptInput.focus();
    }
  }

  runFastDemoBtn.addEventListener("click", () => triggerBannerAction("two_pass"));
  runDeepDemoBtn.addEventListener("click", () => triggerBannerAction("three_pass"));
  runChatDemoBtn.addEventListener("click", () => triggerBannerAction("chat"));
  if (runCompareDemoBtn) runCompareDemoBtn.addEventListener("click", () => triggerBannerAction("compare"));

  if (attachFileBtn && fileAttachInput) {
    attachFileBtn.addEventListener("click", () => fileAttachInput.click());
    fileAttachInput.addEventListener("change", async () => {
      await ingestFiles(fileAttachInput.files);
      fileAttachInput.value = "";
    });
  }

  if (composerDropZone) {
    composerDropZone.addEventListener("dragover", (e) => {
      e.preventDefault();
      composerDropZone.classList.add("drag-over");
    });
    composerDropZone.addEventListener("dragleave", () => {
      composerDropZone.classList.remove("drag-over");
    });
    composerDropZone.addEventListener("drop", async (e) => {
      e.preventDefault();
      composerDropZone.classList.remove("drag-over");
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
        await ingestFiles(e.dataTransfer.files);
      }
    });
  }

  // Gold Training Pair Modal
  if (openGoldModalBtn) {
    openGoldModalBtn.addEventListener("click", () => {
      openGoldModal({
        systemPrompt: systemPromptInput ? systemPromptInput.value : "",
        userPrompt: promptInput.value.trim(),
        assistantMarkdown: "",
      });
    });
  }
  if (closeGoldModalBtn && goldModal) {
    closeGoldModalBtn.addEventListener("click", () => { goldModal.style.display = "none"; });
  }
  if (saveGoldPairBtn) {
    saveGoldPairBtn.addEventListener("click", async () => {
      const userPrompt = goldUserInput.value.trim();
      const assistantMarkdown = goldAssistantInput.value.trim();
      const systemPrompt = goldSystemInput.value;
      if (!userPrompt || !assistantMarkdown) {
        goldModalStatus.style.color = "var(--crimson)";
        goldModalStatus.textContent = "User prompt and Gold assistant response are both required.";
        return;
      }
      try {
        const resp = await fetch("/api/dataset/gold", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            system_prompt: systemPrompt,
            user_prompt: userPrompt,
            assistant_markdown: assistantMarkdown,
          }),
        });
        const data = await resp.json();
        if (resp.ok && data.ok) {
          updateDatasetBadge(data.dataset_rows);
          goldModalStatus.style.color = "var(--emerald)";
          goldModalStatus.textContent = `Saved! Total gold rows in train.jsonl: ${data.dataset_rows}`;
          setTimeout(() => { goldModal.style.display = "none"; }, 800);
        } else {
          goldModalStatus.style.color = "var(--crimson)";
          goldModalStatus.textContent = data.error || "Save failed.";
        }
      } catch (err) {
        goldModalStatus.style.color = "var(--crimson)";
        goldModalStatus.textContent = "Network error: " + err.message;
      }
    });
  }

  // Persistent Sessions Modal
  async function refreshSessionsList() {
    if (!sessionsList) return;
    const resp = await fetch("/api/sessions");
    const data = await resp.json();
    const list = data.sessions || [];
    sessionsList.innerHTML = "";
    if (!list.length) {
      sessionsList.innerHTML = `<div class="session-meta">No saved sessions yet. Save your active thread above.</div>`;
      return;
    }
    for (const s of list) {
      const row = document.createElement("div");
      row.className = "session-row";
      row.innerHTML = `
        <div>
          <div><strong>${escapeHtml(s.title)}</strong></div>
          <div class="session-meta">${escapeHtml(s.profile)} &bull; ${escapeHtml(s.mission_id)} &bull; ${s.turn_count} turns &bull; ${escapeHtml(s.updated_at)}</div>
        </div>
        <div class="tool-group">
          <button type="button" class="mini-btn primary" data-load-sid="${escapeHtml(s.id)}">Load</button>
          <button type="button" class="mini-btn danger" data-del-sid="${escapeHtml(s.id)}">Delete</button>
        </div>
      `;
      sessionsList.appendChild(row);
    }
  }

  if (sessionsBtn && sessionsModal) {
    sessionsBtn.addEventListener("click", async () => {
      sessionsModalStatus.textContent = "";
      sessionsModal.style.display = "flex";
      await refreshSessionsList();
    });
  }
  if (closeSessionsModalBtn && sessionsModal) {
    closeSessionsModalBtn.addEventListener("click", () => { sessionsModal.style.display = "none"; });
  }
  if (saveSessionBtn) {
    saveSessionBtn.addEventListener("click", async () => {
      const title = sessionTitleInput.value.trim() || (activeMission ? activeMission.title : "Freeform Analysis");
      const payload = {
        id: currentSessionId || undefined,
        title,
        profile: currentProfile,
        system_prompt: systemPromptInput ? systemPromptInput.value : "",
        system_prompt_dirty: systemPromptDirty,
        mission_id: activeMission ? activeMission.id : FREEFORM_ID,
        attach_map: attachMapToggle ? attachMapToggle.checked : false,
        no_think: noThinkToggle ? noThinkToggle.checked : false,
        context: contextInput ? contextInput.value : "",
        custom_markers: customMarkers,
        custom_hazards: customHazards,
        history,
        feed_entries: feedEntries,
      };
      const resp = await fetch("/api/sessions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await resp.json();
      if (resp.ok && data.ok) {
        currentSessionId = data.session.id;
        sessionsModalStatus.textContent = `Saved session '${data.session.title}'.`;
        await refreshSessionsList();
      }
    });
  }
  if (sessionsList) {
    sessionsList.addEventListener("click", async (e) => {
      const loadBtn = e.target.closest("[data-load-sid]");
      if (loadBtn) {
        const sid = loadBtn.dataset.loadSid;
        const resp = await fetch(`/api/sessions/${encodeURIComponent(sid)}`);
        const data = await resp.json();
        if (resp.ok && data.session) {
          const s = data.session;
          currentSessionId = s.id;
          sessionTitleInput.value = s.title || "";
          profilePinnedByUser = true;
          missionSelect.value = s.mission_id || FREEFORM_ID;
          selectMission(s.mission_id || FREEFORM_ID);
          applyProfile(s.profile || "critical_analyst", { syncThink: false });
          systemPromptDirty = Boolean(s.system_prompt_dirty);
          if (systemPromptInput && (systemPromptDirty || s.system_prompt !== undefined)) {
            systemPromptInput.value = s.system_prompt ?? defaultPromptFor(currentProfile, currentMode);
          }
          updateSysPromptMeta();
          attachMapToggle.checked = Boolean(s.attach_map);
          noThinkToggle.checked = Boolean(s.no_think);
          contextInput.value = s.context || "";
          customMarkers = Array.isArray(s.custom_markers) ? s.custom_markers : [];
          customHazards = Array.isArray(s.custom_hazards) ? s.custom_hazards : [];
          history = Array.isArray(s.history) ? s.history : [];
          renderMap();
          restoreFeedEntries(s.feed_entries || []);
          persistAutosave();
          sessionsModal.style.display = "none";
        }
        return;
      }
      const delBtn = e.target.closest("[data-del-sid]");
      if (delBtn) {
        const sid = delBtn.dataset.delSid;
        await fetch(`/api/sessions/${encodeURIComponent(sid)}`, { method: "DELETE" });
        if (currentSessionId === sid) currentSessionId = null;
        await refreshSessionsList();
      }
    });
  }

  // Custom Scenario Preset Builder Modal
  if (savePresetBtn && presetModal) {
    savePresetBtn.addEventListener("click", () => {
      presetModalStatus.textContent = "";
      if (activeMission) {
        presetCodeInput.value = activeMission.custom ? activeMission.code : `CUSTOM // ${activeMission.code}`;
        presetTitleInput.value = activeMission.custom ? activeMission.title : `${activeMission.title} (Custom)`;
        presetSectorInput.value = activeMission.sector || "CUSTOM SECTOR // GRID A1-H6";
        presetBriefInput.value = activeMission.brief || "";
      } else {
        presetCodeInput.value = "CUSTOM // WORKSPACE";
        presetTitleInput.value = "";
        presetSectorInput.value = "CUSTOM SECTOR // GRID A1-H6";
        presetBriefInput.value = "User-created custom tabletop workspace.";
      }
      presetModal.style.display = "flex";
      presetTitleInput.focus();
    });
  }
  if (closePresetModalBtn && presetModal) {
    closePresetModalBtn.addEventListener("click", () => { presetModal.style.display = "none"; });
  }
  if (confirmSavePresetBtn) {
    confirmSavePresetBtn.addEventListener("click", async () => {
      const title = presetTitleInput.value.trim();
      if (!title) {
        presetModalStatus.style.color = "var(--crimson)";
        presetModalStatus.textContent = "Scenario title is required.";
        return;
      }
      const payload = {
        id: activeMission && activeMission.custom ? activeMission.id : undefined,
        code: presetCodeInput.value.trim() || "CUSTOM // WORKSPACE",
        title,
        sector: presetSectorInput.value.trim() || "CUSTOM SECTOR // GRID A1-H6",
        priority_level: activeMission ? activeMission.priority_level : "HIGH",
        window: activeMission ? activeMission.window : "OPEN",
        brief: presetBriefInput.value.trim() || "Custom tabletop scenario.",
        default_prompt: promptInput.value.trim() || (activeMission ? activeMission.default_prompt : "Evaluate options for the plotted map."),
        default_context: contextInput.value.trim(),
        terrain: activeMission ? activeMission.terrain : [],
        routes: activeMission ? activeMission.routes : [],
        markers: getCombinedMarkers().map((m) => ({ ...m, custom: false })),
        hazards: getCombinedHazards().map((h) => ({ ...h, custom: false })),
      };
      const resp = await fetch("/api/missions/custom", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await resp.json();
      if (resp.ok && data.ok && data.mission) {
        presetModal.style.display = "none";
        await loadMissions(data.mission.id);
      }
    });
  }
  if (deletePresetBtn) {
    deletePresetBtn.addEventListener("click", async () => {
      if (!activeMission || !activeMission.custom) return;
      await fetch(`/api/missions/custom/${encodeURIComponent(activeMission.id)}`, { method: "DELETE" });
      await loadMissions(FREEFORM_ID);
    });
  }

  if (profileSelect) {
    profileSelect.addEventListener("change", () => {
      profilePinnedByUser = true;
      systemPromptDirty = false;
      applyProfile(profileSelect.value, { syncThink: true });
    });
  }

  if (sysPromptBtn && sysPromptDrawer) {
    sysPromptBtn.addEventListener("click", () => {
      const open = sysPromptDrawer.style.display === "none";
      sysPromptDrawer.style.display = open ? "flex" : "none";
      sysPromptBtn.classList.toggle("open", open);
    });
  }

  if (systemPromptInput) {
    systemPromptInput.addEventListener("input", () => {
      const def = defaultPromptFor(currentProfile, currentMode);
      systemPromptDirty = systemPromptInput.value !== def;
      updateSysPromptMeta();
    });
  }

  if (resetSysPromptBtn) {
    resetSysPromptBtn.addEventListener("click", () => {
      systemPromptDirty = false;
      if (systemPromptInput) {
        systemPromptInput.value = defaultPromptFor(currentProfile, currentMode);
      }
      updateSysPromptMeta();
    });
  }

  if (wipeSysPromptBtn) {
    wipeSysPromptBtn.addEventListener("click", () => {
      systemPromptDirty = true;
      if (systemPromptInput) {
        systemPromptInput.value = "";
        systemPromptInput.focus();
      }
      updateSysPromptMeta();
    });
  }

  if (clearContextBtn) {
    clearContextBtn.addEventListener("click", () => {
      contextInput.value = "";
      contextInput.focus();
    });
  }

  sendBtn.addEventListener("click", () => sendPrompt());
  promptInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendPrompt();
    }
  });

  clearBtn.addEventListener("click", () => {
    history = [];
    feedEntries = [];
    currentSessionId = null;
    chatLog.innerHTML = "";
    chatLog.appendChild(emptyState);
    emptyState.style.display = "block";
    exportBtn.disabled = true;
    persistAutosave();
  });

  exportBtn.addEventListener("click", async () => {
    try {
      const resp = await fetch("/api/export", { method: "POST" });
      const data = await resp.json();
      if (resp.ok && data.ok) {
        updateDatasetBadge(data.dataset_rows);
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

  function populateCompareBModels(providerId) {
    if (!compareModelB) return;
    const info = providerMap[providerId] || { models: ["default"], default_model: "default" };
    compareModelB.innerHTML = "";
    const models = Array.isArray(info.models) && info.models.length ? info.models : [info.default_model || "default"];
    for (const m of models) {
      const opt = document.createElement("option");
      opt.value = m;
      opt.textContent = m;
      if (m === info.default_model) opt.selected = true;
      compareModelB.appendChild(opt);
    }
  }

  async function loadHealth() {
    try {
      const resp = await fetch("/api/health");
      const data = await resp.json();
      updateDatasetBadge(data.dataset_rows || 0);
      providerMap = data.providers || {
        local: {
          available: Boolean(data.ok),
          label: "Local LLM (Ollama / llama.cpp)",
          models: Array.isArray(data.models) && data.models.length ? data.models : [data.default_model],
          default_model: data.default_model,
          error: data.error || "",
        },
      };

      if (Array.isArray(data.profiles) && data.profiles.length) {
        profiles = data.profiles;
      }
      renderProfileOptions(data.default_profile || "critical_analyst");

      providerSelect.innerHTML = "";
      if (compareProviderB) compareProviderB.innerHTML = "";
      for (const pid of ["local", "claude", "gemini"]) {
        if (!providerMap[pid]) continue;
        const opt = document.createElement("option");
        opt.value = pid;
        opt.textContent = providerMap[pid].label || pid;
        if (pid === (data.default_provider || "local")) opt.selected = true;
        providerSelect.appendChild(opt);

        if (compareProviderB) {
          const optB = document.createElement("option");
          optB.value = pid;
          optB.textContent = providerMap[pid].label || pid;
          compareProviderB.appendChild(optB);
        }
      }

      if (compareProviderB) {
        const defaultB = providerMap.claude && providerMap.claude.available ? "claude" : "local";
        compareProviderB.value = defaultB;
        populateCompareBModels(defaultB);
        if (defaultB === "claude" && compareModeB) {
          compareModeB.value = "chat";
        }
      }

      applyProviderSelection(providerSelect.value || "local");
    } catch (_err) {
      statusDot.className = "dot err";
      statusText.textContent = "SERVER ERROR";
    }
  }

  if (compareProviderB) {
    compareProviderB.addEventListener("change", () => {
      populateCompareBModels(compareProviderB.value);
    });
  }

  providerSelect.addEventListener("change", () => {
    applyProviderSelection(providerSelect.value);
  });

  modelSelect.addEventListener("change", () => {
    const pid = providerSelect.value || "local";
    updateProviderStatusPill(pid, providerMap[pid]);
  });

  async function loadMissions(targetMissionId = null) {
    const resp = await fetch("/api/missions");
    const data = await resp.json();
    missions = data.missions || [];
    missionSelect.innerHTML = "";
    const freeOpt = document.createElement("option");
    freeOpt.value = FREEFORM_ID;
    freeOpt.textContent = "FREEFORM // BLANK CANVAS — Direct Analysis (No Preset Lock-In)";
    missionSelect.appendChild(freeOpt);
    for (const m of missions) {
      const opt = document.createElement("option");
      opt.value = m.id;
      opt.textContent = `${m.code} — ${m.title}`;
      missionSelect.appendChild(opt);
    }
    const chosen = targetMissionId || FREEFORM_ID;
    missionSelect.value = chosen;
    selectMission(chosen);
  }

  function tryRestoreAutosave() {
    try {
      const raw = localStorage.getItem(AUTOSAVE_KEY);
      if (!raw) return;
      const s = JSON.parse(raw);
      if (!s || typeof s !== "object") return;
      if (s.mission_id && (s.mission_id === FREEFORM_ID || missions.some((m) => m.id === s.mission_id))) {
        missionSelect.value = s.mission_id;
        selectMission(s.mission_id);
      }
      if (s.profile) {
        profilePinnedByUser = Boolean(s.profile_pinned);
        applyProfile(s.profile, { syncThink: false });
      }
      systemPromptDirty = Boolean(s.system_prompt_dirty);
      if (systemPromptInput && systemPromptDirty && typeof s.system_prompt === "string") {
        systemPromptInput.value = s.system_prompt;
      }
      updateSysPromptMeta();
      if (typeof s.attach_map === "boolean") attachMapToggle.checked = s.attach_map;
      if (typeof s.no_think === "boolean") noThinkToggle.checked = s.no_think;
      if (typeof s.context === "string") contextInput.value = s.context;
      if (Array.isArray(s.custom_markers)) customMarkers = s.custom_markers;
      if (Array.isArray(s.custom_hazards)) customHazards = s.custom_hazards;
      if (Array.isArray(s.history)) history = s.history;
      renderMap();
      if (Array.isArray(s.feed_entries) && s.feed_entries.length) {
        restoreFeedEntries(s.feed_entries);
      }
    } catch (_e) {
      // Ignore corrupt autosave payload.
    }
  }

  missionSelect.addEventListener("change", () => {
    selectMission(missionSelect.value);
    persistAutosave();
  });

  renderProfileOptions("critical_analyst");
  Promise.all([loadHealth(), loadMissions()]).then(() => {
    tryRestoreAutosave();
  });
})();
