# GRIDLINE // Tactical Decision Engine

**Offline, zero-dependency local LLM decision-tree workbench, adversarial pre-mortem engine, and interactive SVG operations map.**

Instead of letting a small local model (`4B`–`12B`) rush into a single shallow answer, **GRIDLINE** forces structured multi-pass reasoning—framing objectives, stress-testing each course of action with an adversarial pre-mortem, and compiling explicit `IF <signal> -> <action>` branching contingencies—while syncing a live tactical operations map directly into the model's context.

![GRIDLINE Command Center](docs/ui-command-center.png)

---

## Live 2-Pass Decision Tree & Map Sync

Every prompt can attach the live SVG map picture (plotted operatives, objectives, tripwires, threat zones, grid references `A1`–`H6`, routes, and any user-dropped waypoints). Unit callsigns returned in the model's analysis automatically become clickable pills that highlight and inspect that asset on the map.

![GRIDLINE 2-Pass Decision Tree](docs/ui-decision-tree.png)

---

## Architecture

```mermaid
flowchart LR
    UI["Split-Screen Web UI<br/>(static/index.html, app.js)"] -->|"POST /api/chat + map_state"| Server["GRIDLINE HTTP Server<br/>(gridline.py)"]
    Missions["Mission Presets & Map Serializer<br/>(missions.py)"] -->|"Grid A1-H6 Picture"| Server
    Server -->|"Async Job + 250ms Poll"| Engine["Multi-Pass Decision Engine<br/>(decision_tree.py)"]
    Engine -->|"OpenAI /v1/chat/completions<br/>SSE Stream + reasoning_effort"| Backend["Local LLM Runtime<br/>Ollama / llama.cpp / MLX"]
    Engine -->|"Export JSONL"| Dataset["LoRA Dataset<br/>(dataset/train.jsonl)"]
```

---

## Key Capabilities

- **Interactive SVG Tactical Map (`static/app.js`):**
  - Plotted **operatives** (pulsing beacons + heading vectors), **objectives**, **tripwires/checkpoints**, **hatched threat zones**, and **primary/fallback routes** across grid `A1`–`H6`.
  - **Layer toggles** (`Routes`, `Threats`, `Grid`, `Labels`) and **Drop Marker** tools (`+ Operative`, `+ Tripwire`, `+ Threat`) that calculate grid coordinates on click and feed straight into the next LLM pass.
  - **Entity Inspector & Asset Roster:** Click any unit on the map, in the roster, or inside an LLM reply to inspect its status and trigger a targeted assessment.
- **4 Built-In Tabletop Mission Scenarios (`missions.py`):**
  - `OP // HARBOR EXFIL` — Maritime extraction under RF jamming and closing squall front
  - `OP // BLACKOUT RELAY` — Urban grid outage and cold-chain convoy reroute
  - `OP // ALPINE RESCUE` — High-altitude search and VFR medevac ceiling window
  - `OP // SHADOW AUDIT` — Blue-team campus & network incident containment exercise
- **3 Reasoning Modes (`decision_tree.py`):**
  - **Ops Chat:** Live token-streamed multi-turn tactical sounding board.
  - **Fast 2-Pass Tree (`--two-pass`):** Framing + stress-test notes in Pass 1, streamed 5-section decision tree in Pass 2 (~2.5× faster than 3-Pass).
  - **Deep 3-Pass Tree:** JSON enumeration (`1` call) → isolated adversarial pre-mortem per option (`N` calls) → comparison matrix & branching tree synthesis (`1` call).
- **Local Apple Silicon Speed Tuning:**
  - `serve.sh` launches `llama.cpp` with Metal offload (`-ngl 99`), Flash Attention (`-fa on`), `q8_0` KV cache (`-ctk q8_0 -ctv q8_0`), and `--fit on`.
  - Disables Qwen 3 hidden reasoning overhead via `"reasoning_effort": "none"` when **Fast (`no_think`)** is checked.
- **Zero External Dependencies:** Pure Python 3 standard library backend (`gridline.py`, `decision_tree.py`, `missions.py`) and vanilla HTML/CSS/JS frontend—works 100% offline.

---

## Quickstart

### 1. Run with Ollama (Recommended if already installed)

Ensure Ollama is running with a local model (for example `qwen3:8b`):

```bash
python3 gridline.py --base-url http://127.0.0.1:11434/v1 --model qwen3:8b --port 8811
```

Open **`http://127.0.0.1:8811`** in your browser.

### 2. Run with `llama.cpp` (`serve.sh`) on Apple Silicon

Start an optimized Metal server for Gemma 4 `E2B` or `E4B`:

```bash
./serve.sh e4b
```

Then point GRIDLINE at `llama serve` (`http://127.0.0.1:8080/v1`):

```bash
python3 gridline.py --base-url http://127.0.0.1:8080/v1 --model local --port 8811
```

---

## Headless CLI Usage

Run the decision engine directly from the terminal without the web UI:

```bash
# Fast 2-Pass Decision Tree
python3 decision_tree.py \
  --base-url http://127.0.0.1:11434/v1 \
  --model qwen3:8b \
  --two-pass \
  --out-dir ./runs \
  "RF jamming covers Sector D3-E4. Push primary causeway or divert north?"

# Deep 3-Pass Tree + Export OpenAI messages JSONL for future mlx-lm LoRA fine-tuning
python3 decision_tree.py \
  --base-url http://127.0.0.1:11434/v1 \
  --model qwen3:8b \
  --options 3 \
  --export-jsonl ./dataset/train.jsonl \
  "Evaluate primary vs. fallback extraction routes under a 90-minute weather window."
```

---

## Project Structure

```text
.
├── gridline.py             # Main stdlib web server, static host & async job API
├── decision_tree.py        # Multi-pass reasoning engine, SSE streaming & CLI
├── missions.py             # 4 tabletop mission presets & live map serializer
├── decision_chat.py        # Backwards-compatible entrypoint -> gridline.main()
├── serve.sh                # Apple Silicon Metal launcher for llama.cpp
├── test_decision_tree.py   # Mock OpenAI + HTTP server unit/integration test suite
├── static/
│   ├── index.html          # Split-screen command workbench layout
│   ├── styles.css          # Dark tactical telemetry theme
│   └── app.js              # Interactive SVG map, callsign linking & live stream UI
└── docs/
    ├── ui-command-center.png
    └── ui-decision-tree.png
```

---

## Run Tests

```bash
python3 -m unittest -v test_decision_tree.py
```

All 10 tests run locally against an in-process mock OpenAI SSE server (`ThreadingHTTPServer`) with zero network calls.

## License

[MIT](LICENSE)
