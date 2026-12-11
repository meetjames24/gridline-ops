#!/usr/bin/env bash
set -euo pipefail

LLAMA_BIN="${LLAMA_BIN:-/opt/homebrew/bin/llama}"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8080}"

usage() {
  cat <<'EOF'
GRIDLINE // llama.cpp Local Metal Server Launcher
Usage: ./serve.sh <preset|custom> [args...] [extra llama serve flags...]

Presets tuned for Apple Silicon 16 GB (MTL0 default Metal budget: 12,124 MiB):
  e2b                       Serve unsloth/gemma-4-E2B-it-GGUF:Q4_K_M (-c 32768)
  e4b                       Serve unsloth/gemma-4-E4B-it-GGUF:Q4_K_M (-c 32768)
  custom <model> [ctx]      Serve a local .gguf file (-m) or Hugging Face repo (-hf)
                            Optional [ctx] integer defaults to 16384.

Common flags applied automatically:
  --host 127.0.0.1 --port 8080 -ngl 99 -fa on -ctk q8_0 -ctv q8_0 --fit on

Environment overrides:
  PORT=8081 ./serve.sh e4b
  HOST=127.0.0.1 LLAMA_BIN=/opt/homebrew/bin/llama ./serve.sh e2b

Examples:
  ./serve.sh e2b
  ./serve.sh e4b --port 8081
  ./serve.sh custom unsloth/gemma-4-E4B-it-GGUF:Q4_0 32768
  ./serve.sh custom /path/to/model-Q4_K_M.gguf 16384
EOF
}

if [[ $# -eq 0 ]] || [[ "${1:-}" == "-h" ]] || [[ "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi

if [[ ! -x "$LLAMA_BIN" ]] && ! command -v "$LLAMA_BIN" >/dev/null 2>&1; then
  echo "Error: llama binary not found at '$LLAMA_BIN'." >&2
  echo "Install/check with: brew install llama.cpp" >&2
  exit 1
fi

MODE="$1"
shift

COMMON_FLAGS=(
  --host "$HOST"
  --port "$PORT"
  -ngl 99
  -fa on
  -ctk q8_0
  -ctv q8_0
  --fit on
)

case "$MODE" in
  e2b)
    exec "$LLAMA_BIN" serve \
      -hf "unsloth/gemma-4-E2B-it-GGUF:Q4_K_M" \
      -c 32768 \
      "${COMMON_FLAGS[@]}" \
      "$@"
    ;;
  e4b)
    exec "$LLAMA_BIN" serve \
      -hf "unsloth/gemma-4-E4B-it-GGUF:Q4_K_M" \
      -c 32768 \
      "${COMMON_FLAGS[@]}" \
      "$@"
    ;;
  custom)
    if [[ $# -lt 1 ]]; then
      echo "Error: 'custom' requires a Hugging Face spec (org/repo:quant) or local .gguf path." >&2
      usage >&2
      exit 1
    fi
    TARGET="$1"
    shift

    CTX="16384"
    if [[ $# -ge 1 ]] && [[ "$1" =~ ^[0-9]+$ ]]; then
      CTX="$1"
      shift
    fi

    if [[ -f "$TARGET" ]]; then
      MODEL_FLAG=(-m "$TARGET")
    else
      MODEL_FLAG=(-hf "$TARGET")
    fi

    exec "$LLAMA_BIN" serve \
      "${MODEL_FLAG[@]}" \
      -c "$CTX" \
      "${COMMON_FLAGS[@]}" \
      "$@"
    ;;
  *)
    echo "Error: unknown preset '$MODE'." >&2
    usage >&2
    exit 1
    ;;
esac
