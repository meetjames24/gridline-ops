#!/usr/bin/env python3
"""GRIDLINE — Offline Emergency Dispatch, Public Safety & Field Care Decision Workbench."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import errno
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import urllib.error
import urllib.request
import uuid
from typing import Any

import decision_tree as dt
import missions

DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434/v1"
DEFAULT_CHAT_MODEL = "qwen3:8b"
ROOT_DIR = Path(__file__).resolve().parent
STATIC_DIR = ROOT_DIR / "static"
DEFAULT_EXPORT_PATH = ROOT_DIR / "dataset" / "train.jsonl"

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}

SYSTEM_DECISION_CHAT = (
    "You are GRIDLINE, an offline decision-support analyst for emergency dispatch, "
    "public safety, and field care teams (maritime rescue, fire departments, EMS/ambulances, "
    "police, social workers, and home-care workers). Ground your assessment in the supplied "
    "live dispatch map picture (unit callsigns, grid refs, routes, and hazard zones) whenever "
    "provided. Surface constraints and unknowns, compare distinct courses of action with 1st- "
    "and 2nd-order safety outcomes, call out failure modes, and express contingencies as "
    "explicit `IF <observable signal> -> <action>` branches. Stay crisp, practical, and safety-focused."
)


class GridlineState:
    """Shared configuration, background jobs, and latest tree RunResult."""

    def __init__(
        self,
        base_url: str,
        default_model: str,
        api_key: str,
        default_provider: str = "local",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model
        self.api_key = api_key
        self.default_provider = default_provider
        self.lock = threading.Lock()
        self.latest_tree_result: dt.RunResult | None = None
        self.jobs: dict[str, dict[str, Any]] = {}


def query_backend_models(base_url: str, api_key: str, timeout: float = 5.0) -> tuple[bool, list[str], str]:
    """Check /v1/models on the local LLM backend."""
    url = f"{base_url.rstrip('/')}/models"
    req = urllib.request.Request(
        url,
        method="GET",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        models = [str(item.get("id")) for item in (payload.get("data") or []) if item.get("id")]
        return True, models, ""
    except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError, OSError) as exc:
        return False, [], str(exc)


def _merge_context(context: str, map_state: dict[str, Any] | None) -> str:
    map_picture = missions.format_map_picture(map_state)
    parts = [p for p in (map_picture, context.strip()) if p]
    return "\n\n".join(parts)


def make_handler(state: GridlineState) -> type[BaseHTTPRequestHandler]:
    static_root = STATIC_DIR.resolve()

    class GridlineHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, status: int, data: dict[str, Any]) -> None:
            encoded = json.dumps(data).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def _send_file(self, file_path: Path) -> None:
            resolved = file_path.resolve()
            if not resolved.is_relative_to(static_root) or not resolved.is_file():
                self._send_json(404, {"error": "Static asset not found"})
                return
            data = resolved.read_bytes()
            ctype = CONTENT_TYPES.get(resolved.suffix.lower(), "application/octet-stream")
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            path_only = self.path.split("?", 1)[0]

            if path_only == "/":
                self._send_file(static_root / "index.html")
                return

            if path_only.startswith("/static/"):
                rel = path_only.removeprefix("/static/")
                if not rel or "/" in rel or "\\" in rel:
                    self._send_json(404, {"error": "Invalid static path"})
                    return
                self._send_file(static_root / rel)
                return

            if path_only == "/api/health":
                ok, models, err = query_backend_models(state.base_url, state.api_key)
                claude_bin = dt.find_cli_binary("claude")
                gemini_bin = dt.find_cli_binary("gemini")
                providers = {
                    "local": {
                        "available": ok,
                        "label": "Local LLM (Ollama / llama.cpp)",
                        "models": models if models else [state.default_model],
                        "default_model": state.default_model,
                        "error": err,
                    },
                    "claude": {
                        "available": bool(claude_bin),
                        "label": "Claude CLI",
                        "binary": claude_bin or "",
                        "models": ["default", "sonnet", "opus", "haiku"],
                        "default_model": "default",
                        "error": "" if claude_bin else "claude CLI not found on PATH",
                    },
                    "gemini": {
                        "available": bool(gemini_bin),
                        "label": "Gemini CLI",
                        "binary": gemini_bin or "",
                        "models": ["default", "gemini-2.5-pro", "gemini-2.5-flash"],
                        "default_model": "default",
                        "error": "" if gemini_bin else "gemini CLI not found on PATH",
                    },
                }
                self._send_json(
                    200,
                    {
                        "ok": ok,
                        "base_url": state.base_url,
                        "default_model": state.default_model,
                        "default_provider": state.default_provider,
                        "models": models,
                        "providers": providers,
                        "error": err,
                    },
                )
                return

            if path_only == "/api/missions":
                self._send_json(200, {"missions": missions.MISSIONS})
                return

            if path_only.startswith("/api/jobs/"):
                job_id = path_only.removeprefix("/api/jobs/")
                with state.lock:
                    job = state.jobs.get(job_id)
                    snapshot = dict(job) if job is not None else None
                if snapshot is None:
                    self._send_json(404, {"error": "Job not found"})
                    return
                self._send_json(200, snapshot)
                return

            self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            path_only = self.path.split("?", 1)[0]
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                self._send_json(400, {"error": "Invalid JSON body"})
                return

            if path_only == "/api/export":
                with state.lock:
                    latest = state.latest_tree_result
                if latest is None:
                    self._send_json(400, {"error": "No 2-pass or 3-pass decision tree run to export yet."})
                    return
                dt.append_training_jsonl(latest, DEFAULT_EXPORT_PATH)
                self._send_json(200, {"ok": True, "path": str(DEFAULT_EXPORT_PATH)})
                return

            if path_only != "/api/chat":
                self._send_json(404, {"error": "Not found"})
                return

            message = str(body.get("message") or "").strip()
            if not message:
                self._send_json(400, {"error": "Message cannot be empty."})
                return

            mode = str(body.get("mode") or "chat")
            context = str(body.get("context") or "").strip()
            map_state = body.get("map_state") if isinstance(body.get("map_state"), dict) else None
            merged_context = _merge_context(context, map_state)

            provider = str(body.get("provider") or state.default_provider).strip().lower() or "local"
            default_for_provider = state.default_model if provider == "local" else "default"
            model = str(body.get("model") or default_for_provider).strip() or default_for_provider
            no_think = bool(body.get("no_think", True))
            options = max(2, min(6, int(body.get("options") or 3)))
            history = body.get("history") or []

            job_id = uuid.uuid4().hex
            if mode == "three_pass":
                initial_status = f"[1/3] Framing decision and enumerating {options} options ({provider})..."
            elif mode == "two_pass":
                initial_status = f"[1/2] Framing and stress-testing {options} options ({provider})..."
            else:
                initial_status = f"Streaming dispatch assessment ({provider}: {model})..."

            with state.lock:
                state.jobs[job_id] = {
                    "id": job_id,
                    "done": False,
                    "status_text": initial_status,
                    "partial_markdown": "",
                    "result": None,
                    "error": None,
                }

            def _update_status(status_text: str) -> None:
                with state.lock:
                    if job_id in state.jobs:
                        state.jobs[job_id]["status_text"] = status_text

            def _append_delta(chunk: str) -> None:
                with state.lock:
                    if job_id in state.jobs:
                        state.jobs[job_id]["partial_markdown"] += chunk

            def _worker() -> None:
                try:
                    client = dt.create_client(
                        provider=provider,
                        base_url=state.base_url,
                        api_key=state.api_key,
                        model=model,
                        max_tokens=2048,
                        timeout=420.0,
                        no_think=no_think,
                    )
                    if mode == "three_pass":
                        result = dt.run_three_pass(
                            client,
                            scenario=message,
                            context=merged_context,
                            num_options=options,
                            quiet=True,
                            on_progress=_update_status,
                            on_delta=_append_delta,
                        )
                        with state.lock:
                            state.latest_tree_result = result
                        payload = {
                            "mode": "three_pass",
                            "markdown": result.final_markdown,
                            "stats_text": dt.format_stats_footer(result),
                            "summary": result.summary_dict(),
                            "enumeration": asdict(result.enumeration) if result.enumeration else None,
                            "premortems": [asdict(p) for p in result.premortems],
                        }
                    elif mode == "two_pass":
                        result = dt.run_two_pass(
                            client,
                            scenario=message,
                            context=merged_context,
                            num_options=options,
                            quiet=True,
                            on_progress=_update_status,
                            on_delta=_append_delta,
                        )
                        with state.lock:
                            state.latest_tree_result = result
                        payload = {
                            "mode": "two_pass",
                            "markdown": result.final_markdown,
                            "stats_text": dt.format_stats_footer(result),
                            "summary": result.summary_dict(),
                            "enumeration": None,
                            "premortems": [asdict(p) for p in result.premortems],
                        }
                    else:
                        outbound: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_DECISION_CHAT}]
                        if isinstance(history, list):
                            for turn in history[-16:]:
                                if isinstance(turn, dict) and turn.get("role") in ("user", "assistant"):
                                    content = str(turn.get("content") or "").strip()
                                    if content:
                                        outbound.append({"role": str(turn["role"]), "content": content})
                        user_text = f"{message}\n\n{merged_context}" if merged_context else message
                        outbound.append({"role": "user", "content": user_text})

                        reply, stats = client.chat_messages_stream(
                            "chat_turn",
                            outbound,
                            on_delta=_append_delta,
                        )
                        result = dt.RunResult(
                            mode="chat",
                            scenario=message,
                            context=merged_context,
                            model=model,
                            base_url=state.base_url,
                            final_markdown=reply,
                            calls=[stats],
                        )
                        payload = {
                            "mode": "chat",
                            "markdown": reply,
                            "stats_text": dt.format_stats_footer(result),
                            "summary": result.summary_dict(),
                        }

                    with state.lock:
                        state.jobs[job_id]["result"] = payload
                        state.jobs[job_id]["status_text"] = "Done"
                        state.jobs[job_id]["done"] = True
                except Exception as exc:  # noqa: BLE001
                    with state.lock:
                        state.jobs[job_id]["error"] = str(exc)
                        state.jobs[job_id]["done"] = True

            threading.Thread(target=_worker, daemon=True).start()
            self._send_json(202, {"job_id": job_id})

    return GridlineHandler


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="GRIDLINE — Offline Emergency Dispatch & Field Care Decision Web UI."
    )
    parser.add_argument(
        "--provider",
        choices=["local", "claude", "gemini"],
        default="local",
        help="Default LLM provider: local, claude, or gemini (default: local).",
    )
    parser.add_argument("--base-url", default=DEFAULT_OLLAMA_URL, help=f"OpenAI-compatible /v1 URL (default: {DEFAULT_OLLAMA_URL}).")
    parser.add_argument("--model", default=DEFAULT_CHAT_MODEL, help=f"Default model (default: {DEFAULT_CHAT_MODEL}).")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8811, help="Port to listen on (default: 8811).")
    parser.add_argument("--api-key", default="local", help="API key if backend requires one (default: local).")
    return parser


def _bind_server(host: str, preferred_port: int, handler_cls: type[BaseHTTPRequestHandler]) -> ThreadingHTTPServer:
    """Bind to preferred_port, falling back through +1..+9 and then an ephemeral OS port."""
    candidates = [preferred_port] if preferred_port == 0 else [*range(preferred_port, preferred_port + 10), 0]
    last_err: OSError | None = None
    for port in candidates:
        try:
            return ThreadingHTTPServer((host, port), handler_cls)
        except OSError as exc:
            if exc.errno == errno.EADDRINUSE:
                last_err = exc
                continue
            raise
    assert last_err is not None
    raise last_err


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    state = GridlineState(
        base_url=args.base_url,
        default_model=args.model,
        api_key=args.api_key,
        default_provider=args.provider,
    )
    server = _bind_server(args.host, args.port, make_handler(state))
    bound_port = server.server_address[1]
    print(f"GRIDLINE listening on http://{args.host}:{bound_port} -> provider={args.provider} ({args.base_url} / {args.model})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
