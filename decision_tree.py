#!/usr/bin/env python3
"""3-pass decision-tree and pre-mortem reasoning harness for local OpenAI-compatible LLMs."""

from __future__ import annotations

import argparse
import codecs
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from typing import Any

DEFAULT_BASE_URL = "http://127.0.0.1:8080/v1"
DEFAULT_API_KEY = "local"
DEFAULT_MODEL = "local"

SYSTEM_ENUMERATE = (
    "You are a disciplined strategic decision analyst. "
    "Frame decisions clearly, surface hidden constraints and unknowns, "
    "and propose genuinely distinct courses of action spanning conservative, "
    "direct, and asymmetric/creative approaches. Return ONLY valid JSON."
)

SYSTEM_PREMORTEM = (
    "You are a thorough risk and safety analyst running a structured pre-mortem. "
    "For a proposed option, examine 1st- and 2nd-order safety consequences, assume the plan "
    "ran into trouble and explain why, identify concrete early-warning checkpoints, and rate "
    "reversibility and cost honestly."
)

SYSTEM_SYNTHESIZE = (
    "You are a senior decision-tree synthesizer. Combine the framing and individual "
    "pre-mortems into a crisp, actionable Markdown decision brief with explicit "
    "branching rules (IF <signal> -> <action>) and zero filler."
)

SYSTEM_SINGLE_PASS = (
    "You are a disciplined strategic decision analyst. Produce a structured Markdown "
    "decision brief covering: (1) Situation & Key Unknowns, (2) Side-by-Side Comparison "
    "Matrix, (3) Branching Decision Tree (IF <signal> -> <action>), (4) Recommended "
    "Primary Path + Fallback Trigger, and (5) Single Highest-Value Question to Answer First."
)


@dataclass
class CallStats:
    """Latency and token telemetry for a single LLM call."""

    stage: str
    wall_seconds: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    predicted_per_second: float | None = None


@dataclass
class Option:
    """A distinct course of action produced in Pass 1."""

    id: str
    name: str
    summary: str
    core_bet: str = ""


@dataclass
class EnumerationResult:
    """Structured output of Pass 1 framing and option enumeration."""

    objective: str
    constraints: list[str]
    unknowns: list[str]
    options: list[Option]
    used_fallback: bool = False
    raw_text: str = ""


@dataclass
class PremortemResult:
    """Structured risk pre-mortem output from Pass 2 for a single option."""

    option_id: str
    option_name: str
    analysis_markdown: str


@dataclass
class RunResult:
    """Complete output and telemetry from a 3-pass or single-pass run."""

    mode: str
    scenario: str
    context: str
    model: str
    base_url: str
    final_markdown: str
    enumeration: EnumerationResult | None = None
    premortems: list[PremortemResult] = field(default_factory=list)
    calls: list[CallStats] = field(default_factory=list)

    def summary_dict(self) -> dict[str, Any]:
        """Compute aggregate timing and token stats across all calls."""
        total_wall = sum(c.wall_seconds for c in self.calls)
        total_prompt = sum(c.prompt_tokens for c in self.calls)
        total_completion = sum(c.completion_tokens for c in self.calls)
        avg_tps = (total_completion / total_wall) if total_wall > 0 and total_completion > 0 else None
        return {
            "num_calls": len(self.calls),
            "total_wall_seconds": round(total_wall, 3),
            "total_prompt_tokens": total_prompt,
            "total_completion_tokens": total_completion,
            "effective_tokens_per_second": round(avg_tps, 2) if avg_tps is not None else None,
        }


def strip_thinking(text: str) -> str:
    """Remove <think>...</think> reasoning blocks emitted by thinking models."""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.IGNORECASE | re.DOTALL)
    # Handle an unclosed <think> tag if generation hit max_tokens mid-thought.
    cleaned = re.sub(r"<think>.*$", "", cleaned, flags=re.IGNORECASE | re.DOTALL)
    return cleaned.strip()


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Extract the first valid JSON object from raw text or fenced markdown blocks."""
    cleaned = strip_thinking(text)
    if not cleaned:
        return None

    candidates: list[str] = []
    for match in re.finditer(r"```(?:json)?\s*(.*?)```", cleaned, flags=re.IGNORECASE | re.DOTALL):
        candidates.append(match.group(1).strip())
    candidates.append(cleaned)

    decoder = json.JSONDecoder()
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

        idx = candidate.find("{")
        while idx != -1:
            try:
                parsed, _ = decoder.raw_decode(candidate[idx:])
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass
            idx = candidate.find("{", idx + 1)

    return None


def _coerce_str_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [line.strip("-* \t") for line in value.splitlines() if line.strip()]
    return []


def fallback_parse_enumeration(text: str, num_options: int) -> EnumerationResult:
    """Parse non-JSON Pass 1 prose into an EnumerationResult so small models don't crash."""
    cleaned = strip_thinking(text)
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]

    options: list[Option] = []
    bullet_re = re.compile(r"^(?:[-*]|\d+[.)]|[A-F][.)])\s+(?:\*\*)?([^:*\n]+?)(?:\*\*)?(?::\s*(.*))?$")
    for ln in lines:
        m = bullet_re.match(ln)
        if m:
            title = m.group(1).strip()
            body = (m.group(2) or title).strip()
            idx = len(options) + 1
            options.append(
                Option(
                    id=f"OPT-{idx}",
                    name=title[:80],
                    summary=body,
                    core_bet="Extracted from unstructured Pass 1 response.",
                )
            )
            if len(options) >= num_options:
                break

    if not options:
        snippet = cleaned[:280] if cleaned else "Evaluate primary course of action."
        options = [
            Option(
                id=f"OPT-{i}",
                name=f"Course of Action {i}",
                summary=snippet if i == 1 else f"Alternative path {i} for the stated scenario.",
                core_bet="Fallback option when Pass 1 returned unstructured output.",
            )
            for i in range(1, num_options + 1)
        ]

    objective = lines[0][:200] if lines else "Determine the best course of action under constraints."
    return EnumerationResult(
        objective=objective,
        constraints=["Parsed from unstructured output; verify hard constraints manually."],
        unknowns=["Key operational assumptions require verification."],
        options=options[:num_options],
        used_fallback=True,
        raw_text=cleaned,
    )


class OpenAICompatClient:
    """Minimal stdlib HTTP client for OpenAI-compatible /v1/chat/completions servers."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        api_key: str = DEFAULT_API_KEY,
        model: str = DEFAULT_MODEL,
        temperature: float = 0.4,
        max_tokens: int = 2048,
        timeout: float = 300.0,
        no_think: bool = False,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.no_think = no_think

    def _build_request(
        self,
        messages: list[dict[str, str]],
        stream: bool = False,
        max_tokens: int | None = None,
    ) -> tuple[str, urllib.request.Request]:
        endpoint = f"{self.base_url}/chat/completions"
        outbound = [{"role": str(m["role"]), "content": str(m["content"])} for m in messages]
        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
            "messages": outbound,
        }
        if stream:
            payload["stream"] = True
            payload["stream_options"] = {"include_usage": True}
        if self.no_think:
            payload["reasoning_effort"] = "none"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=data,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )
        return endpoint, req

    def chat_messages(
        self,
        stage: str,
        messages: list[dict[str, str]],
        max_tokens: int | None = None,
    ) -> tuple[str, CallStats]:
        """Send a multi-turn chat completion request and return (cleaned_text, CallStats)."""
        endpoint, req = self._build_request(messages, stream=False, max_tokens=max_tokens)

        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw_body = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            err_detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code} from {endpoint}: {err_detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            raise RuntimeError(f"Could not reach {endpoint}: {reason}") from exc
        wall = time.perf_counter() - t0

        try:
            body = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Invalid JSON response from {endpoint}: {raw_body[:300]}") from exc

        choices = body.get("choices") or []
        if not choices:
            raise RuntimeError(f"Response from {endpoint} had no choices: {body}")

        message = choices[0].get("message") or {}
        content = (message.get("content") or "").strip()
        if not content:
            content = (message.get("reasoning_content") or "").strip()
        if not content:
            content = (message.get("reasoning") or "").strip()
        cleaned = strip_thinking(content)

        usage = body.get("usage") or {}
        timings = body.get("timings") or {}
        pred_tps = timings.get("predicted_per_second")

        stats = CallStats(
            stage=stage,
            wall_seconds=round(wall, 3),
            prompt_tokens=int(usage.get("prompt_tokens") or 0),
            completion_tokens=int(usage.get("completion_tokens") or 0),
            predicted_per_second=float(pred_tps) if pred_tps is not None else None,
        )
        return cleaned, stats

    def chat_messages_stream(
        self,
        stage: str,
        messages: list[dict[str, str]],
        on_delta: Callable[[str], None] | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, CallStats]:
        """Stream a chat completion via SSE and invoke on_delta for visible text chunks."""
        endpoint, req = self._build_request(messages, stream=True, max_tokens=max_tokens)

        content_parts: list[str] = []
        reasoning_parts: list[str] = []
        usage: dict[str, Any] = {}
        timings: dict[str, Any] = {}
        in_think = False
        pending = ""

        def _emit_visible(chunk: str) -> None:
            nonlocal in_think, pending
            if on_delta is None or not chunk:
                return
            buf = pending + chunk
            pending = ""
            while buf:
                if in_think:
                    end_idx = buf.lower().find("</think>")
                    if end_idx == -1:
                        if len(buf) > 8:
                            buf = buf[-8:]
                        pending = buf
                        return
                    buf = buf[end_idx + len("</think>") :]
                    in_think = False
                else:
                    start_idx = buf.lower().find("<think>")
                    if start_idx == -1:
                        # Hold back trailing partial '<think' prefix if any.
                        lt_idx = buf.rfind("<")
                        if lt_idx != -1 and "<think>".startswith(buf[lt_idx:].lower()):
                            if lt_idx > 0:
                                on_delta(buf[:lt_idx])
                            pending = buf[lt_idx:]
                            return
                        on_delta(buf)
                        return
                    if start_idx > 0:
                        on_delta(buf[:start_idx])
                    buf = buf[start_idx + len("<think>") :]
                    in_think = True

        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                for raw_line in resp:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line or line.startswith(":"):
                        continue
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk_obj = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    if isinstance(chunk_obj.get("usage"), dict) and chunk_obj["usage"]:
                        usage = chunk_obj["usage"]
                    if isinstance(chunk_obj.get("timings"), dict) and chunk_obj["timings"]:
                        timings = chunk_obj["timings"]

                    choices = chunk_obj.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    text_piece = delta.get("content")
                    if isinstance(text_piece, str) and text_piece:
                        content_parts.append(text_piece)
                        _emit_visible(text_piece)
                    else:
                        reason_piece = delta.get("reasoning_content") or delta.get("reasoning")
                        if isinstance(reason_piece, str) and reason_piece:
                            reasoning_parts.append(reason_piece)
        except urllib.error.HTTPError as exc:
            err_detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code} from {endpoint}: {err_detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            raise RuntimeError(f"Could not reach {endpoint}: {reason}") from exc
        wall = time.perf_counter() - t0

        if pending and not in_think and on_delta is not None:
            on_delta(pending)

        raw_text = "".join(content_parts).strip()
        if not raw_text:
            raw_text = "".join(reasoning_parts).strip()
        cleaned = strip_thinking(raw_text)

        pred_tps = timings.get("predicted_per_second")
        stats = CallStats(
            stage=stage,
            wall_seconds=round(wall, 3),
            prompt_tokens=int(usage.get("prompt_tokens") or 0),
            completion_tokens=int(usage.get("completion_tokens") or 0),
            predicted_per_second=float(pred_tps) if pred_tps is not None else None,
        )
        return cleaned, stats

    def chat(self, stage: str, system_prompt: str, user_prompt: str) -> tuple[str, CallStats]:
        """Send a single-turn system+user chat completion request."""
        return self.chat_messages(
            stage,
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )


def find_cli_binary(name: str) -> str | None:
    """Locate a CLI executable on PATH or common macOS Node/Homebrew directories."""
    found = shutil.which(name)
    if found:
        return found

    home = Path.home()
    candidates: list[Path] = [
        Path(f"/opt/homebrew/bin/{name}"),
        Path(f"/usr/local/bin/{name}"),
        *sorted(home.glob(f".local/node-*/bin/{name}"), reverse=True),
        *sorted(home.glob(f".nvm/versions/node/*/bin/{name}"), reverse=True),
    ]
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    return None


def _format_messages_for_cli(messages: list[dict[str, str]]) -> tuple[str, str]:
    """Split system instructions and conversation text for CLI-based LLM runners."""
    sys_parts = [str(m["content"]).strip() for m in messages if m.get("role") == "system" and str(m.get("content") or "").strip()]
    turns = [m for m in messages if m.get("role") != "system" and str(m.get("content") or "").strip()]

    if len(turns) == 1 and turns[0].get("role") == "user":
        conv_text = str(turns[0]["content"]).strip()
    else:
        lines: list[str] = []
        for turn in turns:
            role = str(turn.get("role") or "user").upper()
            lines.append(f"[{role}]\n{str(turn.get('content') or '').strip()}")
        conv_text = "\n\n".join(lines)
    return "\n\n".join(sys_parts), conv_text


def _run_cli_streaming(
    stage: str,
    cmd: list[str],
    stdin_text: str,
    timeout: float,
    on_delta: Callable[[str], None] | None = None,
) -> tuple[str, CallStats]:
    """Execute a local CLI LLM runner, streaming stdout chunks and returning CallStats."""
    t0 = time.perf_counter()
    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=False,
        )
    except OSError as exc:
        raise RuntimeError(f"Failed to launch {cmd[0]}: {exc}") from exc

    timed_out = threading.Event()

    def _on_timeout() -> None:
        timed_out.set()
        proc.kill()

    timer = threading.Timer(timeout, _on_timeout)
    timer.start()

    stderr_chunks: list[bytes] = []

    def _drain_stderr() -> None:
        assert proc.stderr is not None
        while True:
            data = proc.stderr.read(4096)
            if not data:
                break
            stderr_chunks.append(data)

    stderr_thread = threading.Thread(target=_drain_stderr, daemon=True)
    stderr_thread.start()

    decoded_chunks: list[str] = []
    decoder = codecs.getincrementaldecoder("utf-8")("replace")
    try:
        assert proc.stdin is not None
        if stdin_text:
            proc.stdin.write(stdin_text.encode("utf-8"))
        proc.stdin.close()

        assert proc.stdout is not None
        fd = proc.stdout.fileno()
        while True:
            raw = os.read(fd, 512)
            if not raw:
                break
            piece = decoder.decode(raw, final=False)
            if piece:
                decoded_chunks.append(piece)
                if on_delta is not None:
                    on_delta(piece)
        tail = decoder.decode(b"", final=True)
        if tail:
            decoded_chunks.append(tail)
            if on_delta is not None:
                on_delta(tail)
        proc.wait()
    finally:
        timer.cancel()
        stderr_thread.join(timeout=2)
        if proc.stdout is not None:
            proc.stdout.close()
        if proc.stderr is not None:
            proc.stderr.close()

    wall = time.perf_counter() - t0
    raw_out = "".join(decoded_chunks)
    err_out = b"".join(stderr_chunks).decode("utf-8", errors="replace").strip()

    if timed_out.is_set():
        raise RuntimeError(f"{Path(cmd[0]).name} CLI timed out after {int(timeout)}s")
    if proc.returncode != 0:
        detail = err_out or raw_out.strip() or f"exited with status {proc.returncode}"
        raise RuntimeError(f"{Path(cmd[0]).name} CLI error: {detail}")

    cleaned = strip_thinking(raw_out)
    est_prompt = max(1, len(stdin_text) // 4) if stdin_text else 0
    est_completion = max(1, len(cleaned) // 4) if cleaned else 0
    stats = CallStats(
        stage=stage,
        wall_seconds=round(wall, 3),
        prompt_tokens=est_prompt,
        completion_tokens=est_completion,
    )
    return cleaned, stats


class ClaudeCLIClient:
    """Adapter that runs non-interactive `claude -p` as an offline/local-CLI LLM fueler."""

    def __init__(
        self,
        model: str = "default",
        timeout: float = 300.0,
        binary_path: str | None = None,
    ) -> None:
        self.model = model or "default"
        self.timeout = timeout
        self.binary_path = binary_path or find_cli_binary("claude")
        self.base_url = "cli://claude"

    def _build_cmd_and_stdin(self, messages: list[dict[str, str]]) -> tuple[list[str], str]:
        if not self.binary_path:
            raise RuntimeError("Claude CLI ('claude') was not found on PATH.")
        sys_prompt, conv_text = _format_messages_for_cli(messages)
        cmd = [
            self.binary_path,
            "-p",
            "--tools",
            "",
            "--no-session-persistence",
            "--output-format",
            "text",
        ]
        if sys_prompt:
            cmd.extend(["--system-prompt", sys_prompt])
        if self.model not in ("", "default", "local"):
            cmd.extend(["--model", self.model])
        return cmd, conv_text

    def chat_messages(
        self,
        stage: str,
        messages: list[dict[str, str]],
        max_tokens: int | None = None,
    ) -> tuple[str, CallStats]:
        cmd, stdin_text = self._build_cmd_and_stdin(messages)
        return _run_cli_streaming(stage, cmd, stdin_text, self.timeout, on_delta=None)

    def chat_messages_stream(
        self,
        stage: str,
        messages: list[dict[str, str]],
        on_delta: Callable[[str], None] | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, CallStats]:
        cmd, stdin_text = self._build_cmd_and_stdin(messages)
        return _run_cli_streaming(stage, cmd, stdin_text, self.timeout, on_delta=on_delta)

    def chat(self, stage: str, system_prompt: str, user_prompt: str) -> tuple[str, CallStats]:
        return self.chat_messages(
            stage,
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )


class GeminiCLIClient:
    """Adapter that runs non-interactive `gemini -p` as an LLM fueler."""

    def __init__(
        self,
        model: str = "default",
        timeout: float = 300.0,
        binary_path: str | None = None,
    ) -> None:
        self.model = model or "default"
        self.timeout = timeout
        self.binary_path = binary_path or find_cli_binary("gemini")
        self.base_url = "cli://gemini"

    def _build_cmd_and_stdin(self, messages: list[dict[str, str]]) -> tuple[list[str], str]:
        if not self.binary_path:
            raise RuntimeError("Gemini CLI ('gemini') was not found on PATH.")
        sys_prompt, conv_text = _format_messages_for_cli(messages)
        combined = f"System Instructions:\n{sys_prompt}\n\n{conv_text}" if sys_prompt else conv_text
        cmd = [
            self.binary_path,
            "-p",
            "Follow the instructions above and respond directly.",
            "--approval-mode",
            "plan",
            "--output-format",
            "text",
        ]
        if self.model not in ("", "default", "local"):
            cmd.extend(["--model", self.model])
        return cmd, combined

    def chat_messages(
        self,
        stage: str,
        messages: list[dict[str, str]],
        max_tokens: int | None = None,
    ) -> tuple[str, CallStats]:
        cmd, stdin_text = self._build_cmd_and_stdin(messages)
        return _run_cli_streaming(stage, cmd, stdin_text, self.timeout, on_delta=None)

    def chat_messages_stream(
        self,
        stage: str,
        messages: list[dict[str, str]],
        on_delta: Callable[[str], None] | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, CallStats]:
        cmd, stdin_text = self._build_cmd_and_stdin(messages)
        return _run_cli_streaming(stage, cmd, stdin_text, self.timeout, on_delta=on_delta)

    def chat(self, stage: str, system_prompt: str, user_prompt: str) -> tuple[str, CallStats]:
        return self.chat_messages(
            stage,
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )


def create_client(
    provider: str = "local",
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_BASE_URL,
    api_key: str = DEFAULT_API_KEY,
    temperature: float = 0.4,
    max_tokens: int = 2048,
    timeout: float = 300.0,
    no_think: bool = False,
) -> OpenAICompatClient | ClaudeCLIClient | GeminiCLIClient:
    """Instantiate the selected LLM provider client (local OpenAI-compat, Claude CLI, or Gemini CLI)."""
    normalized = (provider or "local").strip().lower()
    if normalized == "claude":
        return ClaudeCLIClient(model=model or "default", timeout=timeout)
    if normalized == "gemini":
        return GeminiCLIClient(model=model or "default", timeout=timeout)
    if normalized == "local":
        return OpenAICompatClient(
            base_url=base_url,
            api_key=api_key,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            no_think=no_think,
        )
    raise RuntimeError(f"Unsupported provider '{provider}'. Choose from: local, claude, gemini.")


def _format_scenario_block(scenario: str, context: str) -> str:
    if context.strip():
        return f"Scenario:\n{scenario.strip()}\n\nConstraints & Context:\n{context.strip()}"
    return f"Scenario:\n{scenario.strip()}"


def pass_enumerate(
    client: OpenAICompatClient,
    scenario: str,
    context: str,
    num_options: int,
) -> tuple[EnumerationResult, CallStats]:
    """Pass 1: Frame the decision and enumerate distinct courses of action."""
    user_prompt = (
        f"{_format_scenario_block(scenario, context)}\n\n"
        f"Generate exactly {num_options} genuinely distinct options spanning conservative/hedged, "
        "direct, and asymmetric/creative approaches.\n"
        "Respond with ONLY a valid JSON object matching this exact schema:\n"
        "{\n"
        '  "objective": "concise statement of the decision goal",\n'
        '  "constraints": ["hard constraint 1", "hard constraint 2"],\n'
        '  "unknowns": ["critical unknown 1", "critical unknown 2"],\n'
        '  "options": [\n'
        "    {\n"
        '      "id": "OPT-1",\n'
        '      "name": "Short descriptive title",\n'
        '      "summary": "Concrete 1-2 sentence description of the action",\n'
        '      "core_bet": "Key assumption that must hold for this option to win"\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    text, stats = client.chat("pass1_enumerate", SYSTEM_ENUMERATE, user_prompt)
    parsed = extract_json_object(text)
    if parsed and isinstance(parsed.get("options"), list) and parsed["options"]:
        options: list[Option] = []
        for idx, raw_opt in enumerate(parsed["options"][:num_options], start=1):
            if isinstance(raw_opt, dict):
                options.append(
                    Option(
                        id=str(raw_opt.get("id") or f"OPT-{idx}").strip(),
                        name=str(raw_opt.get("name") or f"Option {idx}").strip(),
                        summary=str(raw_opt.get("summary") or "").strip(),
                        core_bet=str(raw_opt.get("core_bet") or "").strip(),
                    )
                )
        if options:
            return (
                EnumerationResult(
                    objective=str(parsed.get("objective") or "Evaluate decision options.").strip(),
                    constraints=_coerce_str_list(parsed.get("constraints")),
                    unknowns=_coerce_str_list(parsed.get("unknowns")),
                    options=options,
                    used_fallback=False,
                    raw_text=text,
                ),
                stats,
            )

    return fallback_parse_enumeration(text, num_options), stats


def pass_premortem(
    client: OpenAICompatClient,
    scenario: str,
    context: str,
    enum_res: EnumerationResult,
    option: Option,
) -> tuple[PremortemResult, CallStats]:
    """Pass 2: Run a structured risk pre-mortem and 1st/2nd-order outcome trace for one option."""
    constraints_txt = "\n".join(f"- {c}" for c in enum_res.constraints) or "- None specified"
    unknowns_txt = "\n".join(f"- {u}" for u in enum_res.unknowns) or "- None specified"

    user_prompt = (
        f"{_format_scenario_block(scenario, context)}\n\n"
        f"Objective: {enum_res.objective}\n"
        f"Constraints:\n{constraints_txt}\n"
        f"Key Unknowns:\n{unknowns_txt}\n\n"
        f"Evaluate ONLY this option in isolation:\n"
        f"- ID: {option.id}\n"
        f"- Name: {option.name}\n"
        f"- Summary: {option.summary}\n"
        f"- Core Bet: {option.core_bet}\n\n"
        "Provide concise Markdown with these exact headings:\n"
        "### 1st & 2nd-Order Outcomes\n"
        "- **Best Case:** ...\n"
        "- **Expected Case:** ...\n"
        "- **Worst Case:** ...\n"
        "### Pre-Mortem (Assume It Failed — Why?)\n"
        "- 2-3 specific failure chains\n"
        "### Early-Warning Tripwires\n"
        "- Observable signals that mean abort or pivot\n"
        "### Reversibility & Cost\n"
        "- **Reversibility:** High / Medium / Low (brief reason)\n"
        "- **Time & Resource Cost:** ...\n"
    )

    text, stats = client.chat(f"pass2_premortem_{option.id}", SYSTEM_PREMORTEM, user_prompt)
    return (
        PremortemResult(
            option_id=option.id,
            option_name=option.name,
            analysis_markdown=text,
        ),
        stats,
    )


def pass_synthesize(
    client: OpenAICompatClient,
    scenario: str,
    context: str,
    enum_res: EnumerationResult,
    premortems: list[PremortemResult],
    on_delta: Callable[[str], None] | None = None,
) -> tuple[str, CallStats]:
    """Pass 3: Synthesize Pass 1 framing and Pass 2 pre-mortems into a decision tree."""
    constraints_txt = "\n".join(f"- {c}" for c in enum_res.constraints) or "- None specified"
    unknowns_txt = "\n".join(f"- {u}" for u in enum_res.unknowns) or "- None specified"
    premortem_blocks = "\n\n".join(
        f"## {pm.option_id}: {pm.option_name}\n{pm.analysis_markdown}" for pm in premortems
    )

    user_prompt = (
        f"{_format_scenario_block(scenario, context)}\n\n"
        f"Objective: {enum_res.objective}\n"
        f"Constraints:\n{constraints_txt}\n"
        f"Unknowns:\n{unknowns_txt}\n\n"
        f"Individual Pre-Mortems:\n{premortem_blocks}\n\n"
        "Synthesize all of the above into a final Markdown report with these exact 5 sections:\n"
        "## 1. Situation & Key Unknowns\n"
        "## 2. Side-by-Side Comparison Matrix\n"
        "(Markdown table with columns: Option | Expected Upside | Worst-Case Downside | Reversibility | Key Tripwire)\n"
        "## 3. Branching Decision Tree\n"
        "(Use 4-5 concise bullet points—NOT a code block—each formatted as: - **IF** <observable signal> -> <action/branch>)\n"
        "## 4. Recommended Primary Path + Fallback Trigger\n"
        "## 5. Single Highest-Value Question to Answer First\n"
    )

    if on_delta is not None:
        return client.chat_messages_stream(
            "pass3_synthesize",
            [
                {"role": "system", "content": SYSTEM_SYNTHESIZE},
                {"role": "user", "content": user_prompt},
            ],
            on_delta=on_delta,
        )
    return client.chat("pass3_synthesize", SYSTEM_SYNTHESIZE, user_prompt)


def run_three_pass(
    client: OpenAICompatClient,
    scenario: str,
    context: str = "",
    num_options: int = 3,
    quiet: bool = False,
    on_progress: Callable[[str], None] | None = None,
    on_delta: Callable[[str], None] | None = None,
) -> RunResult:
    """Execute the full 3-pass decision-tree pipeline (1 + N + 1 LLM calls)."""
    calls: list[CallStats] = []

    msg1 = f"[1/3] Framing decision and enumerating {num_options} options..."
    if on_progress is not None:
        on_progress(msg1)
    if not quiet:
        print(msg1, file=sys.stderr)
    enum_res, s1 = pass_enumerate(client, scenario, context, num_options)
    calls.append(s1)
    if not quiet and enum_res.used_fallback:
        print("      Note: Pass 1 returned non-JSON; used fallback parser.", file=sys.stderr)

    premortems: list[PremortemResult] = []
    total_opts = len(enum_res.options)
    for idx, opt in enumerate(enum_res.options, start=1):
        msg2 = f"[2/3] Pre-mortem ({idx}/{total_opts}): {opt.id} — {opt.name}"
        if on_progress is not None:
            on_progress(msg2)
        if not quiet:
            print(msg2, file=sys.stderr)
        pm, s2 = pass_premortem(client, scenario, context, enum_res, opt)
        premortems.append(pm)
        calls.append(s2)

    msg3 = "[3/3] Synthesizing comparison matrix and branching decision tree..."
    if on_progress is not None:
        on_progress(msg3)
    if not quiet:
        print(msg3, file=sys.stderr)
    final_md, s3 = pass_synthesize(client, scenario, context, enum_res, premortems, on_delta=on_delta)
    calls.append(s3)

    return RunResult(
        mode="three_pass",
        scenario=scenario.strip(),
        context=context.strip(),
        model=client.model,
        base_url=client.base_url,
        final_markdown=final_md,
        enumeration=enum_res,
        premortems=premortems,
        calls=calls,
    )


def run_two_pass(
    client: OpenAICompatClient,
    scenario: str,
    context: str = "",
    num_options: int = 3,
    quiet: bool = False,
    on_progress: Callable[[str], None] | None = None,
    on_delta: Callable[[str], None] | None = None,
) -> RunResult:
    """Execute a fast 2-pass decision-tree pipeline (combined analyze + streamed synthesis)."""
    calls: list[CallStats] = []

    msg1 = f"[1/2] Framing and stress-testing {num_options} options..."
    if on_progress is not None:
        on_progress(msg1)
    if not quiet:
        print(msg1, file=sys.stderr)

    analyze_prompt = (
        f"{_format_scenario_block(scenario, context)}\n\n"
        f"Produce crisp bulleted analysis notes (no fluff) covering:\n"
        f"1. **Objective & Hard Constraints**\n"
        f"2. **Top 2-3 Critical Unknowns**\n"
        f"3. **{num_options} Distinct Options** (conservative/hedged, direct, asymmetric):\n"
        "   For each option list: Summary | Best/Expected/Worst outcome | #1 Pre-Mortem failure mode | Reversibility (High/Med/Low) | Early-warning tripwire.\n"
    )
    notes_md, s1 = client.chat_messages(
        "pass1_fast_analyze",
        [
            {"role": "system", "content": SYSTEM_PREMORTEM},
            {"role": "user", "content": analyze_prompt},
        ],
        max_tokens=900,
    )
    calls.append(s1)

    msg2 = "[2/2] Synthesizing comparison matrix and decision tree..."
    if on_progress is not None:
        on_progress(msg2)
    if not quiet:
        print(msg2, file=sys.stderr)

    synth_prompt = (
        f"{_format_scenario_block(scenario, context)}\n\n"
        f"Analysis & Pre-Mortem Notes:\n{notes_md}\n\n"
        "Synthesize into a concise, actionable Markdown brief with these exact 5 sections:\n"
        "## 1. Situation & Key Unknowns\n"
        "## 2. Side-by-Side Comparison Matrix\n"
        "(Markdown table: Option | Expected Upside | Worst-Case Downside | Reversibility | Key Tripwire)\n"
        "## 3. Branching Decision Tree\n"
        "(Use 4-5 concise bullet points—NOT a code block—each formatted as: - **IF** <observable signal> -> <action/branch>)\n"
        "## 4. Recommended Primary Path + Fallback Trigger\n"
        "## 5. Single Highest-Value Question to Answer First\n"
    )
    final_md, s2 = client.chat_messages_stream(
        "pass2_fast_synthesize",
        [
            {"role": "system", "content": SYSTEM_SYNTHESIZE},
            {"role": "user", "content": synth_prompt},
        ],
        on_delta=on_delta,
        max_tokens=1100,
    )
    calls.append(s2)

    return RunResult(
        mode="two_pass",
        scenario=scenario.strip(),
        context=context.strip(),
        model=client.model,
        base_url=client.base_url,
        final_markdown=final_md,
        premortems=[
            PremortemResult(
                option_id="PASS-1",
                option_name="Fast Framing & Pre-Mortem Notes",
                analysis_markdown=notes_md,
            )
        ],
        calls=calls,
    )


def run_single_pass(
    client: OpenAICompatClient,
    scenario: str,
    context: str = "",
    num_options: int = 3,
    quiet: bool = False,
) -> RunResult:
    """Execute a 1-shot baseline decision-tree prompt for latency/quality comparison."""
    if not quiet:
        print("[1/1] Running single-pass baseline...", file=sys.stderr)

    user_prompt = (
        f"{_format_scenario_block(scenario, context)}\n\n"
        f"Compare {num_options} distinct courses of action and return a Markdown report "
        "with these exact 5 sections:\n"
        "## 1. Situation & Key Unknowns\n"
        "## 2. Side-by-Side Comparison Matrix\n"
        "(Columns: Option | Expected Upside | Worst-Case Downside | Reversibility | Key Tripwire)\n"
        "## 3. Branching Decision Tree\n"
        "(Use `IF <observable signal/condition> -> <action/branch>`)\n"
        "## 4. Recommended Primary Path + Fallback Trigger\n"
        "## 5. Single Highest-Value Question to Answer First\n"
    )
    final_md, s1 = client.chat("single_pass", SYSTEM_SINGLE_PASS, user_prompt)
    return RunResult(
        mode="single_pass",
        scenario=scenario.strip(),
        context=context.strip(),
        model=client.model,
        base_url=client.base_url,
        final_markdown=final_md,
        calls=[s1],
    )


def _slugify(text: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (slug[:max_len].strip("-") or "decision")


def save_artifacts(result: RunResult, save_path: Path | None, out_dir: Path | None) -> tuple[Path, Path] | None:
    """Write Markdown report and raw JSON trace if --save or --out-dir was provided."""
    if save_path is None and out_dir is None:
        return None

    if save_path is not None:
        md_path = save_path if save_path.suffix.lower() == ".md" else save_path.with_suffix(".md")
        json_path = md_path.with_suffix(".json")
    else:
        assert out_dir is not None
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        stem = f"{stamp}-{_slugify(result.scenario)}"
        md_path = out_dir / f"{stem}.md"
        json_path = out_dir / f"{stem}.json"

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(result.final_markdown + "\n", encoding="utf-8")

    trace_payload = {
        "mode": result.mode,
        "scenario": result.scenario,
        "context": result.context,
        "model": result.model,
        "base_url": result.base_url,
        "summary": result.summary_dict(),
        "calls": [asdict(c) for c in result.calls],
        "enumeration": asdict(result.enumeration) if result.enumeration else None,
        "premortems": [asdict(p) for p in result.premortems],
        "final_markdown": result.final_markdown,
    }
    json_path.write_text(json.dumps(trace_payload, indent=2) + "\n", encoding="utf-8")
    return md_path, json_path


def append_training_jsonl(result: RunResult, jsonl_path: Path) -> None:
    """Append one OpenAI chat-messages record suitable for future mlx-lm LoRA fine-tuning."""
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    user_msg = _format_scenario_block(result.scenario, result.context)
    record = {
        "messages": [
            {"role": "system", "content": SYSTEM_SINGLE_PASS},
            {"role": "user", "content": user_msg},
            {"role": "assistant", "content": result.final_markdown},
        ]
    }
    with jsonl_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def format_stats_footer(result: RunResult) -> str:
    """Render per-call and aggregate timing/token summary."""
    summary = result.summary_dict()
    parts = [
        f"Mode: {result.mode}",
        f"Calls: {summary['num_calls']}",
        f"Wall: {summary['total_wall_seconds']:.2f}s",
        f"Tokens: {summary['total_prompt_tokens']} prompt / {summary['total_completion_tokens']} completion",
    ]
    if summary["effective_tokens_per_second"] is not None:
        parts.append(f"Effective: {summary['effective_tokens_per_second']:.2f} tok/s")
    server_tps = [c.predicted_per_second for c in result.calls if c.predicted_per_second is not None]
    if server_tps:
        avg_server_tps = sum(server_tps) / len(server_tps)
        parts.append(f"Server decode: {avg_server_tps:.2f} tok/s")
    return " | ".join(parts)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="3-pass decision-tree and pre-mortem reasoning harness for local LLMs."
    )
    parser.add_argument(
        "scenario",
        nargs="?",
        help="Decision scenario text. Omit to use --file, piped stdin, or interactive prompt.",
    )
    parser.add_argument("--file", type=Path, help="Read scenario text from a file.")
    parser.add_argument("--context", default="", help="Optional constraints, budget, or resources.")
    parser.add_argument(
        "--options",
        type=int,
        default=3,
        help="Number of distinct courses of action to enumerate (2-6, default: 3).",
    )
    parser.add_argument(
        "--single-pass",
        action="store_true",
        help="Run a 1-shot baseline instead of the 3-pass pipeline for comparison.",
    )
    parser.add_argument(
        "--two-pass",
        action="store_true",
        help="Run a fast 2-pass pipeline (combined framing/pre-mortems + synthesis).",
    )
    parser.add_argument(
        "--provider",
        choices=["local", "claude", "gemini"],
        default="local",
        help="LLM backend provider: local (Ollama/llama.cpp), claude (Claude CLI), or gemini (Gemini CLI).",
    )
    parser.add_argument(
        "--no-think",
        action="store_true",
        help="Disable hidden reasoning tokens on compatible local servers (e.g. Ollama Qwen 3).",
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"OpenAI-compatible /v1 base URL (default: {DEFAULT_BASE_URL}).",
    )
    parser.add_argument("--api-key", default=DEFAULT_API_KEY, help="Bearer token (default: local).")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Model name sent to API (default: local).")
    parser.add_argument("--temperature", type=float, default=0.4, help="Sampling temperature (default: 0.4).")
    parser.add_argument("--max-tokens", type=int, default=2048, help="Max tokens per call (default: 2048).")
    parser.add_argument("--timeout", type=float, default=300.0, help="HTTP timeout in seconds (default: 300).")
    parser.add_argument("--save", type=Path, help="Save final Markdown report (.md) and trace (.json).")
    parser.add_argument("--out-dir", type=Path, help="Directory to save timestamped .md and .json outputs.")
    parser.add_argument(
        "--export-jsonl",
        type=Path,
        help="Append synthesized trace as a chat-messages JSONL row for future LoRA training.",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress progress and stats on stderr.")
    return parser


def resolve_scenario(args: argparse.Namespace) -> str:
    if args.file is not None:
        return args.file.read_text(encoding="utf-8").strip()
    if args.scenario:
        return args.scenario.strip()
    if not sys.stdin.isatty():
        return sys.stdin.read().strip()
    print("Enter decision scenario (Ctrl-D when done):", file=sys.stderr)
    return sys.stdin.read().strip()


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    scenario = resolve_scenario(args)
    if not scenario:
        parser.error("A non-empty scenario is required (pass positional text, --file, or stdin).")

    num_options = max(2, min(6, args.options))
    model_name = args.model
    if args.provider in ("claude", "gemini") and model_name == DEFAULT_MODEL:
        model_name = "default"
    client = create_client(
        provider=args.provider,
        base_url=args.base_url,
        api_key=args.api_key,
        model=model_name,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        timeout=args.timeout,
        no_think=args.no_think,
    )

    try:
        if args.single_pass:
            result = run_single_pass(client, scenario, args.context, num_options, quiet=args.quiet)
        elif args.two_pass:
            result = run_two_pass(client, scenario, args.context, num_options, quiet=args.quiet)
        else:
            result = run_three_pass(client, scenario, args.context, num_options, quiet=args.quiet)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    saved = save_artifacts(result, args.save, args.out_dir)
    if args.export_jsonl is not None:
        append_training_jsonl(result, args.export_jsonl)

    print(result.final_markdown)
    if not args.quiet:
        print(f"\n--- {format_stats_footer(result)} ---", file=sys.stderr)
        if saved is not None:
            print(f"Saved report: {saved[0]}", file=sys.stderr)
            print(f"Saved trace:  {saved[1]}", file=sys.stderr)
        if args.export_jsonl is not None:
            print(f"Appended JSONL training row: {args.export_jsonl}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
