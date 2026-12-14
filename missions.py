"""Public safety, emergency dispatch, field-care, and analytical tabletop presets and map formatter for GRIDLINE."""

from __future__ import annotations

from typing import Any

MAP_WIDTH = 720
MAP_HEIGHT = 460
GRID_COLS = ["A", "B", "C", "D", "E", "F", "G", "H"]
GRID_ROWS = 6


def coords_to_grid(x: float, y: float) -> str:
    """Convert SVG map coordinates (0..720, 0..460) into dispatch grid ref A1-H6."""
    col_idx = max(0, min(len(GRID_COLS) - 1, int(x / (MAP_WIDTH / len(GRID_COLS)))))
    row_idx = max(0, min(GRID_ROWS - 1, int(y / (MAP_HEIGHT / GRID_ROWS))))
    return f"{GRID_COLS[col_idx]}{row_idx + 1}"


MISSIONS: list[dict[str, Any]] = [
    {
        "id": "maritime_sar",
        "code": "INC // MARITIME RESCUE",
        "title": "Harbor Patrol & Coast Guard Search & Rescue",
        "priority_level": "PRIORITY 1",
        "window": "T-02:15:00",
        "sector": "HARBOR SECTOR 04 // NORTH BREAKWATER",
        "brief": (
            "A disabled fishing vessel reported two crew needing medical evaluation before storm landfall. "
            "Dense fog degrades visibility along the outer channel while a squall line approaches PIER-MEDICAL."
        ),
        "default_prompt": (
            "Dense fog covers Sector D3-E4 along the outer channel while a squall line is advancing toward "
            "PIER-MEDICAL from the southeast. Should RESCUE-1 and CG-BOAT-4 bring the patients straight to "
            "PIER-MEDICAL, divert north past BUOY-NORTH to COVE-SHELTER with SHORE-EMS meeting them "
            "overland, or stabilize aboard until the squall passes? Map out failure modes and abort gates."
        ),
        "default_context": (
            "Maritime SAR dispatch; daylight window 2h 15m; VHF Channel 16 intermittently shadowed by headland; "
            "CG-BOAT-4 has 45m fuel reserve; SHORE-EMS ambulance staged and ready."
        ),
        "terrain": [
            {
                "kind": "water",
                "d": "M 0,295 C 140,280 250,315 390,305 C 520,295 620,335 720,320 L 720,460 L 0,460 Z",
                "label": "OUTER HARBOR",
                "lx": 530,
                "ly": 438,
            },
            {
                "kind": "ridge",
                "d": "M 40,120 Q 170,65 310,115 T 640,85",
                "label": "COASTAL ROAD",
                "lx": 185,
                "ly": 82,
            },
            {
                "kind": "road",
                "d": "M 95,215 L 285,205 L 430,270 L 520,300",
            },
        ],
        "routes": [
            {
                "id": "RTE-PRIMARY",
                "name": "Channel Direct to Pier",
                "kind": "primary",
                "points": [[125, 225], [270, 210], [395, 260], [500, 305]],
            },
            {
                "id": "RTE-FALLBACK",
                "name": "North Buoy Shelter Route",
                "kind": "fallback",
                "points": [[125, 225], [220, 145], [385, 130], [555, 115]],
            },
        ],
        "hazards": [
            {
                "id": "HAZ-FOG",
                "label": "FOG BANK",
                "x": 355,
                "y": 245,
                "r": 70,
                "detail": "Visibility under 150m; requires radar-assisted slow speed and VHF check-ins.",
            },
            {
                "id": "HAZ-SQUALL",
                "label": "SQUALL LINE",
                "x": 615,
                "y": 365,
                "r": 56,
                "detail": "28-kt gusts and 2.5m swell advancing NW; pier docking becomes unsafe in ~50m.",
            },
        ],
        "markers": [
            {
                "id": "RESCUE-1",
                "kind": "unit",
                "callsign": "RESCUE-1",
                "role": "Harbor Patrol Rescue Boat",
                "status": "EN ROUTE // TOWING",
                "x": 125,
                "y": 225,
                "heading": 78,
                "detail": "6m rigid-hull rescue craft with paramedic aboard and marine radar.",
            },
            {
                "id": "CG-BOAT-4",
                "kind": "unit",
                "callsign": "CG-BOAT-4",
                "role": "Coast Guard Response Vessel",
                "status": "ON STATION // ESCORT",
                "x": 235,
                "y": 150,
                "heading": 115,
                "detail": "45-foot motor lifeboat monitoring north channel weather and providing radar relay.",
            },
            {
                "id": "SHORE-EMS",
                "kind": "unit",
                "callsign": "SHORE-EMS",
                "role": "Coastal Ambulance Unit",
                "status": "STAGED // STANDBY",
                "x": 465,
                "y": 370,
                "heading": 15,
                "detail": "ALS ambulance ready to meet patient at either PIER-MEDICAL or drive 12m to COVE-SHELTER.",
            },
            {
                "id": "PIER-MEDICAL",
                "kind": "station",
                "callsign": "PIER-MEDICAL",
                "role": "Primary Harbor EMS Dock",
                "status": "OPEN // SWELL RISING",
                "x": 500,
                "y": 305,
                "detail": "Ambulance-accessible floating dock; exposed to SE squall swell after T+50m.",
            },
            {
                "id": "COVE-SHELTER",
                "kind": "station",
                "callsign": "COVE-SHELTER",
                "role": "Protected Leeward Boat Ramp",
                "status": "CALM // READY",
                "x": 555,
                "y": 115,
                "detail": "Sheltered municipal ramp with heated warming bay and paved ambulance turnout.",
            },
            {
                "id": "BUOY-NORTH",
                "kind": "checkpoint",
                "callsign": "BUOY-NORTH",
                "role": "Channel Weather Decision Gate",
                "status": "ACTIVE",
                "x": 385,
                "y": 130,
                "detail": "Sea-state check point; if gusts exceed 25 kt here, divert to COVE-SHELTER.",
            },
        ],
    },
    {
        "id": "ems_fire_dispatch",
        "code": "INC // FIRE, EMS & POLICE",
        "title": "Multi-Unit Fire, Ambulance & Police Corridor",
        "priority_level": "HIGH",
        "window": "T-03:00:00",
        "sector": "METRO DISTRICT 09 // RIVER CORRIDOR",
        "brief": (
            "A transformer fire closed the South Bridge while MEDIC-07 needs rapid transport to ST-JUDE-ER "
            "and ENGINE-14 plus PD-TRAFFIC-2 manage detours around the smoke plume."
        ),
        "default_prompt": (
            "South Bridge is closed by utility crews and traffic is backing up around SMOKE PLUME in "
            "Grid F4. Should MEDIC-07 route north across BRIDGE-NORTH under PD-TRAFFIC-2 escort, stage at "
            "STAGING-WEST for a hospital-based helicopter transfer, or hold until ENGINE-14 clears the lane?"
        ),
        "default_context": (
            "Fire, EMS, and police joint dispatch; patient stable but requires ER care within 45 minutes; "
            "ladder trucks require wide-turn arterial roads."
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
                "name": "North Bridge EMS Priority",
                "kind": "primary",
                "points": [[135, 325], [210, 105], [385, 105], [575, 165]],
            },
            {
                "id": "RTE-FALLBACK",
                "name": "West Staging Bypass",
                "kind": "fallback",
                "points": [[135, 325], [150, 145], [275, 195], [385, 105]],
            },
        ],
        "hazards": [
            {
                "id": "HAZ-BRIDGE",
                "label": "BRIDGE-CLOSED",
                "x": 385,
                "y": 325,
                "r": 54,
                "detail": "Downed utility lines and stalled commercial truck blocking all eastbound lanes.",
            },
            {
                "id": "HAZ-SMOKE",
                "label": "SMOKE PLUME",
                "x": 495,
                "y": 270,
                "r": 60,
                "detail": "Heavy electrical smoke drifting NE; requires SCBA gear and traffic detour.",
            },
        ],
        "markers": [
            {
                "id": "MEDIC-07",
                "kind": "unit",
                "callsign": "MEDIC-07",
                "role": "ALS Ambulance Unit",
                "status": "TRANSPORTING",
                "x": 135,
                "y": 325,
                "heading": 45,
                "detail": "Paramedic crew with monitored cardiac patient; 40m transport window.",
            },
            {
                "id": "PD-TRAFFIC-2",
                "kind": "unit",
                "callsign": "PD-TRAFFIC-2",
                "role": "Police Traffic Control Cruiser",
                "status": "CLEARING // NORTH SPAN",
                "x": 325,
                "y": 115,
                "heading": 90,
                "detail": "Holding civilian traffic at BRIDGE-NORTH to open emergency lane.",
            },
            {
                "id": "ENGINE-14",
                "kind": "unit",
                "callsign": "ENGINE-14",
                "role": "Fire Suppression & Hazmat",
                "status": "ON SCENE // CONTAINING",
                "x": 245,
                "y": 215,
                "heading": 65,
                "detail": "Managing transformer perimeter and monitoring air quality near SMOKE PLUME.",
            },
            {
                "id": "ST-JUDE-ER",
                "kind": "station",
                "callsign": "ST-JUDE-ER",
                "role": "Receiving Trauma Hospital",
                "status": "READY // BAY 2",
                "x": 575,
                "y": 165,
                "detail": "Level-1 trauma center cleared for immediate ambulance offload.",
            },
            {
                "id": "STAGING-WEST",
                "kind": "station",
                "callsign": "STAGING-WEST",
                "role": "Fire & EMS Staging Lot",
                "status": "CLEAR // POWERED",
                "x": 150,
                "y": 145,
                "detail": "Clear municipal parking lot with helipad space if ground bridges stall.",
            },
            {
                "id": "BRIDGE-NORTH",
                "kind": "checkpoint",
                "callsign": "BRIDGE-NORTH",
                "role": "Priority River Crossing",
                "status": "OPEN // 1 LANE",
                "x": 385,
                "y": 105,
                "detail": "Controlled by PD-TRAFFIC-2; if queue locks up here, divert to helipad transfer.",
            },
        ],
    },
    {
        "id": "home_care_storm",
        "code": "INC // HOME CARE & SOCIAL WORK",
        "title": "Home Health & Social Worker Storm Outreach",
        "priority_level": "HIGH",
        "window": "T-01:45:00",
        "sector": "COUNTY ZONE 07 // RIDGE & CREEK",
        "brief": (
            "An ice storm knocked out neighborhood power, putting home-bound oxygen patients and elderly "
            "clients at risk. NURSE-01, SW-TEAM-2, and VAN-RELIEF must coordinate wellness checks and transfers."
        ),
        "default_prompt": (
            "POWER OUTAGE hit Ridge District and BLACK ICE HILL is slowing vehicles. Should NURSE-01 push "
            "with chains to CLIENT-RIDGE first for oxygen battery swap while SW-TEAM-2 checks downtown seniors, "
            "or bring VAN-RELIEF via CREEK-CROSSING to evacuate high-risk clients to COMMUNITY-HUB?"
        ),
        "default_context": (
            "Home health nursing & municipal social work dispatch; 90m until sunset; 3 clients on backup "
            "oxygen concentrators (~2h remaining); warm shelter open at COMMUNITY-HUB."
        ),
        "terrain": [
            {
                "kind": "ridge",
                "d": "M 70,370 Q 210,230 355,210 T 650,95",
                "label": "RIDGE ROAD",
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
                "name": "Creek Road Plowed Route",
                "kind": "primary",
                "points": [[140, 355], [260, 290], [360, 215], [545, 145]],
            },
            {
                "id": "RTE-FALLBACK",
                "name": "Shelter Shuttle Loop",
                "kind": "fallback",
                "points": [[545, 145], [360, 215], [210, 210], [125, 165]],
            },
        ],
        "hazards": [
            {
                "id": "HAZ-ICE",
                "label": "BLACK ICE HILL",
                "x": 475,
                "y": 270,
                "r": 62,
                "detail": "Steep 9% grade unsalted; AWD with tire chains required.",
            },
            {
                "id": "HAZ-OUTAGE",
                "label": "POWER OUTAGE",
                "x": 215,
                "y": 140,
                "r": 58,
                "detail": "Grid outage affecting home medical devices and residential heating.",
            },
        ],
        "markers": [
            {
                "id": "NURSE-01",
                "kind": "unit",
                "callsign": "NURSE-01",
                "role": "Visiting Home Health RN",
                "status": "EN ROUTE // AWD + CHAINS",
                "x": 260,
                "y": 290,
                "heading": 42,
                "detail": "Carrying 4 portable oxygen tanks, thermal blankets, and vitals kit.",
            },
            {
                "id": "SW-TEAM-2",
                "kind": "unit",
                "callsign": "SW-TEAM-2",
                "role": "Social Worker Outreach Pair",
                "status": "WELLNESS CHECKS",
                "x": 140,
                "y": 355,
                "heading": 55,
                "detail": "Coordinating client family notifications, medications, and shelter intake.",
            },
            {
                "id": "VAN-RELIEF",
                "kind": "unit",
                "callsign": "VAN-RELIEF",
                "role": "Wheelchair Accessible Shuttle",
                "status": "WARMING // READY",
                "x": 125,
                "y": 165,
                "heading": 110,
                "detail": "Heated ADA van with 6 passenger seats and 2 wheelchair tie-downs.",
            },
            {
                "id": "CLIENT-RIDGE",
                "kind": "station",
                "callsign": "CLIENT-RIDGE",
                "role": "High-Priority Home Care Cluster",
                "status": "O2 BATTERY LOW (2h)",
                "x": 545,
                "y": 145,
                "detail": "Three elderly residents on home oxygen; priority wellness and power check.",
            },
            {
                "id": "COMMUNITY-HUB",
                "kind": "station",
                "callsign": "COMMUNITY-HUB",
                "role": "Heated Warming & Medical Shelter",
                "status": "GENERATOR ON // OPEN",
                "x": 115,
                "y": 395,
                "detail": "Backup-powered community center staffed by municipal social services.",
            },
            {
                "id": "CREEK-CROSSING",
                "kind": "checkpoint",
                "callsign": "CREEK-CROSSING",
                "role": "Road Plow & Traction Check",
                "status": "PASSABLE // CAUTION",
                "x": 360,
                "y": 215,
                "detail": "Decision point: if county plow hasn't salted above here, turn back non-chain vans.",
            },
        ],
    },
    {
        "id": "wildfire_evac",
        "code": "INC // WILDFIRE & EVACUATION",
        "title": "Fire Dept, Police & Social Care Assisted Evacuation",
        "priority_level": "CRITICAL",
        "window": "T-00:45:00",
        "sector": "VALLEY ZONE 02 // OAK CANYON",
        "brief": (
            "Brush fire crossed the east ridge near an assisted-living facility. Fire engines, police "
            "traffic units, and social-service transport must evacuate residents cleanly before smoke closes CANYON-GATE."
        ),
        "default_prompt": (
            "FIRE FRONT is spotting toward Oakridge Care Home while ROAD DEBRIS slowed traffic on the east spur. "
            "Should PD-EVAC-5 lock down inbound traffic at CANYON-GATE immediately while BRUSH-22 holds the "
            "line and SW-WELLNESS evacuates residents to REC-SHELTER, or shelter-in-place in the sprinkler wing?"
        ),
        "default_context": (
            "Joint Fire/Police/Social Services emergency; 18 assisted-living residents (6 non-ambulatory); "
            "45-minute safe road window before heavy ember cast."
        ),
        "terrain": [
            {
                "kind": "compound",
                "d": "M 110,80 L 610,80 L 610,380 L 110,380 Z M 310,80 L 310,380 M 110,230 L 610,230",
                "label": "OAKRIDGE CARE CAMPUS",
                "lx": 150,
                "ly": 100,
            },
        ],
        "routes": [
            {
                "id": "RTE-PRIMARY",
                "name": "West Canyon Evac Corridor",
                "kind": "primary",
                "points": [[490, 155], [310, 230], [165, 310]],
            },
            {
                "id": "RTE-FALLBACK",
                "name": "Sprinkler Wing Transfer",
                "kind": "fallback",
                "points": [[490, 155], [490, 315], [175, 155]],
            },
        ],
        "hazards": [
            {
                "id": "HAZ-FIRE",
                "label": "FIRE FRONT",
                "x": 545,
                "y": 145,
                "r": 56,
                "detail": "Fast-moving brush fire 600m east of facility with wind-driven embers.",
            },
            {
                "id": "HAZ-DEBRIS",
                "label": "ROAD DEBRIS",
                "x": 565,
                "y": 300,
                "r": 50,
                "detail": "Downed tree limbs blocking the east service driveway.",
            },
        ],
        "markers": [
            {
                "id": "BRUSH-22",
                "kind": "unit",
                "callsign": "BRUSH-22",
                "role": "Wildland Fire Engine",
                "status": "STRUCTURE DEFENSE",
                "x": 450,
                "y": 175,
                "heading": 60,
                "detail": "Protecting east perimeter and wetting down roof line near Oakridge Care.",
            },
            {
                "id": "PD-EVAC-5",
                "kind": "unit",
                "callsign": "PD-EVAC-5",
                "role": "Police Evacuation & Traffic Unit",
                "status": "CONTROLLING GATE",
                "x": 235,
                "y": 265,
                "heading": 225,
                "detail": "Clearing outbound evacuation lane and blocking non-emergency inbound vehicles.",
            },
            {
                "id": "SW-WELLNESS",
                "kind": "unit",
                "callsign": "SW-WELLNESS",
                "role": "Social Services & Care Transport",
                "status": "LOADING RESIDENTS",
                "x": 385,
                "y": 195,
                "heading": 240,
                "detail": "Coordinating medical charts, wheelchairs, and 2 paratransit buses.",
            },
            {
                "id": "REC-SHELTER",
                "kind": "station",
                "callsign": "REC-SHELTER",
                "role": "Municipal Red Cross / Care Shelter",
                "status": "STAFFED // READY",
                "x": 165,
                "y": 310,
                "detail": "School gym outside smoke plume with nursing cots and backup generators.",
            },
            {
                "id": "HYDRANT-MAIN",
                "kind": "station",
                "callsign": "HYDRANT-MAIN",
                "role": "High-Pressure Water Supply",
                "status": "ACTIVE // 90 PSI",
                "x": 175,
                "y": 155,
                "detail": "Primary municipal main feeding campus sprinkler system and tender refill.",
            },
            {
                "id": "CANYON-GATE",
                "kind": "checkpoint",
                "callsign": "CANYON-GATE",
                "role": "Evacuation Cutoff Gate",
                "status": "OPEN // MONITORED",
                "x": 310,
                "y": 230,
                "detail": "If visibility drops below 30m here, halt bus departure and shelter in sprinkler wing.",
            },
        ],
    },
    {
        "id": "maritime_iw_osint",
        "code": "INC // MARITIME I&W ANALYSIS",
        "title": "Subsea Cable Corridor & AIS Anomaly Assessment (Tabletop)",
        "priority_level": "HIGH",
        "window": "T-01:30:00",
        "sector": "COASTAL CORRIDOR 06 // SUBSEA TRUNK",
        "brief": (
            "Coastal radar detected an unidentified bulk carrier drifting at 2 knots inside the subsea "
            "fiber cable protection zone 35 minutes after its AIS transponder went silent. Analysts must "
            "weigh competing hypotheses (mechanical drift, weather sheltering, or anchor drag) before recommending action."
        ),
        "default_prompt": (
            "An AIS-DARK TRACK has slowed to 2 knots over the subsea fiber trunk in Grid F4 while a RAIN SQUALL "
            "degrades coastal radar returns from RADAR-OPS. Compare three competing hypotheses (equipment fault/"
            "weather drift, commercial fishing/anchoring error, or deliberate anchor drag), grade source confidence "
            "(A1-F6), and map out whether to maintain passive sensor collection, dispatch PATROL-7 past CORRIDOR-GATE "
            "for a VHF hail and visual check, or trigger a preventive traffic shift with CABLE-NOC and PORT-AUTH."
        ),
        "default_context": (
            "Air-gapped maritime domain awareness & OSINT tabletop drill; CABLE-NOC currently reports zero optical "
            "attenuation at CABLE-LANDING; commercial satellite SAR pass due in 55 minutes; VHF Channel 16 clear; "
            "preventive telecom reroute adds 14ms latency for regional customers."
        ),
        "terrain": [
            {
                "kind": "water",
                "d": "M 0,185 C 160,170 290,210 420,165 C 530,130 620,145 720,125 L 720,460 L 0,460 Z",
                "label": "OFFSHORE CABLE CORRIDOR",
                "lx": 475,
                "ly": 438,
            },
            {
                "kind": "ridge",
                "d": "M 140,175 Q 275,235 430,295 T 670,355",
                "label": "SUBSEA FIBER TRUNK",
                "lx": 445,
                "ly": 322,
            },
            {
                "kind": "road",
                "d": "M 95,110 L 140,175 L 320,115",
            },
        ],
        "routes": [
            {
                "id": "RTE-PRIMARY",
                "name": "Coast Guard VHF & Visual Check",
                "kind": "primary",
                "points": [[215, 285], [370, 275], [455, 295]],
            },
            {
                "id": "RTE-FALLBACK",
                "name": "Stand-Off Sensor & Cable Reroute",
                "kind": "fallback",
                "points": [[215, 285], [275, 235], [140, 175]],
            },
        ],
        "hazards": [
            {
                "id": "HAZ-AIS-DARK",
                "label": "AIS-DARK TRACK",
                "x": 455,
                "y": 295,
                "r": 60,
                "detail": "Bulk carrier AIS signal went silent 35m ago; coastal radar shows 2-kt loiter near subsea trunk.",
            },
            {
                "id": "HAZ-SQUALL",
                "label": "RAIN SQUALL",
                "x": 575,
                "y": 205,
                "r": 54,
                "detail": "Heavy convective rain band degrading coastal X-band radar clarity and optical verification.",
            },
        ],
        "markers": [
            {
                "id": "PATROL-7",
                "kind": "unit",
                "callsign": "PATROL-7",
                "role": "Coast Guard Maritime Patrol",
                "status": "ON STATION // 18 NM WEST",
                "x": 215,
                "y": 285,
                "heading": 70,
                "detail": "Patrol cutter able to reach CORRIDOR-GATE in 22m for VHF hail and visual hull/anchor inspection.",
            },
            {
                "id": "RADAR-OPS",
                "kind": "unit",
                "callsign": "RADAR-OPS",
                "role": "Coastal Radar & AIS Watch Desk",
                "status": "TRACKING // B2 SIGNAL",
                "x": 320,
                "y": 115,
                "heading": 150,
                "detail": "Shore X-band radar plus open-source AIS feed; tracking slow drift inside Grid F4.",
            },
            {
                "id": "CABLE-NOC",
                "kind": "unit",
                "callsign": "CABLE-NOC",
                "role": "Subsea Telecom Network Operations",
                "status": "MONITORING // NO FAULT",
                "x": 185,
                "y": 110,
                "heading": 135,
                "detail": "Can preemptively shift priority traffic to southern redundant trunk in 10m if risk escalates.",
            },
            {
                "id": "CABLE-LANDING",
                "kind": "station",
                "callsign": "CABLE-LANDING",
                "role": "Coastal Fiber Landing Station",
                "status": "NOMINAL // 40% CAPACITY",
                "x": 140,
                "y": 175,
                "detail": "Shore termination for subsea fiber trunk; optical line telemetry currently clean.",
            },
            {
                "id": "PORT-AUTH",
                "kind": "station",
                "callsign": "PORT-AUTH",
                "role": "Port Authority Harbor Master",
                "status": "OPEN // VHF WATCH",
                "x": 95,
                "y": 110,
                "detail": "Holds regional vessel manifests, tug logs, and mariner safety broadcast authority.",
            },
            {
                "id": "CORRIDOR-GATE",
                "kind": "checkpoint",
                "callsign": "CORRIDOR-GATE",
                "role": "3 nm Cable Protection Zone Boundary",
                "status": "MONITORED // I&W GATE",
                "x": 370,
                "y": 275,
                "detail": "Indications & Warning decision line: cross for VHF/visual verification if loiter persists past T+20m.",
            },
        ],
    },
]


def get_mission(mission_id: str) -> dict[str, Any] | None:
    """Return a scenario preset dictionary by ID."""
    for mission in MISSIONS:
        if mission["id"] == mission_id:
            return mission
    return None


def format_map_picture(map_state: dict[str, Any] | None) -> str:
    """Serialize live frontend dispatch map state into a concise text picture for the LLM."""
    if not isinstance(map_state, dict) or not map_state:
        return ""

    mission_id = str(map_state.get("mission_id") or "")
    mission = get_mission(mission_id)
    code = str(map_state.get("code") or (mission["code"] if mission else "CUSTOM DISPATCH"))
    sector = str(map_state.get("sector") or (mission["sector"] if mission else "UNSPECIFIED SECTOR"))
    priority_level = str(
        map_state.get("priority_level") or (mission["priority_level"] if mission else "STANDARD")
    )
    window = str(map_state.get("window") or (mission["window"] if mission else "UNSPECIFIED"))

    lines = [
        f"LIVE DISPATCH MAP PICTURE ({code} | {sector} | Priority: {priority_level} | Window: {window}):"
    ]

    markers = map_state.get("markers")
    if not isinstance(markers, list) and mission:
        markers = mission["markers"]
    if isinstance(markers, list) and markers:
        lines.append("Active Field Units & Stations:")
        for m in markers:
            if not isinstance(m, dict):
                continue
            callsign = str(m.get("callsign") or m.get("id") or "UNIT")
            kind = str(m.get("kind") or "unit").upper()
            x = float(m.get("x") or 0)
            y = float(m.get("y") or 0)
            grid = str(m.get("grid") or coords_to_grid(x, y))
            status = str(m.get("status") or "ACTIVE")
            role = str(m.get("role") or "")
            tag = " [USER-PLACED]" if m.get("custom") else ""
            role_part = f" ({role})" if role else ""
            lines.append(f"- [{kind}] {callsign}{role_part} @ Grid {grid} — {status}{tag}")

    hazards = map_state.get("hazards")
    if not isinstance(hazards, list) and mission:
        hazards = mission["hazards"]
    if isinstance(hazards, list) and hazards:
        lines.append("Active Hazard Zones:")
        for h in hazards:
            if not isinstance(h, dict):
                continue
            label = str(h.get("label") or h.get("id") or "HAZARD")
            x = float(h.get("x") or 0)
            y = float(h.get("y") or 0)
            grid = str(h.get("grid") or coords_to_grid(x, y))
            detail = str(h.get("detail") or "")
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
            grids = " -> ".join(
                coords_to_grid(float(p[0]), float(p[1]))
                for p in pts
                if isinstance(p, (list, tuple)) and len(p) >= 2
            )
            route_summaries.append(f"{r.get('name', r.get('id', 'Route'))} ({r.get('kind', 'route')}): {grids}")
        if route_summaries:
            lines.append("Plotted Routes: " + " | ".join(route_summaries))

    selected = str(map_state.get("selected_id") or "").strip()
    if selected:
        lines.append(f"Dispatcher Focused Unit: {selected}")

    return "\n".join(lines)
