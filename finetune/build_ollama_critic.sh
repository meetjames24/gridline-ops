#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_MODEL="${1:-qwen3:8b}"
TARGET_MODEL="${2:-gridline-critic:8b}"

if ! command -v ollama >/dev/null 2>&1; then
  echo "Error: 'ollama' CLI not found on PATH." >&2
  exit 1
fi

TMP_MODELFILE="$(mktemp)"
trap 'rm -f "$TMP_MODELFILE"' EXIT

sed "1s|^FROM .*|FROM ${BASE_MODEL}|" "${SCRIPT_DIR}/Modelfile.critic" > "$TMP_MODELFILE"

echo "Building tuned Ollama profile '${TARGET_MODEL}' from '${BASE_MODEL}'..."
ollama create "$TARGET_MODEL" -f "$TMP_MODELFILE"
echo "Ready! Select '${TARGET_MODEL}' in GRIDLINE's topbar model dropdown (or run: ollama run ${TARGET_MODEL})."
