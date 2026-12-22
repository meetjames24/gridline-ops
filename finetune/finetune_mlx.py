#!/usr/bin/env python3
"""Prepare curated GRIDLINE gold JSONL traces and run 4-bit QLoRA fine-tuning via mlx-lm on 16 GB Apple Silicon."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = ROOT_DIR / "dataset" / "train.jsonl"
DEFAULT_MLX_DIR = ROOT_DIR / "dataset" / "mlx"
DEFAULT_ADAPTER_DIR = ROOT_DIR / "adapters" / "gridline-critic"
DEFAULT_MODEL = "mlx-community/Qwen3-8B-4bit"


def validate_and_dedupe_jsonl(source_path: Path) -> list[dict[str, Any]]:
    """Load, validate, and deduplicate OpenAI-format {'messages': [...]} JSONL rows."""
    if not source_path.is_file():
        raise FileNotFoundError(f"Source dataset not found: {source_path}")

    seen_hashes: set[str] = set()
    rows: list[dict[str, Any]] = []
    for line_no, raw_line in enumerate(source_path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_no} of {source_path}: {exc}") from exc

        msgs = obj.get("messages") if isinstance(obj, dict) else None
        if not isinstance(msgs, list) or len(msgs) < 2:
            raise ValueError(f"Line {line_no} must contain a 'messages' list with at least user + assistant turns.")

        cleaned_msgs: list[dict[str, str]] = []
        has_user = False
        has_assistant = False
        for m in msgs:
            if not isinstance(m, dict):
                continue
            role = str(m.get("role") or "").strip()
            content = str(m.get("content") or "").strip()
            if role in ("system", "user", "assistant") and content:
                cleaned_msgs.append({"role": role, "content": content})
                if role == "user":
                    has_user = True
                elif role == "assistant":
                    has_assistant = True

        if not (has_user and has_assistant):
            raise ValueError(f"Line {line_no} is missing non-empty user or assistant message.")

        canonical = json.dumps(cleaned_msgs, sort_keys=True, ensure_ascii=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        if digest not in seen_hashes:
            seen_hashes.add(digest)
            rows.append({"messages": cleaned_msgs})

    if not rows:
        raise ValueError(f"No valid training examples found in {source_path}.")
    return rows


def prepare_mlx_split(
    source_path: Path = DEFAULT_SOURCE,
    out_dir: Path = DEFAULT_MLX_DIR,
    val_ratio: float = 0.15,
    seed: int = 42,
) -> tuple[int, int]:
    """Write mlx-lm compatible train.jsonl and valid.jsonl files and return (train_count, valid_count)."""
    rows = validate_and_dedupe_jsonl(source_path)
    rng = random.Random(seed)
    shuffled = list(rows)
    rng.shuffle(shuffled)

    if len(shuffled) == 1:
        train_rows = shuffled
        valid_rows = shuffled
    else:
        n_val = max(1, int(round(len(shuffled) * val_ratio)))
        n_val = min(n_val, len(shuffled) - 1)
        valid_rows = shuffled[:n_val]
        train_rows = shuffled[n_val:]

    out_dir.mkdir(parents=True, exist_ok=True)
    train_file = out_dir / "train.jsonl"
    valid_file = out_dir / "valid.jsonl"

    train_file.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in train_rows) + "\n",
        encoding="utf-8",
    )
    valid_file.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in valid_rows) + "\n",
        encoding="utf-8",
    )
    return len(train_rows), len(valid_rows)


def build_mlx_commands(
    model: str,
    data_dir: Path,
    adapter_dir: Path,
    iters: int,
    num_layers: int,
    max_seq_length: int,
) -> dict[str, list[str]]:
    """Construct 16 GB Apple Silicon safe mlx-lm QLoRA train, fuse, and serve commands."""
    py = sys.executable
    train_cmd = [
        py,
        "-m",
        "mlx_lm.lora",
        "--model",
        model,
        "--train",
        "--data",
        str(data_dir),
        "--adapter-path",
        str(adapter_dir),
        "--batch-size",
        "1",
        "--num-layers",
        str(num_layers),
        "--iters",
        str(iters),
        "--max-seq-length",
        str(max_seq_length),
        "--grad-checkpoint",
    ]
    fused_dir = adapter_dir.parent / f"{adapter_dir.name}-fused"
    fuse_cmd = [
        py,
        "-m",
        "mlx_lm.fuse",
        "--model",
        model,
        "--adapter-path",
        str(adapter_dir),
        "--save-path",
        str(fused_dir),
    ]
    serve_cmd = [
        py,
        "-m",
        "mlx_lm.server",
        "--model",
        model,
        "--adapter-path",
        str(adapter_dir),
        "--host",
        "127.0.0.1",
        "--port",
        "8080",
    ]
    return {"train": train_cmd, "fuse": fuse_cmd, "serve": serve_cmd}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Validate GRIDLINE gold JSONL traces and run 4-bit MLX QLoRA fine-tuning on Apple Silicon."
    )
    p.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help=f"Input JSONL (default: {DEFAULT_SOURCE})")
    p.add_argument("--out-dir", type=Path, default=DEFAULT_MLX_DIR, help=f"MLX split dir (default: {DEFAULT_MLX_DIR})")
    p.add_argument("--adapter-dir", type=Path, default=DEFAULT_ADAPTER_DIR, help="Output LoRA adapter path.")
    p.add_argument("--model", default=DEFAULT_MODEL, help=f"4-bit MLX base model (default: {DEFAULT_MODEL})")
    p.add_argument("--iters", type=int, default=200, help="LoRA training iterations (default: 200)")
    p.add_argument("--num-layers", type=int, default=8, help="Transformer layers to adapt (default: 8 for 16 GB RAM)")
    p.add_argument("--max-seq-length", type=int, default=2048, help="Max sequence tokens (default: 2048)")
    p.add_argument("--prepare-only", action="store_true", help="Only validate and write train/valid split.")
    p.add_argument("--run", action="store_true", help="Execute mlx_lm.lora immediately after preparing split.")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        n_train, n_val = prepare_mlx_split(args.source, args.out_dir)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Dataset Error: {exc}", file=sys.stderr)
        return 1

    print(f"Prepared MLX dataset in {args.out_dir}: {n_train} train / {n_val} valid examples.")
    cmds = build_mlx_commands(
        model=args.model,
        data_dir=args.out_dir,
        adapter_dir=args.adapter_dir,
        iters=args.iters,
        num_layers=args.num_layers,
        max_seq_length=args.max_seq_length,
    )

    if args.prepare_only:
        return 0

    if not args.run:
        print("\n1. Train 4-bit QLoRA adapter (~5.5-7 GB RAM on 16 GB Mac):")
        print("   " + " ".join(cmds["train"]))
        print("\n2. Serve LoRA adapter directly on OpenAI-compatible port 8080 for GRIDLINE:")
        print("   " + " ".join(cmds["serve"]))
        print("\n3. Or fuse adapter weights permanently:")
        print("   " + " ".join(cmds["fuse"]))
        return 0

    if importlib.util.find_spec("mlx_lm") is None:
        print(
            "Error: 'mlx_lm' is not installed in this Python environment.\n"
            "Install it in a virtualenv first:\n"
            "  python3 -m venv .venv && ./.venv/bin/pip install mlx-lm\n"
            "  ./.venv/bin/python finetune/finetune_mlx.py --run",
            file=sys.stderr,
        )
        return 1

    proc = subprocess.run(cmds["train"], check=False)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
