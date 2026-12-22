![GRIDLINE — Offline Decision Workbench](docs/cover-gridline.png)

# GRIDLINE // Field Dispatch & Incident Workbench

**Offline, zero-dependency local LLM decision-tree workbench, structured risk pre-mortem engine, and interactive dispatch map for maritime rescue, fire departments, EMS/ambulances, police, social workers, and home-care field teams.**

Instead of letting a small local model (`4B`–`12B`) rush into a single shallow answer, **GRIDLINE** structures multi-pass decision support—framing constraints, running safety and risk pre-mortems, and compiling explicit `IF <signal> -> <action>` contingency branches—while syncing a live field dispatch map directly into the model's context.

> **Intended Use & Scope:** **Decision support for training and tabletop use. Not validated for live dispatch. Humans decide.** GRIDLINE is built strictly as a civilian **emergency response, public safety, and community field-care tabletop workbench** (for Coast Guard / harbor search & rescue drills, municipal fire & EMS exercises, police traffic & evacuation training, visiting nurses, and social-service outreach). It runs 100% locally offline so instructors and planners can evaluate routing, weather windows, and resource trade-offs with zero cloud data leakage.

---

## How Decision Trees Are Generated (`INC // FIRE, EMS & POLICE`)

When **Attach Map** is enabled, GRIDLINE serializes every plotted unit, station, checkpoint, hazard zone, and route (`A1`–`H6`) into the prompt and runs a structured multi-pass pipeline:

1. **Map Sync & Framing (Pass 1):** Extracts the objective, hard constraints, unknowns, and distinct options—each stress-tested with a **safety & risk pre-mortem** ("assume this route failed—what broke and what is the early-warning checkpoint?").
2. **Comparison Matrix & Branching Synthesis (Pass 2 / Fast):** Streams a side-by-side comparison table and explicit **`IF <observable signal> -> <action>`** contingency cards, automatically turning unit callsigns (`MEDIC-07`, `PD-TRAFFIC-2`, `BRIDGE-NORTH`, `ST-JUDE-ER`) into clickable links that highlight that asset on the map.
3. **Isolated Per-Option Stress Tests (Pass 3 / Deep):** Runs a separate isolated safety pre-mortem on each individual option before synthesizing the final matrix and branching rules.

![GRIDLINE Fire, EMS & Police Decision Tree Generation](docs/ui-decision-tree.png)

### One-Shot vs. Multi-Pass on the Same Prompt (`qwen3:8b`)

| Approach | Output on `INC // FIRE, EMS & POLICE` Bridge-Closure Prompt |
| :--- | :--- |
| **Standard One-Shot** | *"Route MEDIC-07 across BRIDGE-NORTH with PD-TRAFFIC-2 escorting traffic to reach ST-JUDE-ER. Monitor the smoke plume and adjust if conditions worsen."* (No queue cutoff, no fallback plan, no reversibility check.) |
| **GRIDLINE Multi-Pass** | Compares `OPT-1` (North Bridge, High reversibility before `E2`) vs. `OPT-2` (`STAGING-WEST` airlift) in a table + emits `IF BRIDGE-NORTH queue > 300m -> Divert MEDIC-07 to STAGING-WEST (B2)` + asks whether `PD-TRAFFIC-2` has physically locked outbound lanes yet. |

---

## Live Dispatch Scenarios

### Maritime Search & Rescue (`INC // MARITIME RESCUE`)
Every prompt can attach the live SVG map picture (plotted units, receiving stations, checkpoints, hazard zones, grid references `A1`–`H6`, routes, and any dispatcher-dropped waypoints). Unit callsigns returned in the model's analysis become clickable pills that highlight and inspect that unit on the map.

![GRIDLINE Maritime Rescue Dispatch](docs/ui-command-center.png)

### Home Health & Social Worker Outreach (`INC // HOME CARE & SOCIAL WORK`)
Coordinate visiting nurses, social-worker wellness checks, and accessible shuttle vans during winter power outages or road closures.

![GRIDLINE Home Care & Social Work Dispatch](docs/ui-home-care.png)

---

## Intelligence Agencies & Air-Gapped Analytical Workflows (`INC // MARITIME I&W ANALYSIS`)

Defense, maritime domain awareness, and national-security intelligence teams often need structured analysis over sensitive open-source (OSINT) correlations, coastal sensor tracks, and watch-desk briefs in **air-gapped or zero-egress environments** where sending data to external clouds is prohibited. Running **GRIDLINE** offline on local hardware ensures raw incident context never leaves the room, while forcing small local models through **Structured Analytic Techniques (SATs)**—so analysts avoid confirmation bias and premature anchoring on the first plausible explanation.

> **Analytical Scope:** Decision support for analytical training, OSINT triage, and tabletop wargaming. Not validated for live operations. Humans decide.

### How a Scenario Plays Out (`INC // MARITIME I&W ANALYSIS`)

Suppose coastal watch officers flag an unidentified bulk carrier loitering at 2 knots above a subsea fiber-optic cable corridor shortly after its AIS transponder drops offline:

1. **Air-Gapped Map Sync (`A1–H6`):** With **Attach Map** enabled, GRIDLINE serializes every asset, protection boundary, and anomaly on the grid straight into the local model context—zero external network traffic:
   ```text
   LIVE DISPATCH MAP PICTURE (INC // MARITIME I&W ANALYSIS | COASTAL CORRIDOR 06 // SUBSEA TRUNK | Window: T-01:30:00):
   - [UNIT] PATROL-7 (Coast Guard Maritime Patrol) @ Grid C4 — ON STATION // 18 NM WEST
   - [UNIT] RADAR-OPS (Coastal Radar & AIS Watch Desk) @ Grid D2 — TRACKING // B2 SIGNAL
   - [UNIT] CABLE-NOC (Subsea Telecom Network Operations) @ Grid C2 — MONITORING // NO FAULT
   - [STATION] CABLE-LANDING (Coastal Fiber Landing Station) @ Grid B3 — NOMINAL // 40% CAPACITY
   - [STATION] PORT-AUTH (Port Authority Harbor Master) @ Grid B2 — OPEN // VHF WATCH
   - [CHECKPOINT] CORRIDOR-GATE (3 nm Cable Protection Zone Boundary) @ Grid E4 — MONITORED // I&W GATE
   Active Hazard Zones:
   - AIS-DARK TRACK centered @ Grid F4: Bulk carrier AIS signal went silent 35m ago; coastal radar shows 2-kt loiter near subsea trunk.
   - RAIN SQUALL centered @ Grid G3: Heavy convective rain band degrading coastal X-band radar clarity and optical verification.
   ```

2. **Pass 1 — Competing Hypotheses & Source-Confidence Grading:** Instead of jumping straight to "sabotage" or "harmless drift," Pass 1 separates three competing hypotheses, grades incoming reporting using NATO Admiralty style (`A1–F6`), and surfaces collection gaps:
   - **H1 (Mechanical / Weather Drift):** Propulsion issue or storm avoidance while transiting coastal waters; transponder outage coincides with electrical fault.
   - **H2 (Commercial Anchoring / Fishing Error):** Crew dropped anchor or slowed near charted fairway without checking subsea cable advisories.
   - **H3 (Deliberate Anchor Drag / Infrastructure Interference):** Intentional low-speed pass over `CABLE-LANDING` trunk while masked by `RAIN SQUALL` (`G3`).
   - **Source Grading & Collection Gaps:** `CABLE-NOC` optical telemetry (`A1` — confirmed, zero attenuation), `RADAR-OPS` X-band return (`B2` — reliable radar, degraded confidence in `G3` squall), AIS dropout (`C3` — unverified cause). Key gap: no visual confirmation of anchor chain deployment or VHF Channel 16 response yet, and next commercial SAR satellite pass is 55 minutes away.

3. **Pass 2 / Deep Pass 3 — Escalation & False-Alarm Pre-Mortems:** GRIDLINE runs separate pre-mortem stress tests on response postures—balancing **missed-indication risk** (cable damage before confirmation) against **false-alarm / premature escalation risk** (unnecessary telecom disruption or wasted patrol diversion):
   - `OPT-1` **Passive Sensor Collection + Port Manifest Cross-Check** (`RADAR-OPS` + `PORT-AUTH`)
   - `OPT-2` **Dispatch `PATROL-7` past `CORRIDOR-GATE` for Routine VHF Hail & Visual Check**
   - `OPT-3` **Preventive `CABLE-NOC` Traffic Reroute + `PORT-AUTH` Mariner Safety Broadcast**

4. **Example Synthesized Decision Output (Matrix + I&W Branching Rules):**

| Option | Expected Upside | Worst-Case Downside | Reversibility | Key Indicator |
| :--- | :--- | :--- | :--- | :--- |
| **OPT-1: Passive Collection** | Zero escalation or network latency (+14ms avoided); builds SAR/radar evidentiary trail | If **H3** is active, trunk suffers physical anchor strike before next SAR pass | High | `RADAR-OPS` speed/heading delta over next 15m |
| **OPT-2: `PATROL-7` VHF & Visual** | Direct Channel 16 verification and visual anchor check within 22m (`CORRIDOR-GATE` -> `F4`) | Commits Coast Guard cutter into `RAIN SQUALL` fringe (`G3`) on what may be **H1** | Medium | VHF response & deck lights visible at `E4` |
| **OPT-3: Preventive Reroute** | Shields critical regional telecom traffic immediately before any optical fault occurs | Adds 14ms regional latency and alerts nearby commercial traffic unnecessarily | High (10m switchback) | Any optical attenuation or jitter at `CABLE-LANDING` |

**Indications & Warning (I&W) Contingency Branches:**
- `IF PORT-AUTH confirms no matching distress log AND AIS-DARK TRACK holds < 3 kt directly over subsea trunk at T+15m -> Advance PATROL-7 past CORRIDOR-GATE (E4) for routine VHF Channel 16 hail and visual check.`
- `IF CABLE-LANDING telemetry shows >= 0.5 dB optical attenuation OR sudden polarization shift -> Trigger OPT-3 immediate traffic shift at CABLE-NOC to southern redundant trunk.`
- `IF AIS-DARK TRACK responds on VHF Channel 16 with verified mechanical fault AND drifts clear east of F4 -> Downgrade to H1, escort clear of corridor, and log incident report.`
- `IF RAIN SQUALL (G3) drops coastal radar lock before PATROL-7 reaches CORRIDOR-GATE -> Cue commercial SAR pass + issue PORT-AUTH automated marine safety advisory.`

**Single Highest-Value Collection Question:**
> Does `PORT-AUTH` hold the vessel's last port-call manifest and tug log for the MMSI active 35 minutes prior to the `AIS-DARK TRACK` dropout, and can `PATROL-7` raise them cleanly on VHF Channel 16 before crossing `CORRIDOR-GATE`?

![GRIDLINE Maritime I&W Analysis, Side-by-Side Compare & Live System Prompt Drawer](docs/ui-intel-workbench.png)

---

## Prompt Unlocking, Side-by-Side Compare & Local Fine-Tuning

Small local models (`4B`–`12B`) give weak answers when silently locked into an irrelevant domain persona, starved of reasoning tokens, or forced into rigid boilerplate. GRIDLINE separates **framing** from **model weights** across three layers:

1. **Unconstrained Startup & Live-Editable Prompt Profiles (Layer A):**
   - Launches in **`FREEFORM // BLANK CANVAS`** (`Attach Map` off, empty constraints box) with **`Critical Analyst (Desktop Style)`** active—challenging weak premises, flagging contradictions, explaining why a plan could flop in practice, and tagging untested ideas with `[hypothesis]`.
   - Switch anytime between **`Critical Analyst`**, **`Constraint Breaker (First-Principles)`**, **`Field Dispatch & Map I&W`**, and **`Raw / Unconstrained`** (`""` empty system prompt—omits the `"system"` role completely).
   - Open the **`System Prompt`** drawer in the composer to inspect, live-edit, or **`Wipe Blank (Raw)`** every word sent to the model.
   - **Side-by-Side `Compare A/B` Arena:** Run the exact same prompt across two providers or modes simultaneously (e.g., `Local gridline-critic:8b (Fast 2-Pass)` vs. `Claude CLI (Direct Chat)`, or `2-Pass` vs. `1-Shot Baseline`).
2. **Tuned Local Ollama Critic Profile (Layer B — `finetune/Modelfile.critic`):**
   ```bash
   ./finetune/build_ollama_critic.sh qwen3:8b gridline-critic:8b
   ```
   Creates **`gridline-critic:8b`** instantly (reusing existing Ollama model blobs with zero extra disk usage), tuned for direct critique (`temperature 0.55`, `top_p 0.90`, `repeat_penalty 1.08`, `num_ctx 16384`).
3. **Desktop-Model Gold Distillation & 4-Bit Apple Silicon QLoRA (Layer C — `finetune/finetune_mlx.py`):**
   - Click **`Edit / Save as Gold`** on any reply card (or **`+ Gold Pair`** in the topbar) to refine an answer or paste a sharp desktop-model critique directly into `dataset/train.jsonl`.
   - Validate, deduplicate, and split `dataset/train.jsonl` into `mlx-lm` `train.jsonl` + `valid.jsonl`, and fine-tune a 4-bit QLoRA adapter in ~5.5–7 GB unified memory on a 16 GB Apple Silicon Mac:
   ```bash
   # Validate & split curated gold pairs
   python3 finetune/finetune_mlx.py --prepare-only

   # Print or run 16 GB-safe 4-bit MLX QLoRA training + fuse/serve commands
   python3 finetune/finetune_mlx.py
   ```

---

## Architecture

```mermaid
flowchart LR
    UI["Split-Screen Dispatch UI<br/>(static/index.html, app.js)"] -->|"POST /api/chat + map_state"| Server["GRIDLINE HTTP Server<br/>(gridline.py)"]
    Scenarios["Scenario Presets & Map Serializer<br/>(missions.py)"] -->|"Grid A1-H6 Picture"| Server
    Server -->|"Async Job + 250ms Poll"| Engine["Multi-Pass Decision Engine<br/>(decision_tree.py)"]
    Engine -->|"OpenAI /v1/chat/completions<br/>SSE Stream + reasoning_effort"| Backend["Local LLM Runtime<br/>Ollama / llama.cpp / MLX"]
    Engine -->|"Export JSONL"| Dataset["Training Trace Dataset<br/>(dataset/train.jsonl)"]
```

---

## Key Capabilities

- **Interactive SVG Dispatch Map (`static/app.js`):**
  - Plotted **field units** (pulsing beacons + heading vectors), **stations/shelters**, **checkpoints**, **hatched hazard zones** (fog banks, squalls, road closures, black ice, smoke plumes), and **primary/fallback routes** across grid `A1`–`H6`.
  - **Layer toggles** (`Routes`, `Hazards`, `Grid`, `Labels`) and **Drop Marker** tools (`+ Unit`, `+ Checkpoint`, `+ Hazard`) that compute grid coordinates on click and feed straight into the next LLM pass.
  - **Unit Inspector & Roster:** Click any unit on the map, in the roster, or inside an LLM reply to inspect its status and run a targeted safety assessment.
- **5 Built-In Tabletop Scenarios (`missions.py`):**
  - `INC // MARITIME RESCUE` — Harbor patrol & Coast Guard SAR under fog and approaching squall lines
  - `INC // FIRE, EMS & POLICE` — Joint ambulance, fire suppression, and police traffic detour around a bridge closure
  - `INC // HOME CARE & SOCIAL WORK` — Home health nurses, social workers, and wheelchair shuttle routing during a storm outage
  - `INC // WILDFIRE & EVACUATION` — Fire, police traffic control, and social-service assisted-living evacuation
  - `INC // MARITIME I&W ANALYSIS` — Air-gapped maritime domain awareness, OSINT source grading, and subsea cable I&W tabletop assessment
- **4 Reasoning Modes + Side-by-Side Compare (`decision_tree.py`, `gridline.py`):**
  - **Direct Chat:** Live token-streamed multi-turn critique and sounding board.
  - **1-Shot Baseline (`--single-pass`):** Single-call baseline for honest A/B testing against multi-pass.
  - **Fast 2-Pass Tree (`--two-pass`):** Premise & risk audit in Pass 1, streamed decision matrix & branches in Pass 2.
  - **Deep 3-Pass Tree (`--parallel`):** JSON enumeration (`1` call) → isolated pre-mortem per option (`N` calls, sequential or concurrent `Parallel Pass-2`) → synthesized matrix & branches (`1` call).
  - **Compare A/B Mode:** Dual-column live streaming comparing any two providers or modes side-by-side, plus collapsible **`Inspect Model Reasoning (<think>)`** drawers whenever thinking tokens are emitted.
- **Local File Ingestion, Persistent Sessions & Custom Map Presets:**
  - Drag-and-drop or click **`Attach File`** to feed local `.md`, `.txt`, `.csv` (with automatic row/column summary), `.json`, code, or `.log` files into any prompt 100% offline.
  - Save & reload full threads, custom system prompts, and dropped map layouts via **`Sessions`** (`workspaces/sessions/`), or click **`Save Preset`** on the map toolbar to save custom tabletop scenarios (`workspaces/custom_missions.json`).
- **Local Apple Silicon Speed Tuning:**
  - `serve.sh` launches `llama.cpp` with Metal offload (`-ngl 99`), Flash Attention (`-fa on`), `q8_0` KV cache (`-ctk q8_0 -ctv q8_0`), and `--fit on`.
  - Disables Qwen 3 hidden reasoning overhead via `"reasoning_effort": "none"` when **Fast (`no_think`)** is checked.
- **3 Selectable LLM Providers ("Fuelers"):** Switch live in the topbar or via `--provider`:
  - **Local LLM (Ollama / `llama.cpp`):** 100% offline OpenAI-compatible inference (`LOCAL // qwen3:8b`, Gemma 4, etc.).
  - **Claude CLI (`claude -p`):** Uses your installed Claude Code CLI (`--tools ""`, `--no-session-persistence`) when signed in locally.
  - **Gemini CLI (`gemini -p`):** Uses your installed Gemini CLI (`--approval-mode plan`) when authenticated via `GEMINI_API_KEY` or interactive `gemini` login.
- **Zero External Dependencies:** Pure Python 3 standard library backend (`gridline.py`, `decision_tree.py`, `missions.py`) and vanilla HTML/CSS/JS frontend.

---

## Quickstart

### 1. Run with Ollama (Recommended if already installed)

Ensure Ollama is running with a local model (for example `qwen3:8b`):

```bash
python3 gridline.py --base-url http://127.0.0.1:11434/v1 --model qwen3:8b --port 8811
```

Open **`http://127.0.0.1:8811`** in your browser.

### 2. Run with `llama.cpp` (`serve.sh`) on Apple Silicon

Tested live on a 16 GB Apple Silicon MacBook Air with **`qwen3:8b`** (`Q4_K_M`) via Ollama. `serve.sh` also includes ready-to-run `llama.cpp` Metal presets for **`unsloth/gemma-4-E2B-it-GGUF:Q4_K_M`** and **`unsloth/gemma-4-E4B-it-GGUF:Q4_K_M`** (configured for Metal offload + `q8_0` KV cache; not yet benchmarked end-to-end):

```bash
./serve.sh e4b
```

Then point GRIDLINE at `llama serve` (`http://127.0.0.1:8080/v1`):

```bash
python3 gridline.py --base-url http://127.0.0.1:8080/v1 --model local --port 8811
```

### 3. Use Claude CLI or Gemini CLI Instead of (or Alongside) Local Models

If `claude` or `gemini` is installed on your machine, GRIDLINE auto-discovers it and exposes all three providers in the topbar dropdown—or you can launch with a default provider directly:

```bash
# Default to Claude CLI (requires prior `claude` auth)
python3 gridline.py --provider claude --port 8811

# Default to Gemini CLI (requires `GEMINI_API_KEY` or `gemini` interactive login)
python3 gridline.py --provider gemini --port 8811
```

---

## Headless CLI Usage

Run the decision engine directly from the terminal without the web UI:

```bash
# Fast 2-Pass Decision Tree on Local Ollama
python3 decision_tree.py \
  --provider local \
  --base-url http://127.0.0.1:11434/v1 \
  --model qwen3:8b \
  --no-think \
  --two-pass \
  --out-dir ./runs \
  "Dense fog covers Sector D3-E4. Bring patient straight to PIER-MEDICAL or divert to COVE-SHELTER?"

# Run via Claude CLI or Gemini CLI
python3 decision_tree.py --provider claude --two-pass "Compare BRIDGE-NORTH vs. STAGING-WEST transfer."
python3 decision_tree.py --provider gemini --single-pass "Evaluate winter storm shelter shuttle timing."

# Deep 3-Pass Tree + Export OpenAI messages JSONL for future mlx-lm LoRA fine-tuning
python3 decision_tree.py \
  --base-url http://127.0.0.1:11434/v1 \
  --model qwen3:8b \
  --options 3 \
  --export-jsonl ./dataset/train.jsonl \
  "Evaluate ambulance routing across BRIDGE-NORTH vs. helipad transfer under a 45-minute window."
```

---

## Project Structure

```text
.
├── gridline.py             # Main stdlib web server, static host & async job API
├── decision_tree.py        # Multi-pass reasoning engine, SSE streaming & CLI
├── missions.py             # 5 public-safety, field-care & analytical presets + map serializer
├── decision_chat.py        # Backwards-compatible entrypoint -> gridline.main()
├── serve.sh                # Apple Silicon Metal launcher for llama.cpp
├── test_decision_tree.py   # 19-test mock OpenAI + HTTP server unit/integration suite
├── finetune/
│   ├── Modelfile.critic        # Tuned Ollama critical-analyst profile (temperature/ctx/system)
│   ├── build_ollama_critic.sh  # Zero-copy builder for gridline-critic:8b in Ollama
│   ├── lora_config.yaml        # 16 GB Apple Silicon 4-bit QLoRA config for mlx-lm
│   └── finetune_mlx.py         # Gold JSONL validator, deduplicator, splitter & MLX QLoRA runner
├── static/
│   ├── index.html          # Split-screen workbench, Compare A/B, Gold & Sessions modals
│   ├── styles.css          # Dark dispatch & critique telemetry theme
│   └── app.js              # SVG map, prompt drawer, file drop, <think> drawer & live stream UI
└── docs/
    ├── cover-gridline.png
    ├── ui-command-center.png
    ├── ui-decision-tree.png
    ├── ui-home-care.png
    └── ui-intel-workbench.png
```

---

## Run Tests

```bash
python3 -m unittest -v test_decision_tree.py
```

All 19 tests run locally against an in-process mock OpenAI SSE server (`ThreadingHTTPServer`) and temp mock CLI binaries with zero external network calls.

## License

[MIT](LICENSE)
