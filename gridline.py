#!/usr/bin/env python3
"""GRIDLINE — Offline Emergency Dispatch, Public Safety & Field Care Decision Workbench."""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import errno
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import re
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
DEFAULT_WORKSPACE_DIR = ROOT_DIR / "workspaces"
MAX_ATTACHMENT_CHARS = 28_000

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}

SYSTEM_DECISION_CHAT = dt.SYSTEM_DECISION_CHAT


def serialize_profiles() -> list[dict[str, Any]]:
    """Return UI-consumable prompt profile metadata including default system prompts."""
    out: list[dict[str, Any]] = []
    for pid in ("critical_analyst", "constraint_breaker", "dispatch", "raw"):
        prof = dt.PROMPT_PROFILES[pid]
        out.append(
            {
                "id": prof["id"],
                "label": prof["label"],
                "description": prof["description"],
                "recommends_think": bool(prof.get("recommends_think", False)),
                "chat_system_prompt": prof["chat"],
                "tree_system_prompt": prof["synthesize"],
            }
        )
    return out


def _safe_slug(raw_id: str, prefix: str = "item") -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", (raw_id or "").strip()).strip("-_")
    return (cleaned[:64] or f"{prefix}-{uuid.uuid4().hex[:8]}")


class GridlineState:
    """Shared configuration, local persistence paths, background jobs, and latest RunResult."""

    def __init__(
        self,
        base_url: str,
        default_model: str,
        api_key: str,
        default_provider: str = "local",
        export_path: Path = DEFAULT_EXPORT_PATH,
        workspace_dir: Path = DEFAULT_WORKSPACE_DIR,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model
        self.api_key = api_key
        self.default_provider = default_provider
        self.export_path = export_path
        self.workspace_dir = workspace_dir
        self.sessions_dir = workspace_dir / "sessions"
        self.custom_missions_path = workspace_dir / "custom_missions.json"
        self.lock = threading.Lock()
        self.latest_tree_result: dt.RunResult | None = None
        self.jobs: dict[str, dict[str, Any]] = {}

    def load_custom_missions(self) -> list[dict[str, Any]]:
        with self.lock:
            if not self.custom_missions_path.is_file():
                return []
            try:
                data = json.loads(self.custom_missions_path.read_text(encoding="utf-8"))
                return [m for m in data if isinstance(m, dict) and m.get("id")] if isinstance(data, list) else []
            except (json.JSONDecodeError, OSError):
                return []

    def save_custom_mission(self, payload: dict[str, Any]) -> dict[str, Any]:
        title = str(payload.get("title") or "Custom Workbench Scenario").strip()[:90]
        raw_id = str(payload.get("id") or f"custom-{_safe_slug(title.lower())}")
        if not raw_id.startswith("custom-"):
            raw_id = f"custom-{_safe_slug(raw_id.lower())}"
        mission_obj: dict[str, Any] = {
            "id": raw_id,
            "code": str(payload.get("code") or "CUSTOM // WORKSPACE").strip()[:48],
            "title": title,
            "priority_level": str(payload.get("priority_level") or "STANDARD").strip()[:24],
            "window": str(payload.get("window") or "OPEN").strip()[:24],
            "sector": str(payload.get("sector") or "CUSTOM SECTOR // GRID A1-H6").strip()[:64],
            "brief": str(payload.get("brief") or "User-saved custom tabletop scenario.").strip()[:500],
            "default_prompt": str(payload.get("default_prompt") or "Evaluate the plotted layout and options.").strip(),
            "default_context": str(payload.get("default_context") or "").strip(),
            "terrain": payload.get("terrain") if isinstance(payload.get("terrain"), list) else [],
            "routes": payload.get("routes") if isinstance(payload.get("routes"), list) else [],
            "hazards": payload.get("hazards") if isinstance(payload.get("hazards"), list) else [],
            "markers": payload.get("markers") if isinstance(payload.get("markers"), list) else [],
            "custom": True,
        }
        existing = [m for m in self.load_custom_missions() if m.get("id") != raw_id]
        existing.append(mission_obj)
        with self.lock:
            self.custom_missions_path.parent.mkdir(parents=True, exist_ok=True)
            self.custom_missions_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
        return mission_obj

    def delete_custom_mission(self, mission_id: str) -> bool:
        existing = self.load_custom_missions()
        kept = [m for m in existing if m.get("id") != mission_id]
        if len(kept) == len(existing):
            return False
        with self.lock:
            self.custom_missions_path.parent.mkdir(parents=True, exist_ok=True)
            self.custom_missions_path.write_text(json.dumps(kept, indent=2) + "\n", encoding="utf-8")
        return True

    def list_sessions(self) -> list[dict[str, Any]]:
        with self.lock:
            if not self.sessions_dir.is_dir():
                return []
            summaries: list[dict[str, Any]] = []
            for p in self.sessions_dir.glob("*.json"):
                try:
                    obj = json.loads(p.read_text(encoding="utf-8"))
                    if not isinstance(obj, dict):
                        continue
                    hist = obj.get("history") if isinstance(obj.get("history"), list) else []
                    summaries.append(
                        {
                            "id": str(obj.get("id") or p.stem),
                            "title": str(obj.get("title") or p.stem),
                            "updated_at": str(obj.get("updated_at") or ""),
                            "profile": str(obj.get("profile") or "critical_analyst"),
                            "mission_id": str(obj.get("mission_id") or "__freeform__"),
                            "turn_count": len(hist) // 2,
                        }
                    )
                except (json.JSONDecodeError, OSError):
                    continue
            summaries.sort(key=lambda s: s["updated_at"], reverse=True)
            return summaries

    def save_session(self, payload: dict[str, Any]) -> dict[str, Any]:
        sid = _safe_slug(str(payload.get("id") or uuid.uuid4().hex[:10]), prefix="session")
        title = str(payload.get("title") or "Untitled Session").strip()[:100] or "Untitled Session"
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        record: dict[str, Any] = {
            "id": sid,
            "title": title,
            "updated_at": now_iso,
            "profile": str(payload.get("profile") or "critical_analyst"),
            "system_prompt": str(payload.get("system_prompt") or ""),
            "system_prompt_dirty": bool(payload.get("system_prompt_dirty", False)),
            "mission_id": str(payload.get("mission_id") or "__freeform__"),
            "attach_map": bool(payload.get("attach_map", False)),
            "no_think": bool(payload.get("no_think", False)),
            "context": str(payload.get("context") or ""),
            "custom_markers": payload.get("custom_markers") if isinstance(payload.get("custom_markers"), list) else [],
            "custom_hazards": payload.get("custom_hazards") if isinstance(payload.get("custom_hazards"), list) else [],
            "history": payload.get("history") if isinstance(payload.get("history"), list) else [],
            "feed_entries": payload.get("feed_entries") if isinstance(payload.get("feed_entries"), list) else [],
        }
        with self.lock:
            self.sessions_dir.mkdir(parents=True, exist_ok=True)
            target = (self.sessions_dir / f"{sid}.json").resolve()
            if not target.is_relative_to(self.sessions_dir.resolve()):
                raise ValueError("Invalid session ID")
            target.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        return {
            "id": sid,
            "title": title,
            "updated_at": now_iso,
            "profile": record["profile"],
            "mission_id": record["mission_id"],
            "turn_count": len(record["history"]) // 2,
        }

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        sid = _safe_slug(session_id, prefix="session")
        with self.lock:
            if not self.sessions_dir.is_dir():
                return None
            target = (self.sessions_dir / f"{sid}.json").resolve()
            if not target.is_relative_to(self.sessions_dir.resolve()) or not target.is_file():
                return None
            try:
                data = json.loads(target.read_text(encoding="utf-8"))
                return data if isinstance(data, dict) else None
            except (json.JSONDecodeError, OSError):
                return None

    def delete_session(self, session_id: str) -> bool:
        sid = _safe_slug(session_id, prefix="session")
        with self.lock:
            if not self.sessions_dir.is_dir():
                return False
            target = (self.sessions_dir / f"{sid}.json").resolve()
            if not target.is_relative_to(self.sessions_dir.resolve()) or not target.is_file():
                return False
            target.unlink()
            return True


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


def format_attachments(attachments: Any) -> str:
    """Format uploaded text/CSV/JSON/Markdown files into clean prompt blocks."""
    if not isinstance(attachments, list) or not attachments:
        return ""
    blocks: list[str] = []
    for item in attachments[:8]:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "document.txt").strip()[:120]
        raw_content = str(item.get("content") or "")
        if not raw_content.strip():
            continue
        truncated = len(raw_content) > MAX_ATTACHMENT_CHARS
        snippet = raw_content[:MAX_ATTACHMENT_CHARS]
        header_note = ""
        lower_name = name.lower()
        if lower_name.endswith(".csv"):
            try:
                rows = list(csv.reader(io.StringIO(raw_content)))
                if rows:
                    cols = ", ".join(c.strip() for c in rows[0][:20] if c.strip())
                    header_note = f" (CSV: {len(rows)} rows; columns: {cols})"
            except csv.Error:
                pass
        elif lower_name.endswith(".json"):
            try:
                parsed_json = json.loads(raw_content)
                pretty = json.dumps(parsed_json, indent=2, ensure_ascii=False)
                truncated = len(pretty) > MAX_ATTACHMENT_CHARS
                snippet = pretty[:MAX_ATTACHMENT_CHARS]
            except json.JSONDecodeError:
                pass
        trunc_tag = f"\n... [truncated to {MAX_ATTACHMENT_CHARS} chars]" if truncated else ""
        blocks.append(f"ATTACHED DOCUMENT [{name}]{header_note}:\n---\n{snippet.strip()}{trunc_tag}\n---")
    return "\n\n".join(blocks)


def _merge_context(
    context: str,
    map_state: dict[str, Any] | None,
    attachments: Any = None,
) -> str:
    map_picture = missions.format_map_picture(map_state)
    att_block = format_attachments(attachments)
    parts = [p for p in (map_picture, context.strip(), att_block) if p]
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
                        "profiles": serialize_profiles(),
                        "default_profile": "critical_analyst",
                        "dataset_rows": dt.count_jsonl_rows(state.export_path),
                        "error": err,
                    },
                )
                return

            if path_only == "/api/missions":
                all_missions = [*missions.MISSIONS, *state.load_custom_missions()]
                self._send_json(200, {"missions": all_missions})
                return

            if path_only == "/api/sessions":
                self._send_json(200, {"sessions": state.list_sessions()})
                return

            if path_only.startswith("/api/sessions/"):
                sid = path_only.removeprefix("/api/sessions/")
                sess = state.get_session(sid)
                if sess is None:
                    self._send_json(404, {"error": "Session not found"})
                    return
                self._send_json(200, {"session": sess})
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

        def do_DELETE(self) -> None:  # noqa: N802
            path_only = self.path.split("?", 1)[0]
            if path_only.startswith("/api/sessions/"):
                sid = path_only.removeprefix("/api/sessions/")
                if state.delete_session(sid):
                    self._send_json(200, {"ok": True})
                else:
                    self._send_json(404, {"error": "Session not found"})
                return
            if path_only.startswith("/api/missions/custom/"):
                mid = path_only.removeprefix("/api/missions/custom/")
                if state.delete_custom_mission(mid):
                    self._send_json(200, {"ok": True})
                else:
                    self._send_json(404, {"error": "Custom scenario not found"})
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
                    self._send_json(400, {"error": "No completed decision or chat run to export yet."})
                    return
                dt.append_training_jsonl(latest, state.export_path)
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "path": str(state.export_path),
                        "dataset_rows": dt.count_jsonl_rows(state.export_path),
                    },
                )
                return

            if path_only == "/api/dataset/gold":
                user_prompt = str(body.get("user_prompt") or "").strip()
                assistant_md = str(body.get("assistant_markdown") or "").strip()
                sys_prompt = str(body.get("system_prompt") or "")
                if not user_prompt or not assistant_md:
                    self._send_json(400, {"error": "Both user_prompt and assistant_markdown are required."})
                    return
                total = dt.append_gold_jsonl(
                    state.export_path,
                    user_prompt=user_prompt,
                    assistant_markdown=assistant_md,
                    system_prompt=sys_prompt,
                )
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "path": str(state.export_path),
                        "dataset_rows": total,
                    },
                )
                return

            if path_only == "/api/sessions":
                try:
                    saved = state.save_session(body if isinstance(body, dict) else {})
                except ValueError as exc:
                    self._send_json(400, {"error": str(exc)})
                    return
                self._send_json(200, {"ok": True, "session": saved})
                return

            if path_only == "/api/missions/custom":
                saved_mission = state.save_custom_mission(body if isinstance(body, dict) else {})
                self._send_json(200, {"ok": True, "mission": saved_mission})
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
            attachments = body.get("attachments")
            merged_context = _merge_context(context, map_state, attachments)

            provider = str(body.get("provider") or state.default_provider).strip().lower() or "local"
            default_for_provider = state.default_model if provider == "local" else "default"
            model = str(body.get("model") or default_for_provider).strip() or default_for_provider
            profile = str(body.get("profile") or "dispatch").strip().lower() or "dispatch"
            raw_sys_override = body.get("system_prompt")
            custom_system_prompt = str(raw_sys_override) if isinstance(raw_sys_override, str) else None
            default_no_think = not bool(dt.get_profile(profile).get("recommends_think", False))
            no_think = bool(body["no_think"]) if "no_think" in body else default_no_think
            parallel_premortems = body.get("parallel_premortems")
            parallel_opt = bool(parallel_premortems) if isinstance(parallel_premortems, bool) else None
            options = max(2, min(6, int(body.get("options") or 3)))
            history = body.get("history") or []

            job_id = uuid.uuid4().hex
            if mode == "three_pass":
                initial_status = f"[1/3] Framing decision and enumerating {options} options ({provider} // {profile})..."
            elif mode == "two_pass":
                initial_status = f"[1/2] Framing and stress-testing {options} options ({provider} // {profile})..."
            elif mode == "single_pass":
                initial_status = f"[1/1] Running 1-shot baseline ({provider}: {model} // {profile})..."
            else:
                initial_status = f"Streaming assessment ({provider}: {model} // {profile})..."

            with state.lock:
                state.jobs[job_id] = {
                    "id": job_id,
                    "done": False,
                    "status_text": initial_status,
                    "partial_markdown": "",
                    "partial_thinking": "",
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

            def _append_thinking(chunk: str) -> None:
                with state.lock:
                    if job_id in state.jobs:
                        state.jobs[job_id]["partial_thinking"] += chunk

            def _worker() -> None:
                try:
                    client = dt.create_client(
                        provider=provider,
                        base_url=state.base_url,
                        api_key=state.api_key,
                        model=model,
                        max_tokens=4096,
                        timeout=420.0,
                        no_think=no_think,
                    )
                    eff_user_prompt = dt._format_scenario_block(message, merged_context)
                    if mode == "three_pass":
                        result = dt.run_three_pass(
                            client,
                            scenario=message,
                            context=merged_context,
                            num_options=options,
                            quiet=True,
                            on_progress=_update_status,
                            on_delta=_append_delta,
                            profile=profile,
                            custom_system_prompt=custom_system_prompt,
                            parallel_premortems=parallel_opt,
                            on_thinking=_append_thinking,
                        )
                        with state.lock:
                            state.latest_tree_result = result
                        payload = {
                            "mode": "three_pass",
                            "profile": profile,
                            "provider": provider,
                            "model": model,
                            "markdown": result.final_markdown,
                            "thinking": result.combined_thinking(),
                            "effective_system_prompt": result.system_prompt_used,
                            "effective_user_prompt": eff_user_prompt,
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
                            profile=profile,
                            custom_system_prompt=custom_system_prompt,
                            on_thinking=_append_thinking,
                        )
                        with state.lock:
                            state.latest_tree_result = result
                        payload = {
                            "mode": "two_pass",
                            "profile": profile,
                            "provider": provider,
                            "model": model,
                            "markdown": result.final_markdown,
                            "thinking": result.combined_thinking(),
                            "effective_system_prompt": result.system_prompt_used,
                            "effective_user_prompt": eff_user_prompt,
                            "stats_text": dt.format_stats_footer(result),
                            "summary": result.summary_dict(),
                            "enumeration": None,
                            "premortems": [asdict(p) for p in result.premortems],
                        }
                    elif mode == "single_pass":
                        result = dt.run_single_pass(
                            client,
                            scenario=message,
                            context=merged_context,
                            num_options=options,
                            quiet=True,
                            profile=profile,
                            custom_system_prompt=custom_system_prompt,
                            on_delta=_append_delta,
                            on_thinking=_append_thinking,
                        )
                        with state.lock:
                            state.latest_tree_result = result
                        payload = {
                            "mode": "single_pass",
                            "profile": profile,
                            "provider": provider,
                            "model": model,
                            "markdown": result.final_markdown,
                            "thinking": result.combined_thinking(),
                            "effective_system_prompt": result.system_prompt_used,
                            "effective_user_prompt": eff_user_prompt,
                            "stats_text": dt.format_stats_footer(result),
                            "summary": result.summary_dict(),
                        }
                    else:
                        eff_sys = dt.resolve_system_prompt(profile, "chat", custom_system_prompt)
                        outbound: list[dict[str, str]] = []
                        if eff_sys.strip():
                            outbound.append({"role": "system", "content": eff_sys.strip()})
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
                            on_thinking=_append_thinking,
                        )
                        result = dt.RunResult(
                            mode="chat",
                            scenario=message,
                            context=merged_context,
                            model=model,
                            base_url=state.base_url,
                            final_markdown=reply,
                            calls=[stats],
                            profile=profile,
                            system_prompt_used=eff_sys.strip(),
                        )
                        with state.lock:
                            state.latest_tree_result = result
                        payload = {
                            "mode": "chat",
                            "profile": profile,
                            "provider": provider,
                            "model": model,
                            "markdown": reply,
                            "thinking": result.combined_thinking(),
                            "effective_system_prompt": eff_sys.strip(),
                            "effective_user_prompt": user_text,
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
