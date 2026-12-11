"""Fictional tabletop mission-operations presets and tactical map state formatter for GRIDLINE."""

from __future__ import annotations

from typing import Any

MAP_WIDTH = 720
MAP_HEIGHT = 460
GRID_COLS = ["A", "B", "C", "D", "E", "F", "G", "H"]
GRID_ROWS = 6


def coords_to_grid(x: float, y: float) -> str:
    """Convert SVG map coordinates (0..720, 0..460) into tactical grid ref A1-H6."""
    col_idx = max(0, min(len(GRID_COLS) - 1, int(x / (MAP_WIDTH / len(GRID_COLS)))))
    row_idx = max(0, min(GRID_ROWS - 1, int(y / (MAP_HEIGHT / GRID_ROWS))))
    return f"{GRID_COLS[col_idx]}{row_idx + 1}"


MISSIONS: list[dict[str, Any]] = [
    {
        "id": "harbor_exfil",
        "code": "OP // HARBOR EXFIL",
        "title": "Maritime Extraction Under Comms Degradation",
        "threat_level": "CRITICAL",
        "window": "T-02:15:00",
        "sector": "SECTOR 04 // NORTH BREAKWATER",
        "brief": (
            "Two ground elements (ALPHA-1, BRAVO-2) must reach extraction prior to storm landfall. "
            "RF jamming covers the causeway approach, while coastal squalls are closing on LZ-HARBOR."
        ),
        "default_prompt": (
            "RF jamming just spiked across Sector D3-E4 along the causeway while a squall line is "
            "closing on LZ-HARBOR from the southeast. Should ALPHA-1 and BRAVO-2 push the primary "
            "causeway to LZ-HARBOR, divert north via CP-BRIDGE to SAFEHOUSE-N, or split movement? "
            "Map out failure modes and explicit abort/pivot tripwires."
        ),
        "default_context": (
            "Window closes in 2h 15m; VHF degraded inside jamming zone; RIB-04 has 40m fuel reserve "
            "on station; zero air cover available."
        ),
        "terrain": [
            {
                "kind": "water",
                "d": "M 0,295 C 140,280 250,315 390,305 C 520,295 620,335 720,320 L 720,460 L 0,460 Z",
                "label": "OUTER BAY",
                "lx": 560,
                "ly": 430,
            },
            {
                "kind": "ridge",
                "d": "M 40,120 Q 170,65 310,115 T 640,85",
                "label": "NORTH RIDGE",
                "lx": 185,
                "ly": 82,
            },
            {
                "kind": "road",
                "d": "M 95,215 L 285,205 L 430,270 L 585,305",
            },
        ],
        "routes": [
            {
                "id": "RTE-PRIMARY",
                "name": "Causeway Direct",
                "kind": "primary",
                "points": [[125, 225], [270, 210], [395, 260], [565, 315]],
            },
            {
                "id": "RTE-FALLBACK",
                "name": "North Ridge Overpass",
                "kind": "fallback",
                "points": [[125, 225], [220, 145], [385, 130], [555, 120]],
            },
        ],
        "threats": [
            {
                "id": "THREAT-JAM",
                "label": "JAMMING ZONE",
                "x": 365,
                "y": 245,
                "r": 74,
                "detail": "Broadband RF interference degrades VHF/UHF handheld links within ~1.4 km.",
            },
            {
                "id": "THREAT-SQUALL",
                "label": "SQUALL FRONT",
                "x": 605,
                "y": 350,
                "r": 62,
                "detail": "28-kt crosswinds and 2.5m swell advancing NW; closes small-craft surf window in ~55m.",
            },
        ],
        "markers": [
            {
                "id": "ALPHA-1",
                "kind": "operative",
                "callsign": "ALPHA-1",
                "role": "Lead Recon Element",
                "status": "MOVING // EN ROUTE",
                "x": 125,
                "y": 225,
                "heading": 78,
                "detail": "4-person foot element with encrypted SAT burst beacon; 1.8 km west of causeway.",
            },
            {
                "id": "BRAVO-2",
                "kind": "operative",
                "callsign": "BRAVO-2",
                "role": "Overwatch & Comms Relay",
                "status": "HOLDING // RIDGE",
                "x": 235,
                "y": 150,
                "heading": 115,
                "detail": "Elevated LOS position covering both the causeway and CP-BRIDGE approach.",
            },
            {
                "id": "RIB-04",
                "kind": "operative",
                "callsign": "RIB-04",
                "role": "Extraction Craft",
                "status": "ON STATION // IDLE",
                "x": 545,
                "y": 365,
                "heading": 20,
                "detail": "Rigid-hull inflatable holding outside surf line; 40m loiter fuel before divert.",
            },
            {
                "id": "LZ-HARBOR",
                "kind": "objective",
                "callsign": "LZ-HARBOR",
                "role": "Primary Maritime Extraction",
                "status": "CONTESTED // WEATHER",
                "x": 565,
                "y": 315,
                "detail": "East jetty pickup point; exposed to advancing squall swell after T+55m.",
            },
            {
                "id": "SAFEHOUSE-N",
                "kind": "objective",
                "callsign": "SAFEHOUSE-N",
                "role": "Fallback Shelter Node",
                "status": "SECURE // STANDBY",
                "x": 555,
                "y": 120,
                "detail": "Hardened inland cache with backup power and landline burst terminal; 24h sustainment.",
            },
            {
                "id": "CP-BRIDGE",
                "kind": "tripwire",
                "callsign": "CP-BRIDGE",
                "role": "Chokepoint & Pivot Gate",
                "status": "MONITORED",
                "x": 385,
                "y": 130,
                "detail": "Northern overpass junction; decision gate for aborting maritime pickup vs. inland hold.",
            },
        ],
    },
    {
        "id": "blackout_relay",
        "code": "OP // BLACKOUT RELAY",
        "title": "Urban Grid Outage & Convoy Reroute",
        "threat_level": "ELEVATED",
        "window": "T-03:00:00",
        "sector": "SECTOR 09 // METRO CORRIDOR",
        "brief": (
            "Substation failure knocked out traffic control across central districts. CONVOY-7 carries "
            "critical medical cold-chain supplies to HOSP-CENTRAL while the main span is blocked."
        ),
        "default_prompt": (
            "BRIDGE-SOUTH collapsed into gridlock and HOSP-CENTRAL backup generators have 2h 40m of fuel "
            "remaining. Should CONVOY-7 stage at DEPOT-WEST, push via BRIDGE-NORTH under SCOUT-1 escort, "
            "or split cargo into agile courier vans via RELAY-3?"
        ),
        "default_context": (
            "Cold-chain battery hold is 3 hours; heavy trucks cannot cross narrow residential alleys; "
            "cellular towers in Sector E3-F4 are on 20% battery."
        ),
        "terrain": [
            {
                "kind": "water",
                "d": "M 355,0 C 375,130 330,260 365,460 L 420,460 C 385,260 430,130 410,0 Z",
                "label": "METRO RIVER",
                "lx": 388,
                "ly": 240,
            },
            {
                "kind": "road",
                "d": "M 80,105 L 620,105 M 80,325 L 620,325 M 210,55 L 210,395 M 530,55 L 530,395",
            },
        ],
        "routes": [
            {
                "id": "RTE-PRIMARY",
                "name": "North Span Express",
                "kind": "primary",
                "points": [[135, 325], [210, 105], [385, 105], [575, 165]],
            },
            {
                "id": "RTE-FALLBACK",
                "name": "West Staging Loop",
                "kind": "fallback",
                "points": [[135, 325], [150, 145], [275, 195], [385, 105]],
            },
        ],
        "threats": [
            {
                "id": "THREAT-BRIDGE",
                "label": "BRIDGE-OUT",
                "x": 385,
                "y": 325,
                "r": 58,
                "detail": "Southern span closed due to stalled tanker and downed power lines.",
            },
            {
                "id": "THREAT-GRIDLOCK",
                "label": "GRIDLOCK SECTOR",
                "x": 495,
                "y": 275,
                "r": 66,
                "detail": "Unpowered intersections causing 45m+ standstill near downtown ring.",
            },
        ],
        "markers": [
            {
                "id": "CONVOY-7",
                "kind": "operative",
                "callsign": "CONVOY-7",
                "role": "Cold-Chain Supply Trucks (x2)",
                "status": "STAGED // WEST",
                "x": 135,
                "y": 325,
                "heading": 45,
                "detail": "Two refrigerated box trucks; 3.0h battery life remaining on medical units.",
            },
            {
                "id": "SCOUT-1",
                "kind": "operative",
                "callsign": "SCOUT-1",
                "role": "Forward Route Recon",
                "status": "RECON // NORTH SPAN",
                "x": 330,
                "y": 115,
                "heading": 90,
                "detail": "Moto-recon unit verifying lane clearance on BRIDGE-NORTH.",
            },
            {
                "id": "RELAY-3",
                "kind": "operative",
                "callsign": "RELAY-3",
                "role": "Mobile Mesh & Courier Van",
                "status": "ACTIVE // MIDTOWN",
                "x": 245,
                "y": 215,
                "heading": 65,
                "detail": "High-roof sprinter with LoRa/LTE relay and capacity for 40% priority payload split.",
            },
            {
                "id": "HOSP-CENTRAL",
                "kind": "objective",
                "callsign": "HOSP-CENTRAL",
                "role": "Priority Delivery Target",
                "status": "FUEL CRITICAL (2h40m)",
                "x": 575,
                "y": 165,
                "detail": "Main trauma center awaiting cold-chain resupply and auxiliary fuel cells.",
            },
            {
                "id": "DEPOT-WEST",
                "kind": "objective",
                "callsign": "DEPOT-WEST",
                "role": "Shore-Power Staging Hub",
                "status": "POWERED // READY",
                "x": 150,
                "y": 145,
                "detail": "Backup generator yard where cargo can transfer to courier vans or recharge.",
            },
            {
                "id": "BRIDGE-NORTH",
                "kind": "tripwire",
                "callsign": "BRIDGE-NORTH",
                "role": "Single Viable River Crossing",
                "status": "OPEN // 1 LANE",
                "x": 385,
                "y": 105,
                "detail": "If traffic queue exceeds 300m here, heavy trucks cannot turn around cleanly.",
            },
        ],
    },
    {
        "id": "alpine_rescue",
        "code": "OP // ALPINE RESCUE",
        "title": "High-Altitude Search & Medevac Window",
        "threat_level": "CRITICAL",
        "window": "T-01:30:00",
        "sector": "SECTOR 12 // CREST BASIN",
        "brief": (
            "An emergency locator beacon triggered at 3,400m ahead of an incoming cloud deck. "
            "KESTREL-1 and KESTREL-2 are on foot while HELO-MED holds below the ridge."
        ),
        "default_prompt": (
            "Cloud ceiling is dropping toward SADDLE-PASS in 50 minutes and avalanche risk just rose on "
            "the east chute. Should KESTREL-1 traverse the upper ridge directly to BEACON-SITE, ascend "
            "with KESTREL-2 via the sheltered west spur, or trigger early hoist extraction at SADDLE-PASS?"
        ),
        "default_context": (
            "90 minutes of daylight left; HELO-MED cannot fly IMC above 3,100m; patient hypothermia "
            "risk rises sharply after 60 minutes."
        ),
        "terrain": [
            {
                "kind": "ridge",
                "d": "M 70,370 Q 210,230 355,210 T 650,95",
                "label": "CREST LINE 3400M",
                "lx": 330,
                "ly": 182,
            },
            {
                "kind": "ridge",
                "d": "M 45,270 Q 190,150 390,115 T 675,210",
            },
            {
                "kind": "road",
                "d": "M 115,375 L 265,305 L 360,215 L 545,145",
            },
        ],
        "routes": [
            {
                "id": "RTE-PRIMARY",
                "name": "West Spur Ascent",
                "kind": "primary",
                "points": [[140, 355], [260, 290], [360, 215], [545, 145]],
            },
            {
                "id": "RTE-FALLBACK",
                "name": "Saddle Medevac Extract",
                "kind": "fallback",
                "points": [[545, 145], [360, 215], [210, 210], [125, 165]],
            },
        ],
        "threats": [
            {
                "id": "THREAT-AVALANCHE",
                "label": "AVALANCHE CHUTE",
                "x": 475,
                "y": 270,
                "r": 65,
                "detail": "Unstable wind-slab on 38-degree east face; triggered by afternoon warming.",
            },
            {
                "id": "THREAT-CEILING",
                "label": "LOW CEILING",
                "x": 215,
                "y": 140,
                "r": 62,
                "detail": "Advancing stratus deck dropping visibility below VFR hoist minimums.",
            },
        ],
        "markers": [
            {
                "id": "KESTREL-1",
                "kind": "operative",
                "callsign": "KESTREL-1",
                "role": "Lead Alpine Medic Team",
                "status": "ASCENDING // 2950M",
                "x": 260,
                "y": 290,
                "heading": 42,
                "detail": "2-person ski mountaineer pair with thermal sled and trauma kit.",
            },
            {
                "id": "KESTREL-2",
                "kind": "operative",
                "callsign": "KESTREL-2",
                "role": "Technical Rope Support",
                "status": "STAGED // TRAILHEAD",
                "x": 140,
                "y": 355,
                "heading": 55,
                "detail": "Carrying heavy litters and avalanche probes; 35m behind KESTREL-1.",
            },
            {
                "id": "HELO-MED",
                "kind": "operative",
                "callsign": "HELO-MED",
                "role": "Air Ambulance Hoist",
                "status": "ORBIT // VALLEY",
                "x": 125,
                "y": 165,
                "heading": 110,
                "detail": "VFR-only twin-engine medevac; 55m fuel before mandatory valley refuel.",
            },
            {
                "id": "BEACON-SITE",
                "kind": "objective",
                "callsign": "BEACON-SITE",
                "role": "Distress Beacon Location",
                "status": "SIGNAL ACTIVE",
                "x": 545,
                "y": 145,
                "detail": "Confirmed GPS fix on north bench above the avalanche chute.",
            },
            {
                "id": "BASE-CAMP",
                "kind": "objective",
                "callsign": "BASE-CAMP",
                "role": "Warmed Ground Shelter",
                "status": "READY",
                "x": 115,
                "y": 395,
                "detail": "Heated ambulance staging area if air hoist is socked in.",
            },
            {
                "id": "SADDLE-PASS",
                "kind": "tripwire",
                "callsign": "SADDLE-PASS",
                "role": "Hoist & Weather Gate",
                "status": "CLEARING // MARGINAL",
                "x": 360,
                "y": 215,
                "detail": "Highest flat landing/hoist shelf below cloud deck; commit/abort gate at T+40m.",
            },
        ],
    },
    {
        "id": "shadow_audit",
        "code": "OP // SHADOW AUDIT",
        "title": "Facility & Network Incident Containment (Tabletop)",
        "threat_level": "HIGH",
        "window": "T-00:45:00",
        "sector": "SITE-02 // CORE CAMPUS",
        "brief": (
            "Blue-team tabletop exercise: anomalous east-west telemetry appeared in Server Rack B "
            "simultaneously with an unscheduled badge fault at the East Gate."
        ),
        "default_prompt": (
            "Rack-B telemetry shows unauthorized lateral scanning toward CORE-VAULT while East Gate "
            "camera feed dropped offline. Should CYBER-2 sever the trunk to ISOLATION-NET immediately "
            "(risking production downtime), shadow-log for 15 minutes while SENTINEL-1 secures BADGE-AIRLOCK, "
            "or execute full site lockdown?"
        ),
        "default_context": (
            "Tabletop blue-team incident response; SLA penalty triggers if production goes dark >20m; "
            "evidence preservation required for post-incident forensics."
        ),
        "terrain": [
            {
                "kind": "compound",
                "d": "M 110,80 L 610,80 L 610,380 L 110,380 Z M 310,80 L 310,380 M 110,230 L 610,230",
                "label": "CAMPUS PERIMETER",
                "lx": 175,
                "ly": 100,
            },
        ],
        "routes": [
            {
                "id": "RTE-PRIMARY",
                "name": "Containment Sweep",
                "kind": "primary",
                "points": [[165, 310], [310, 230], [490, 155]],
            },
            {
                "id": "RTE-FALLBACK",
                "name": "Airgap Cutover",
                "kind": "fallback",
                "points": [[490, 155], [490, 315], [175, 155]],
            },
        ],
        "threats": [
            {
                "id": "THREAT-RACK",
                "label": "ANOMALY RACK-B",
                "x": 430,
                "y": 155,
                "r": 58,
                "detail": "Elevated lateral SMB/SSH bursts originating from staging subnet.",
            },
            {
                "id": "THREAT-GATE",
                "label": "EAST GATE BLIND",
                "x": 585,
                "y": 295,
                "r": 52,
                "detail": "Physical perimeter sensor offline; maintenance ticket unverified.",
            },
        ],
        "markers": [
            {
                "id": "SENTINEL-1",
                "kind": "operative",
                "callsign": "SENTINEL-1",
                "role": "Physical Security Lead",
                "status": "DISPATCHED",
                "x": 165,
                "y": 310,
                "heading": 40,
                "detail": "2-guard response team moving to verify East Gate sensor fault.",
            },
            {
                "id": "CYBER-2",
                "kind": "operative",
                "callsign": "CYBER-2",
                "role": "SOC Incident Lead",
                "status": "TRIAGING // NOC",
                "x": 205,
                "y": 155,
                "heading": 90,
                "detail": "Capturing PCAP mirror from Rack-B switch before deciding on port isolation.",
            },
            {
                "id": "GATE-OPS",
                "kind": "operative",
                "callsign": "GATE-OPS",
                "role": "Access Control Desk",
                "status": "MONITORING",
                "x": 520,
                "y": 325,
                "heading": 330,
                "detail": "Ready to freeze badge group tokens campus-wide on command.",
            },
            {
                "id": "CORE-VAULT",
                "kind": "objective",
                "callsign": "CORE-VAULT",
                "role": "Primary Data & Key Cluster",
                "status": "PROTECTED",
                "x": 490,
                "y": 155,
                "detail": "Crown-jewel signing cluster; zero anomalous sessions observed so far.",
            },
            {
                "id": "ISOLATION-NET",
                "kind": "objective",
                "callsign": "ISOLATION-NET",
                "role": "Quarantine VLAN Sinkhole",
                "status": "ARMED",
                "x": 175,
                "y": 155,
                "detail": "One-command BGP/VLAN quarantine preserving memory snapshots.",
            },
            {
                "id": "BADGE-AIRLOCK",
                "kind": "tripwire",
                "callsign": "BADGE-AIRLOCK",
                "role": "Core Hallway Mantrap",
                "status": "LOCKED // AUDIT",
                "x": 310,
                "y": 230,
                "detail": "Any unescorted badge event here triggers immediate hard airgap.",
            },
        ],
    },
]


def get_mission(mission_id: str) -> dict[str, Any] | None:
    """Return a mission preset dictionary by ID."""
    for mission in MISSIONS:
        if mission["id"] == mission_id:
            return mission
    return None


def format_map_picture(map_state: dict[str, Any] | None) -> str:
    """Serialize live frontend tactical map state into a concise text picture for the LLM."""
    if not isinstance(map_state, dict) or not map_state:
        return ""

    mission_id = str(map_state.get("mission_id") or "")
    mission = get_mission(mission_id)
    code = str(map_state.get("code") or (mission["code"] if mission else "CUSTOM OPS"))
    sector = str(map_state.get("sector") or (mission["sector"] if mission else "UNSPECIFIED SECTOR"))
    threat_level = str(map_state.get("threat_level") or (mission["threat_level"] if mission else "UNKNOWN"))
    window = str(map_state.get("window") or (mission["window"] if mission else "UNSPECIFIED"))

    lines = [
        f"LIVE TACTICAL MAP PICTURE ({code} | {sector} | Threat: {threat_level} | Window: {window}):"
    ]

    markers = map_state.get("markers")
    if not isinstance(markers, list) and mission:
        markers = mission["markers"]
    if isinstance(markers, list) and markers:
        lines.append("Plotted Assets & Nodes:")
        for m in markers:
            if not isinstance(m, dict):
                continue
            callsign = str(m.get("callsign") or m.get("id") or "UNIT")
            kind = str(m.get("kind") or "marker").upper()
            x = float(m.get("x") or 0)
            y = float(m.get("y") or 0)
            grid = str(m.get("grid") or coords_to_grid(x, y))
            status = str(m.get("status") or "ACTIVE")
            role = str(m.get("role") or "")
            tag = " [USER-PLACED]" if m.get("custom") else ""
            role_part = f" ({role})" if role else ""
            lines.append(f"- [{kind}] {callsign}{role_part} @ Grid {grid} — {status}{tag}")

    threats = map_state.get("threats")
    if not isinstance(threats, list) and mission:
        threats = mission["threats"]
    if isinstance(threats, list) and threats:
        lines.append("Active Threat Zones:")
        for t in threats:
            if not isinstance(t, dict):
                continue
            label = str(t.get("label") or t.get("id") or "THREAT")
            x = float(t.get("x") or 0)
            y = float(t.get("y") or 0)
            grid = str(t.get("grid") or coords_to_grid(x, y))
            detail = str(t.get("detail") or "")
            lines.append(f"- {label} centered @ Grid {grid}" + (f": {detail}" if detail else ""))

    routes = map_state.get("routes")
    if not isinstance(routes, list) and mission:
        routes = mission["routes"]
    if isinstance(routes, list) and routes:
        route_summaries = []
        for r in routes:
            if not isinstance(r, dict):
                continue
            pts = r.get("points") or []
            grids = " -> ".join(coords_to_grid(float(p[0]), float(p[1])) for p in pts if isinstance(p, (list, tuple)) and len(p) >= 2)
            route_summaries.append(f"{r.get('name', r.get('id', 'Route'))} ({r.get('kind', 'route')}): {grids}")
        if route_summaries:
            lines.append("Plotted Routes: " + " | ".join(route_summaries))

    selected = str(map_state.get("selected_id") or "").strip()
    if selected:
        lines.append(f"Operator Focused Asset: {selected}")

    return "\n".join(lines)
