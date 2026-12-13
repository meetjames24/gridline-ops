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
- **4 Built-In Public Safety & Field Care Scenarios (`missions.py`):**
  - `INC // MARITIME RESCUE` — Harbor patrol & Coast Guard SAR under fog and approaching squall lines
  - `INC // FIRE, EMS & POLICE` — Joint ambulance, fire suppression, and police traffic detour around a bridge closure
  - `INC // HOME CARE & SOCIAL WORK` — Home health nurses, social workers, and wheelchair shuttle routing during a storm outage
  - `INC // WILDFIRE & EVACUATION` — Fire, police traffic control, and social-service assisted-living evacuation
- **3 Reasoning Modes (`decision_tree.py`):**
  - **Dispatch Chat:** Live token-streamed multi-turn decision sounding board.
  - **Fast 2-Pass Tree (`--two-pass`):** Framing + safety/risk notes in Pass 1, streamed 5-section decision tree in Pass 2 (~2.5× faster than 3-Pass).
  - **Deep 3-Pass Tree:** JSON enumeration (`1` call) → isolated risk pre-mortem per option (`N` calls) → comparison matrix & branching tree synthesis (`1` call).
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
├── missions.py             # 4 public-safety & field-care presets + map serializer
├── decision_chat.py        # Backwards-compatible entrypoint -> gridline.main()
├── serve.sh                # Apple Silicon Metal launcher for llama.cpp
├── test_decision_tree.py   # Mock OpenAI + HTTP server unit/integration test suite
├── static/
│   ├── index.html          # Split-screen dispatch workbench layout
│   ├── styles.css          # Dark dispatch telemetry theme
│   └── app.js              # Interactive SVG map, callsign linking & live stream UI
└── docs/
    ├── cover-gridline.png
    ├── ui-command-center.png
    ├── ui-decision-tree.png
    └── ui-home-care.png
```

---

## Run Tests

```bash
python3 -m unittest -v test_decision_tree.py
```

All 13 tests run locally against an in-process mock OpenAI SSE server (`ThreadingHTTPServer`) and temp mock CLI binaries with zero external network calls.

## License

[MIT](LICENSE)
