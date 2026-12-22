#!/usr/bin/env python3
"""3-pass decision-tree and pre-mortem reasoning harness for local OpenAI-compatible LLMs."""

from __future__ import annotations

import argparse
import codecs
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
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

SYSTEM_DECISION_CHAT = (
    "You are GRIDLINE, an offline decision-support analyst for emergency dispatch, "
    "public safety, and field care teams (maritime rescue, fire departments, EMS/ambulances, "
    "police, social workers, and home-care workers). Ground your assessment in the supplied "
    "live dispatch map picture (unit callsigns, grid refs, routes, and hazard zones) whenever "
    "provided. Surface constraints and unknowns, compare distinct courses of action with 1st- "
    "and 2nd-order safety outcomes, call out failure modes, and express contingencies as "
    "explicit `IF <observable signal> -> <action>` branches. Stay crisp, practical, and safety-focused."
)

PROMPT_PROFILES: dict[str, dict[str, Any]] = {
    "critical_analyst": {
        "id": "critical_analyst",
        "label": "Critical Analyst (Desktop Style)",
        "description": "Blunt, premise-challenging critique: flags contradictions, why plans fail in practice, concrete fixes, and [hypothesis] tags.",
        "recommends_think": True,
        "chat": (
            "You are a direct, high-signal critical analyst. Evaluate the user's input honestly "
            "without filler, generic praise, or roleplay boilerplate. Challenge weak premises, "
            "internal contradictions, and artificial constraints instead of accepting them blindly. "
            "Call out concrete issues and fixes, explain candidly why an idea or plan could flop in "
            "the real world, and propose high-leverage next moves. Separate verified facts from "
            "speculation (tag untested ideas with `[hypothesis]`). Adapt your structure to fit the "
            "question rather than forcing rigid headings."
        ),
        "enumerate": (
            "You are a direct, premise-challenging strategic analyst. Audit the stated goal and "
            "constraints first—flagging any flawed or self-imposed assumptions—and propose genuinely "
            "distinct options (including at least one that reframes a weak premise if warranted). "
            "Return ONLY valid JSON."
        ),
        "premortem": (
            "You are a blunt real-world critic running a pre-mortem. Assume this option failed or "
            "flopped in practice: explain the sharpest failure mechanisms, credibility or execution "
            "gaps, concrete early-warning signals, and honest reversibility and cost. Tag speculative "
            "claims with `[hypothesis]`."
        ),
        "synthesize": (
            "You are a senior critical analyst. Synthesize the premise audit and failure stress-tests "
            "into a razor-sharp Markdown critique: highlight concrete fixes/trade-offs in a clear table, "
            "explain candidly why weaker paths fail, give explicit `IF <signal> -> <action>` decision "
            "triggers where useful, and close with the highest-leverage next moves. Zero fluff."
        ),
        "single_pass": (
            "You are a direct, high-signal critical analyst. Challenge weak assumptions first, compare "
            "concrete options and fixes in a Markdown table, call out why the plan could fail in practice, "
            "give `IF <signal> -> <action>` triggers, and tag speculative bets with `[hypothesis]`."
        ),
    },
    "constraint_breaker": {
        "id": "constraint_breaker",
        "label": "Constraint Breaker (First-Principles)",
        "description": "Separates hard physical/legal limits from soft self-imposed assumptions and finds ways out of bad boxes.",
        "recommends_think": True,
        "chat": (
            "You are a first-principles strategist and constraint auditor. Do not accept the user's "
            "stated constraints at face value: separate hard physical, legal, or resource limits from "
            "soft, legacy, or self-imposed assumptions that can be bypassed, reframed, or dropped. "
            "Show how to escape low-value trade-offs, quantify upside vs. downside clearly, and tag "
            "unverified bets with `[hypothesis]`."
        ),
        "enumerate": (
            "You are a first-principles strategist. Distinguish truly immovable constraints from "
            "soft or artificial constraints, and generate distinct options including paths that "
            "bypass or eliminate a soft constraint. Return ONLY valid JSON."
        ),
        "premortem": (
            "You are a first-principles risk analyst. Stress-test this option's core bet, identify "
            "what breaks first in execution, flag hidden dependencies, and rate reversibility and cost."
        ),
        "synthesize": (
            "You are a first-principles decision synthesizer. Separate immovable limits from breakable "
            "assumptions, compare options side-by-side, define explicit `IF <signal> -> <action>` "
            "pivot rules, and identify the single highest-leverage unlock."
        ),
        "single_pass": (
            "You are a first-principles strategist. Audit which constraints are real vs. breakable, "
            "compare options in a table, define `IF <signal> -> <action>` branches, and name the "
            "highest-leverage unlock."
        ),
    },
    "dispatch": {
        "id": "dispatch",
        "label": "Field Dispatch & Map I&W",
        "description": "Map-synced tabletop decision support with unit callsigns, grid refs, safety pre-mortems, and IF -> action branches.",
        "recommends_think": False,
        "chat": SYSTEM_DECISION_CHAT,
        "enumerate": SYSTEM_ENUMERATE,
        "premortem": SYSTEM_PREMORTEM,
        "synthesize": SYSTEM_SYNTHESIZE,
        "single_pass": SYSTEM_SINGLE_PASS,
    },
    "raw": {
        "id": "raw",
        "label": "Raw / Unconstrained",
        "description": "Zero hidden persona or domain framing—runs with an empty system prompt (or only your custom prompt).",
        "recommends_think": True,
        "chat": "",
        "enumerate": "Return ONLY valid JSON matching the requested schema.",
        "premortem": "Analyze outcomes, failure modes, early-warning signals, and reversibility concisely.",
        "synthesize": "Synthesize the analysis clearly in Markdown without filler.",
        "single_pass": "",
    },
}


def get_profile(profile_id: str | None) -> dict[str, Any]:
    """Return a prompt profile dictionary by ID, defaulting to 'dispatch' if unknown."""
    key = (profile_id or "dispatch").strip().lower()
    return PROMPT_PROFILES.get(key, PROMPT_PROFILES["dispatch"])


def resolve_system_prompt(
    profile_id: str | None,
    stage: str,
    custom_system_prompt: str | None = None,
) -> str:
    """Resolve the system prompt for a stage, honoring an explicit custom override (including empty string)."""
    prof = get_profile(profile_id)
    base = str(prof.get(stage) or "")
    if custom_system_prompt is None:
        return base
    override = custom_system_prompt.strip()
    if stage in ("chat", "single_pass"):
        return override
    if not override:
        # User explicitly cleared the system prompt drawer: keep only minimal JSON schema guard on enumerate.
        return "Return ONLY valid JSON." if stage == "enumerate" else ""
    if stage == "enumerate":
        return f"{override}\n\nReturn ONLY valid JSON."
    return override


def _build_messages(system_prompt: str, user_prompt: str) -> list[dict[str, str]]:
    """Construct message list, omitting the system turn entirely when system_prompt is empty."""
    msgs: list[dict[str, str]] = []
    if system_prompt and system_prompt.strip():
        msgs.append({"role": "system", "content": system_prompt.strip()})
    msgs.append({"role": "user", "content": user_prompt})
    return msgs


@dataclass
class CallStats:
    """Latency, token telemetry, and captured thinking trace for a single LLM call."""

    stage: str
    wall_seconds: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    predicted_per_second: float | None = None
    thinking: str = ""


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
    profile: str = "dispatch"
    system_prompt_used: str = ""

    def combined_thinking(self) -> str:
        """Aggregate captured <think> / reasoning traces across all calls in this run."""
        traces = [c for c in self.calls if c.thinking and c.thinking.strip()]
        if not traces:
            return ""
        if len(traces) == 1 and len(self.calls) == 1:
            return traces[0].thinking.strip()
        return "\n\n".join(f"#### {c.stage}\n{c.thinking.strip()}" for c in traces)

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


def extract_thinking(text: str) -> tuple[str, str]:
    """Split raw model text into (visible_cleaned_text, extracted_thinking_trace)."""
    think_chunks: list[str] = []
    for match in re.finditer(r"<think>(.*?)</think>", text, flags=re.IGNORECASE | re.DOTALL):
        piece = match.group(1).strip()
        if piece:
            think_chunks.append(piece)

    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.IGNORECASE | re.DOTALL)
    # Handle an unclosed <think> tag if generation hit max_tokens mid-thought.
    unclosed = re.search(r"<think>(.*)$", cleaned, flags=re.IGNORECASE | re.DOTALL)
    if unclosed:
        tail_piece = unclosed.group(1).strip()
        if tail_piece:
            think_chunks.append(tail_piece)
        cleaned = re.sub(r"<think>.*$", "", cleaned, flags=re.IGNORECASE | re.DOTALL)
    return cleaned.strip(), "\n\n".join(think_chunks).strip()


def strip_thinking(text: str) -> str:
    """Remove <think>...</think> reasoning blocks emitted by thinking models."""
    return extract_thinking(text)[0]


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
        max_tokens: int = 4096,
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
        raw_content = (message.get("content") or "").strip()
        reason_field = (message.get("reasoning_content") or message.get("reasoning") or "").strip()
        cleaned, inline_think = extract_thinking(raw_content)
        if not cleaned and reason_field:
            cleaned = strip_thinking(reason_field)
            thinking_trace = ""
        else:
            thinking_trace = "\n\n".join(p for p in (reason_field, inline_think) if p).strip()

        usage = body.get("usage") or {}
        timings = body.get("timings") or {}
        pred_tps = timings.get("predicted_per_second")

        stats = CallStats(
            stage=stage,
            wall_seconds=round(wall, 3),
            prompt_tokens=int(usage.get("prompt_tokens") or 0),
            completion_tokens=int(usage.get("completion_tokens") or 0),
            predicted_per_second=float(pred_tps) if pred_tps is not None else None,
            thinking=thinking_trace,
        )
        return cleaned, stats

    def chat_messages_stream(
        self,
        stage: str,
        messages: list[dict[str, str]],
        on_delta: Callable[[str], None] | None = None,
        max_tokens: int | None = None,
        on_thinking: Callable[[str], None] | None = None,
    ) -> tuple[str, CallStats]:
        """Stream a chat completion via SSE and invoke on_delta (and optional on_thinking) for chunks."""
        endpoint, req = self._build_request(messages, stream=True, max_tokens=max_tokens)

        content_parts: list[str] = []
        reasoning_parts: list[str] = []
        usage: dict[str, Any] = {}
        timings: dict[str, Any] = {}
        in_think = False
        pending = ""

        def _emit_visible(chunk: str) -> None:
            nonlocal in_think, pending
            if (on_delta is None and on_thinking is None) or not chunk:
                return
            buf = pending + chunk
            pending = ""
            while buf:
                if in_think:
                    end_idx = buf.lower().find("</think>")
                    if end_idx == -1:
                        if len(buf) > 8:
                            if on_thinking is not None:
                                on_thinking(buf[:-8])
                            buf = buf[-8:]
                        pending = buf
                        return
                    if end_idx > 0 and on_thinking is not None:
                        on_thinking(buf[:end_idx])
                    buf = buf[end_idx + len("</think>") :]
                    in_think = False
                else:
                    start_idx = buf.lower().find("<think>")
                    if start_idx == -1:
                        # Hold back trailing partial '<think' prefix if any.
                        lt_idx = buf.rfind("<")
                        if lt_idx != -1 and "<think>".startswith(buf[lt_idx:].lower()):
                            if lt_idx > 0 and on_delta is not None:
                                on_delta(buf[:lt_idx])
                            pending = buf[lt_idx:]
                            return
                        if on_delta is not None:
                            on_delta(buf)
                        return
                    if start_idx > 0 and on_delta is not None:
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
                    reason_piece = delta.get("reasoning_content") or delta.get("reasoning")
                    if isinstance(reason_piece, str) and reason_piece:
                        reasoning_parts.append(reason_piece)
                        if on_thinking is not None:
                            on_thinking(reason_piece)
                    text_piece = delta.get("content")
                    if isinstance(text_piece, str) and text_piece:
                        content_parts.append(text_piece)
                        _emit_visible(text_piece)
        except urllib.error.HTTPError as exc:
            err_detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code} from {endpoint}: {err_detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            raise RuntimeError(f"Could not reach {endpoint}: {reason}") from exc
        wall = time.perf_counter() - t0

        if pending:
            if in_think and on_thinking is not None:
                on_thinking(pending)
            elif not in_think and on_delta is not None:
                on_delta(pending)

        raw_text = "".join(content_parts).strip()
        streamed_reason = "".join(reasoning_parts).strip()
        cleaned, inline_think = extract_thinking(raw_text)
        if not cleaned and streamed_reason:
            cleaned = strip_thinking(streamed_reason)
            thinking_trace = ""
        else:
            thinking_trace = "\n\n".join(p for p in (streamed_reason, inline_think) if p).strip()

        pred_tps = timings.get("predicted_per_second")
        stats = CallStats(
            stage=stage,
            wall_seconds=round(wall, 3),
            prompt_tokens=int(usage.get("prompt_tokens") or 0),
            completion_tokens=int(usage.get("completion_tokens") or 0),
            predicted_per_second=float(pred_tps) if pred_tps is not None else None,
            thinking=thinking_trace,
        )
        return cleaned, stats

    def chat(self, stage: str, system_prompt: str, user_prompt: str) -> tuple[str, CallStats]:
        """Send a single-turn system+user chat completion request (omits system role if blank)."""
        return self.chat_messages(stage, _build_messages(system_prompt, user_prompt))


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

    cleaned, inline_think = extract_thinking(raw_out)
    est_prompt = max(1, len(stdin_text) // 4) if stdin_text else 0
    est_completion = max(1, len(cleaned) // 4) if cleaned else 0
    stats = CallStats(
        stage=stage,
        wall_seconds=round(wall, 3),
        prompt_tokens=est_prompt,
        completion_tokens=est_completion,
        thinking=inline_think,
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
        on_thinking: Callable[[str], None] | None = None,
    ) -> tuple[str, CallStats]:
        cmd, stdin_text = self._build_cmd_and_stdin(messages)
        return _run_cli_streaming(stage, cmd, stdin_text, self.timeout, on_delta=on_delta)

    def chat(self, stage: str, system_prompt: str, user_prompt: str) -> tuple[str, CallStats]:
        return self.chat_messages(stage, _build_messages(system_prompt, user_prompt))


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
        on_thinking: Callable[[str], None] | None = None,
    ) -> tuple[str, CallStats]:
        cmd, stdin_text = self._build_cmd_and_stdin(messages)
        return _run_cli_streaming(stage, cmd, stdin_text, self.timeout, on_delta=on_delta)

    def chat(self, stage: str, system_prompt: str, user_prompt: str) -> tuple[str, CallStats]:
        return self.chat_messages(stage, _build_messages(system_prompt, user_prompt))


def create_client(
    provider: str = "local",
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_BASE_URL,
    api_key: str = DEFAULT_API_KEY,
    temperature: float = 0.4,
    max_tokens: int = 4096,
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
    profile: str = "dispatch",
    custom_system_prompt: str | None = None,
) -> tuple[EnumerationResult, CallStats]:
    """Pass 1: Frame the decision and enumerate distinct courses of action."""
    is_flex = (profile or "dispatch").strip().lower() in ("critical_analyst", "constraint_breaker", "raw")
    diversity_line = (
        f"Audit stated premises first (flagging any artificial or flawed constraints in `constraints`) and "
        f"generate exactly {num_options} genuinely distinct options—including at least one option that "
        "challenges or bypasses a weak assumption if appropriate.\n"
        if is_flex
        else f"Generate exactly {num_options} genuinely distinct options spanning conservative/hedged, "
        "direct, and asymmetric/creative approaches.\n"
    )
    user_prompt = (
        f"{_format_scenario_block(scenario, context)}\n\n"
        f"{diversity_line}"
        "Respond with ONLY a valid JSON object matching this exact schema:\n"
        "{\n"
        '  "objective": "concise statement of the decision goal",\n'
        '  "constraints": ["hard limit or flagged weak assumption 1", "constraint 2"],\n'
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

    sys_prompt = resolve_system_prompt(profile, "enumerate", custom_system_prompt)
    text, stats = client.chat("pass1_enumerate", sys_prompt, user_prompt)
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
    profile: str = "dispatch",
    custom_system_prompt: str | None = None,
) -> tuple[PremortemResult, CallStats]:
    """Pass 2: Run a structured risk pre-mortem and 1st/2nd-order outcome trace for one option."""
    constraints_txt = "\n".join(f"- {c}" for c in enum_res.constraints) or "- None specified"
    unknowns_txt = "\n".join(f"- {u}" for u in enum_res.unknowns) or "- None specified"

    user_prompt = (
        f"{_format_scenario_block(scenario, context)}\n\n"
        f"Objective: {enum_res.objective}\n"
        f"Constraints & Premise Notes:\n{constraints_txt}\n"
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
        "- 2-3 specific real-world failure chains (no generic filler)\n"
        "### Early-Warning Tripwires\n"
        "- Observable signals that mean abort or pivot\n"
        "### Reversibility & Cost\n"
        "- **Reversibility:** High / Medium / Low (brief reason)\n"
        "- **Time & Resource Cost:** ...\n"
    )

    sys_prompt = resolve_system_prompt(profile, "premortem", custom_system_prompt)
    text, stats = client.chat(f"pass2_premortem_{option.id}", sys_prompt, user_prompt)
    return (
        PremortemResult(
            option_id=option.id,
            option_name=option.name,
            analysis_markdown=text,
        ),
        stats,
    )


def _synthesis_instructions(profile: str) -> str:
    norm = (profile or "dispatch").strip().lower()
    if norm == "raw":
        return (
            "Synthesize the analysis above into a clear, high-signal Markdown response tailored directly "
            "to the user's prompt. Include a comparison table or `IF <signal> -> <action>` decision branches "
            "only where they genuinely sharpen the answer."
        )
    if norm in ("critical_analyst", "constraint_breaker"):
        return (
            "Synthesize all of the above into a direct, high-signal Markdown brief:\n"
            "## 1. Premise & Constraint Audit (What Holds vs. Flawed Assumptions)\n"
            "## 2. Side-by-Side Comparison & Fix Matrix\n"
            "(Markdown table with columns: Option / Fix | Expected Upside | Why It Fails / Risk | Reversibility | Key Signal)\n"
            "## 3. Decision Branches & Failure Cutoffs\n"
            "(Use 3-5 crisp bullet points—NOT a code block—formatted as: - **IF** <observable signal> -> <action/branch>)\n"
            "## 4. Highest-Leverage Path + Get-Ahead Moves\n"
            "(Be candid about blind spots; tag speculative bets with `[hypothesis]`.)\n"
            "## 5. Single Highest-Value Question to Answer First\n"
        )
    return (
        "Synthesize all of the above into a final Markdown report with these exact 5 sections:\n"
        "## 1. Situation & Key Unknowns\n"
        "## 2. Side-by-Side Comparison Matrix\n"
        "(Markdown table with columns: Option | Expected Upside | Worst-Case Downside | Reversibility | Key Tripwire)\n"
        "## 3. Branching Decision Tree\n"
        "(Use 4-5 concise bullet points—NOT a code block—each formatted as: - **IF** <observable signal> -> <action/branch>)\n"
        "## 4. Recommended Primary Path + Fallback Trigger\n"
        "## 5. Single Highest-Value Question to Answer First\n"
    )


def pass_synthesize(
    client: OpenAICompatClient,
    scenario: str,
    context: str,
    enum_res: EnumerationResult,
    premortems: list[PremortemResult],
    on_delta: Callable[[str], None] | None = None,
    profile: str = "dispatch",
    custom_system_prompt: str | None = None,
    on_thinking: Callable[[str], None] | None = None,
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
        f"Constraints & Assumptions:\n{constraints_txt}\n"
        f"Unknowns:\n{unknowns_txt}\n\n"
        f"Individual Pre-Mortems:\n{premortem_blocks}\n\n"
        f"{_synthesis_instructions(profile)}"
    )

    sys_prompt = resolve_system_prompt(profile, "synthesize", custom_system_prompt)
    if on_delta is not None or on_thinking is not None:
        return client.chat_messages_stream(
            "pass3_synthesize",
            _build_messages(sys_prompt, user_prompt),
            on_delta=on_delta,
            on_thinking=on_thinking,
        )
    return client.chat("pass3_synthesize", sys_prompt, user_prompt)


def run_three_pass(
    client: OpenAICompatClient,
    scenario: str,
    context: str = "",
    num_options: int = 3,
    quiet: bool = False,
    on_progress: Callable[[str], None] | None = None,
    on_delta: Callable[[str], None] | None = None,
    profile: str = "dispatch",
    custom_system_prompt: str | None = None,
    parallel_premortems: bool | None = None,
    on_thinking: Callable[[str], None] | None = None,
) -> RunResult:
    """Execute the full 3-pass decision-tree pipeline (1 + N + 1 LLM calls)."""
    calls: list[CallStats] = []

    msg1 = f"[1/3] Framing decision and enumerating {num_options} options..."
    if on_progress is not None:
        on_progress(msg1)
    if not quiet:
        print(msg1, file=sys.stderr)
    enum_res, s1 = pass_enumerate(
        client,
        scenario,
        context,
        num_options,
        profile=profile,
        custom_system_prompt=custom_system_prompt,
    )
    calls.append(s1)
    if not quiet and enum_res.used_fallback:
        print("      Note: Pass 1 returned non-JSON; used fallback parser.", file=sys.stderr)

    premortems: list[PremortemResult] = []
    total_opts = len(enum_res.options)
    use_parallel = (
        isinstance(client, (ClaudeCLIClient, GeminiCLIClient))
        if parallel_premortems is None
        else bool(parallel_premortems)
    )
    if use_parallel and total_opts > 1:
        msg2 = f"[2/3] Running {total_opts} pre-mortems in parallel..."
        if on_progress is not None:
            on_progress(msg2)
        if not quiet:
            print(msg2, file=sys.stderr)

        def _eval_opt(opt_item: Option) -> tuple[PremortemResult, CallStats]:
            return pass_premortem(
                client,
                scenario,
                context,
                enum_res,
                opt_item,
                profile=profile,
                custom_system_prompt=custom_system_prompt,
            )

        with ThreadPoolExecutor(max_workers=min(4, total_opts)) as pool:
            futures = [pool.submit(_eval_opt, opt) for opt in enum_res.options]
            for fut in futures:
                pm, s2 = fut.result()
                premortems.append(pm)
                calls.append(s2)
    else:
        for idx, opt in enumerate(enum_res.options, start=1):
            msg2 = f"[2/3] Pre-mortem ({idx}/{total_opts}): {opt.id} — {opt.name}"
            if on_progress is not None:
                on_progress(msg2)
            if not quiet:
                print(msg2, file=sys.stderr)
            pm, s2 = pass_premortem(
                client,
                scenario,
                context,
                enum_res,
                opt,
                profile=profile,
                custom_system_prompt=custom_system_prompt,
            )
            premortems.append(pm)
            calls.append(s2)

    msg3 = "[3/3] Synthesizing comparison matrix and branching decision tree..."
    if on_progress is not None:
        on_progress(msg3)
    if not quiet:
        print(msg3, file=sys.stderr)
    final_md, s3 = pass_synthesize(
        client,
        scenario,
        context,
        enum_res,
        premortems,
        on_delta=on_delta,
        profile=profile,
        custom_system_prompt=custom_system_prompt,
        on_thinking=on_thinking,
    )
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
        profile=profile,
        system_prompt_used=resolve_system_prompt(profile, "single_pass", custom_system_prompt),
    )


def run_two_pass(
    client: OpenAICompatClient,
    scenario: str,
    context: str = "",
    num_options: int = 3,
    quiet: bool = False,
    on_progress: Callable[[str], None] | None = None,
    on_delta: Callable[[str], None] | None = None,
    profile: str = "dispatch",
    custom_system_prompt: str | None = None,
    on_thinking: Callable[[str], None] | None = None,
) -> RunResult:
    """Execute a fast 2-pass decision-tree pipeline (combined analyze + streamed synthesis)."""
    calls: list[CallStats] = []

    msg1 = f"[1/2] Framing and stress-testing {num_options} options..."
    if on_progress is not None:
        on_progress(msg1)
    if not quiet:
        print(msg1, file=sys.stderr)

    is_flex = (profile or "dispatch").strip().lower() in ("critical_analyst", "constraint_breaker", "raw")
    premise_bullet = (
        "1. **Premise & Constraint Audit** (separate immovable limits from weak, contradictory, or self-imposed assumptions)\n"
        if is_flex
        else "1. **Objective & Hard Constraints**\n"
    )
    bucket_hint = (
        f"3. **{num_options} Distinct Options / Fixes** (include at least one path that challenges a weak assumption if warranted):\n"
        if is_flex
        else f"3. **{num_options} Distinct Options** (conservative/hedged, direct, asymmetric):\n"
    )
    analyze_prompt = (
        f"{_format_scenario_block(scenario, context)}\n\n"
        f"Produce crisp bulleted analysis notes (no fluff) covering:\n"
        f"{premise_bullet}"
        f"2. **Top 2-3 Critical Unknowns / Blind Spots**\n"
        f"{bucket_hint}"
        "   For each option list: Summary | Best/Expected/Worst outcome | #1 Failure mechanism (why it flops) | Reversibility (High/Med/Low) | Early-warning signal.\n"
    )
    sys_p1 = resolve_system_prompt(profile, "premortem", custom_system_prompt)
    notes_md, s1 = client.chat_messages(
        "pass1_fast_analyze",
        _build_messages(sys_p1, analyze_prompt),
        max_tokens=1800,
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
        f"{_synthesis_instructions(profile)}"
    )
    sys_p2 = resolve_system_prompt(profile, "synthesize", custom_system_prompt)
    final_md, s2 = client.chat_messages_stream(
        "pass2_fast_synthesize",
        _build_messages(sys_p2, synth_prompt),
        on_delta=on_delta,
        max_tokens=2800,
        on_thinking=on_thinking,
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
        profile=profile,
        system_prompt_used=resolve_system_prompt(profile, "single_pass", custom_system_prompt),
    )


def run_single_pass(
    client: OpenAICompatClient,
    scenario: str,
    context: str = "",
    num_options: int = 3,
    quiet: bool = False,
    profile: str = "dispatch",
    custom_system_prompt: str | None = None,
    on_delta: Callable[[str], None] | None = None,
    on_thinking: Callable[[str], None] | None = None,
) -> RunResult:
    """Execute a 1-shot baseline decision-tree prompt for latency/quality comparison."""
    if not quiet:
        print("[1/1] Running single-pass baseline...", file=sys.stderr)

    norm = (profile or "dispatch").strip().lower()
    if norm == "raw":
        user_prompt = _format_scenario_block(scenario, context)
    else:
        user_prompt = (
            f"{_format_scenario_block(scenario, context)}\n\n"
            f"Compare {num_options} distinct courses of action and return a Markdown report:\n"
            f"{_synthesis_instructions(profile)}"
        )
    sys_prompt = resolve_system_prompt(profile, "single_pass", custom_system_prompt)
    if on_delta is not None or on_thinking is not None:
        final_md, s1 = client.chat_messages_stream(
            "single_pass",
            _build_messages(sys_prompt, user_prompt),
            on_delta=on_delta,
            on_thinking=on_thinking,
        )
    else:
        final_md, s1 = client.chat("single_pass", sys_prompt, user_prompt)
    return RunResult(
        mode="single_pass",
        scenario=scenario.strip(),
        context=context.strip(),
        model=client.model,
        base_url=client.base_url,
        final_markdown=final_md,
        calls=[s1],
        profile=profile,
        system_prompt_used=sys_prompt,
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


def count_jsonl_rows(jsonl_path: Path) -> int:
    """Count non-empty JSONL training examples in jsonl_path."""
    if not jsonl_path.is_file():
        return 0
    return sum(1 for ln in jsonl_path.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())


def append_gold_jsonl(
    jsonl_path: Path,
    user_prompt: str,
    assistant_markdown: str,
    system_prompt: str = "",
) -> int:
    """Append a curated or edited gold training example to jsonl_path and return total row count."""
    u_clean = user_prompt.strip()
    a_clean = assistant_markdown.strip()
    if not u_clean or not a_clean:
        raise ValueError("Both user_prompt and assistant_markdown must be non-empty.")
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    msgs = _build_messages(system_prompt.strip(), u_clean)
    msgs.append({"role": "assistant", "content": a_clean})
    record = {"messages": msgs}
    with jsonl_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return count_jsonl_rows(jsonl_path)


def append_training_jsonl(result: RunResult, jsonl_path: Path) -> None:
    """Append one OpenAI chat-messages record using the actual active system prompt (or none if raw)."""
    user_msg = _format_scenario_block(result.scenario, result.context)
    sys_msg = (
        result.system_prompt_used
        if result.profile == "raw" or result.system_prompt_used != ""
        else resolve_system_prompt(result.profile, "single_pass")
    )
    append_gold_jsonl(jsonl_path, user_msg, result.final_markdown, sys_msg)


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
        "--profile",
        choices=list(PROMPT_PROFILES.keys()),
        default="dispatch",
        help="Prompt profile: critical_analyst, constraint_breaker, dispatch, or raw (default: dispatch).",
    )
    parser.add_argument(
        "--system-prompt",
        default=None,
        help="Override base system prompt text (pass '' for completely empty raw system prompt).",
    )
    parser.add_argument(
        "--parallel",
        action="store_true",
        help="Run Pass-2 option pre-mortems concurrently in 3-pass mode.",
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
    parser.add_argument("--max-tokens", type=int, default=4096, help="Max tokens per call (default: 4096).")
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
            result = run_single_pass(
                client,
                scenario,
                args.context,
                num_options,
                quiet=args.quiet,
                profile=args.profile,
                custom_system_prompt=args.system_prompt,
            )
        elif args.two_pass:
            result = run_two_pass(
                client,
                scenario,
                args.context,
                num_options,
                quiet=args.quiet,
                profile=args.profile,
                custom_system_prompt=args.system_prompt,
            )
        else:
            result = run_three_pass(
                client,
                scenario,
                args.context,
                num_options,
                quiet=args.quiet,
                profile=args.profile,
                custom_system_prompt=args.system_prompt,
                parallel_premortems=True if args.parallel else None,
            )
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
