#!/usr/bin/env python3
"""Unit and integration tests for decision_tree.py using a local mock OpenAI HTTP server."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request

import decision_tree as dt
import gridline
import missions


class MockLLMState:
    """Thread-safe state shared by the mock OpenAI-compatible HTTP server."""

    def __init__(self, mode: str = "json") -> None:
        self.mode = mode
        self.requests: list[dict] = []
        self.lock = threading.Lock()


def make_handler(state: MockLLMState):
    class MockHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:  # noqa: N802
            if self.path.split("?", 1)[0] == "/v1/models":
                encoded = json.dumps({"object": "list", "data": [{"id": "mock-qwen3"}]}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/v1/chat/completions":
                self.send_response(404)
                self.end_headers()
                return

            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            payload = json.loads(raw)

            with state.lock:
                state.requests.append(payload)
                call_idx = len(state.requests)

            system_msg = next((m["content"] for m in payload["messages"] if m.get("role") == "system"), "")
            user_msg = payload["messages"][-1]["content"]

            if state.mode == "prose_fallback" and "Return ONLY valid JSON" in system_msg:
                content = (
                    "<think>Internal thinking trace to strip.</think>\n"
                    "1. **Conservative Hedge**: Wait 48 hours and gather more telemetry.\n"
                    "2. **Direct Launch**: Ship to 10% canary users right now.\n"
                    "3. **Asymmetric Pivot**: Partner with an existing vendor for immediate coverage."
                )
            elif "Return ONLY valid JSON" in system_msg:
                content = (
                    "<think>Evaluating options carefully...</think>\n"
                    "```json\n"
                    "{\n"
                    '  "objective": "Minimize operational risk while shipping on schedule",\n'
                    '  "constraints": ["2-week deadline", "Zero downtime budget"],\n'
                    '  "unknowns": ["Peak weekend traffic volume", "Vendor SLA reliability"],\n'
                    '  "options": [\n'
                    '    {"id": "OPT-1", "name": "Staged Canary", "summary": "Roll out to 5% traffic first.", "core_bet": "Metrics surface regressions quickly."},\n'
                    '    {"id": "OPT-2", "name": "Full Cutover", "summary": "Switch all traffic at off-peak hours.", "core_bet": "Rollback script works cleanly."},\n'
                    '    {"id": "OPT-3", "name": "Dual-Write Shadow", "summary": "Mirror traffic without user impact.", "core_bet": "Extra compute stays within budget."}\n'
                    "  ]\n"
                    "}\n"
                    "```"
                )
            elif "structured pre-mortem" in system_msg:
                content = (
                    "### 1st & 2nd-Order Outcomes\n"
                    "- **Best Case:** Clean signal within 24h.\n"
                    "- **Expected Case:** Minor tuning required.\n"
                    "- **Worst Case:** Silent data drift.\n"
                    "### Pre-Mortem (Assume It Failed — Why?)\n"
                    "- Alert thresholds were too loose.\n"
                    "### Early-Warning Tripwires\n"
                    "- Error rate > 1% for 5 minutes.\n"
                    "### Reversibility & Cost\n"
                    "- **Reversibility:** High\n"
                    "- **Time & Resource Cost:** 1 engineer-day."
                )
            else:
                content = (
                    "## 1. Situation & Key Unknowns\n"
                    f"Analyzed scenario (call #{call_idx}).\n\n"
                    "## 2. Side-by-Side Comparison Matrix\n"
                    "| Option | Expected Upside | Worst-Case Downside | Reversibility | Key Tripwire |\n"
                    "| --- | --- | --- | --- | --- |\n"
                    "| OPT-1 | Safe signal | Slow rollout | High | Error rate > 1% |\n\n"
                    "## 3. Branching Decision Tree\n"
                    "- IF error rate > 1% for 5m -> Roll back immediately.\n"
                    "- IF canary clean for 24h -> Expand to 50%.\n\n"
                    "## 4. Recommended Primary Path + Fallback Trigger\n"
                    "Start with OPT-1; fall back if error rate exceeds 1%.\n\n"
                    "## 5. Single Highest-Value Question to Answer First\n"
                    "Can we verify automated rollback latency in staging before launch?"
                )

            if payload.get("stream"):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                mid = max(1, len(content) // 2)
                for chunk_text in (content[:mid], content[mid:]):
                    ev = {
                        "id": f"mock-{call_idx}",
                        "object": "chat.completion.chunk",
                        "choices": [{"index": 0, "delta": {"content": chunk_text}}],
                    }
                    self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode("utf-8"))
                usage_ev = {
                    "id": f"mock-{call_idx}",
                    "object": "chat.completion.chunk",
                    "choices": [],
                    "usage": {
                        "prompt_tokens": 100 + len(user_msg) // 10,
                        "completion_tokens": 80,
                        "total_tokens": 180,
                    },
                    "timings": {"predicted_per_second": 95.5},
                }
                self.wfile.write(f"data: {json.dumps(usage_ev)}\n\n".encode("utf-8"))
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
                return

            response = {
                "id": f"mock-{call_idx}",
                "object": "chat.completion",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": content if state.mode != "reasoning_only" else "",
                            "reasoning_content": content if state.mode == "reasoning_only" else "",
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 100 + len(user_msg) // 10,
                    "completion_tokens": 80,
                    "total_tokens": 180,
                },
                "timings": {"predicted_per_second": 95.5},
            }

            encoded = json.dumps(response).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

    return MockHandler


class DecisionTreeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = MockLLMState()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.state))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.port}/v1"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def test_three_pass_flow_and_telemetry(self) -> None:
        client = dt.OpenAICompatClient(base_url=self.base_url, model="mock-gemma4")
        result = dt.run_three_pass(
            client,
            scenario="Should we migrate our booking API before peak season?",
            context="2 engineers, 2 weeks left.",
            num_options=3,
            quiet=True,
        )
        self.assertEqual(len(self.state.requests), 5)  # 1 enum + 3 premortems + 1 synth
        self.assertIsNotNone(result.enumeration)
        assert result.enumeration is not None
        self.assertFalse(result.enumeration.used_fallback)
        self.assertEqual(len(result.enumeration.options), 3)
        self.assertEqual(len(result.premortems), 3)
        self.assertIn("## 3. Branching Decision Tree", result.final_markdown)
        summary = result.summary_dict()
        self.assertEqual(summary["num_calls"], 5)
        self.assertEqual(summary["total_completion_tokens"], 400)

    def test_think_stripping_and_prose_fallback(self) -> None:
        self.state.mode = "prose_fallback"
        client = dt.OpenAICompatClient(base_url=self.base_url)
        result = dt.run_three_pass(client, scenario="Pick a rollout strategy", num_options=3, quiet=True)
        assert result.enumeration is not None
        self.assertTrue(result.enumeration.used_fallback)
        self.assertEqual(len(result.enumeration.options), 3)
        self.assertEqual(result.enumeration.options[0].name, "Conservative Hedge")
        self.assertNotIn("<think>", result.enumeration.raw_text)

    def test_single_pass_mode(self) -> None:
        client = dt.OpenAICompatClient(base_url=self.base_url)
        result = dt.run_single_pass(client, scenario="Quick sanity test", num_options=3, quiet=True)
        self.assertEqual(len(self.state.requests), 1)
        self.assertEqual(result.mode, "single_pass")
        self.assertIn("## 1. Situation & Key Unknowns", result.final_markdown)

    def test_save_and_export_jsonl(self) -> None:
        client = dt.OpenAICompatClient(base_url=self.base_url)
        result = dt.run_three_pass(client, scenario="Test saving outputs", num_options=2, quiet=True)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            save_target = tmp_dir / "report.md"
            jsonl_target = tmp_dir / "train.jsonl"

            saved = dt.save_artifacts(result, save_path=save_target, out_dir=None)
            self.assertIsNotNone(saved)
            assert saved is not None
            md_path, json_path = saved
            self.assertTrue(md_path.exists())
            self.assertTrue(json_path.exists())

            trace_data = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(trace_data["mode"], "three_pass")
            self.assertEqual(len(trace_data["calls"]), 4)  # 1 + 2 + 1

            dt.append_training_jsonl(result, jsonl_target)
            lines = jsonl_target.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 1)
            row = json.loads(lines[0])
            self.assertEqual([m["role"] for m in row["messages"]], ["system", "user", "assistant"])

    def test_cli_subprocess_against_mock_server(self) -> None:
        script_path = Path(__file__).resolve().parent / "decision_tree.py"
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "runs"
            jsonl_file = Path(tmp) / "traces.jsonl"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(script_path),
                    "--base-url",
                    self.base_url,
                    "--options",
                    "3",
                    "--out-dir",
                    str(out_dir),
                    "--export-jsonl",
                    str(jsonl_file),
                    "Decide whether to build in-house or integrate an API.",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertIn("## 3. Branching Decision Tree", proc.stdout)
            self.assertEqual(len(list(out_dir.glob("*.md"))), 1)
            self.assertEqual(len(list(out_dir.glob("*.json"))), 1)
            self.assertTrue(jsonl_file.exists())

    def test_no_think_uses_reasoning_effort_none(self) -> None:
        client = dt.OpenAICompatClient(base_url=self.base_url, no_think=True)
        messages = [
            {"role": "system", "content": "Be concise."},
            {"role": "user", "content": "Hello world"},
        ]
        reply, _ = client.chat_messages("chat_turn", messages)
        self.assertTrue(reply)
        self.assertEqual(len(self.state.requests), 1)
        sent = self.state.requests[0]
        self.assertEqual(sent.get("reasoning_effort"), "none")
        self.assertEqual(sent["messages"][-1]["content"], "Hello world")

    def test_chat_messages_stream(self) -> None:
        client = dt.OpenAICompatClient(base_url=self.base_url, no_think=True)
        chunks: list[str] = []
        reply, stats = client.chat_messages_stream(
            "chat_turn",
            [
                {"role": "system", "content": "Be concise."},
                {"role": "user", "content": "Give me a quick decision tree."},
            ],
            on_delta=chunks.append,
        )
        self.assertGreaterEqual(len(chunks), 2)
        self.assertEqual("".join(chunks).strip(), reply)
        self.assertEqual(stats.completion_tokens, 80)
        self.assertTrue(self.state.requests[0].get("stream"))

    def test_two_pass_mode(self) -> None:
        client = dt.OpenAICompatClient(base_url=self.base_url, no_think=True)
        streamed_chunks: list[str] = []
        progress_msgs: list[str] = []
        result = dt.run_two_pass(
            client,
            scenario="Compare two supplier contracts.",
            num_options=2,
            quiet=True,
            on_progress=progress_msgs.append,
            on_delta=streamed_chunks.append,
        )
        self.assertEqual(result.mode, "two_pass")
        self.assertEqual(len(self.state.requests), 2)
        self.assertFalse(self.state.requests[0].get("stream", False))
        self.assertTrue(self.state.requests[1].get("stream", False))
        self.assertEqual(len(progress_msgs), 2)
        self.assertGreaterEqual(len(streamed_chunks), 2)
        self.assertIn("## 3. Branching Decision Tree", result.final_markdown)

    def test_missions_presets_and_map_picture(self) -> None:
        self.assertEqual(len(missions.MISSIONS), 5)
        for m in missions.MISSIONS:
            self.assertTrue(m["markers"], msg=f"{m['id']} missing markers")
            self.assertTrue(m["hazards"], msg=f"{m['id']} missing hazards")
            self.assertTrue(m["routes"], msg=f"{m['id']} missing routes")

        iw = missions.get_mission("maritime_iw_osint")
        assert iw is not None
        iw_picture = missions.format_map_picture({"mission_id": "maritime_iw_osint"})
        self.assertIn("PATROL-7", iw_picture)
        self.assertIn("CABLE-NOC", iw_picture)
        self.assertIn("CORRIDOR-GATE", iw_picture)
        self.assertIn("AIS-DARK TRACK", iw_picture)

        sar = missions.get_mission("maritime_sar")
        assert sar is not None
        picture = missions.format_map_picture(
            {
                "mission_id": "maritime_sar",
                "markers": [*sar["markers"], {"id": "UNIT-X1", "callsign": "UNIT-X1", "kind": "unit", "x": 360, "y": 230, "custom": True}],
                "hazards": sar["hazards"],
                "routes": sar["routes"],
                "selected_id": "RESCUE-1",
            }
        )
        self.assertIn("RESCUE-1", picture)
        self.assertIn("UNIT-X1", picture)
        self.assertIn("[USER-PLACED]", picture)
        self.assertIn("FOG BANK", picture)

    def test_gridline_http_endpoints_and_map_context(self) -> None:
        ui_state = gridline.GridlineState(base_url=self.base_url, default_model="mock-qwen3", api_key="local")
        ui_server = ThreadingHTTPServer(("127.0.0.1", 0), gridline.make_handler(ui_state))
        ui_port = ui_server.server_address[1]
        ui_thread = threading.Thread(target=ui_server.serve_forever, daemon=True)
        ui_thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{ui_port}/") as r:
                html = r.read().decode("utf-8")
                self.assertEqual(r.status, 200)
                self.assertIn("GRIDLINE", html)

            with urllib.request.urlopen(f"http://127.0.0.1:{ui_port}/static/app.js") as r:
                js = r.read().decode("utf-8")
                self.assertEqual(r.status, 200)
                self.assertIn("opsMap", js)

            with urllib.request.urlopen(f"http://127.0.0.1:{ui_port}/api/missions") as r:
                m_payload = json.loads(r.read().decode("utf-8"))
                self.assertEqual(len(m_payload["missions"]), 5)

            sar = missions.get_mission("maritime_sar")
            assert sar is not None
            post_data = json.dumps(
                {
                    "mode": "two_pass",
                    "message": "Evaluate harbor rescue options.",
                    "options": 2,
                    "no_think": True,
                    "map_state": {
                        "mission_id": "maritime_sar",
                        "markers": sar["markers"],
                        "hazards": sar["hazards"],
                        "routes": sar["routes"],
                        "selected_id": "RESCUE-1",
                    },
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                f"http://127.0.0.1:{ui_port}/api/chat",
                data=post_data,
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req) as r:
                self.assertEqual(r.status, 202)
                job_id = json.loads(r.read().decode("utf-8"))["job_id"]

            job = None
            for _ in range(40):
                with urllib.request.urlopen(f"http://127.0.0.1:{ui_port}/api/jobs/{job_id}") as r:
                    job = json.loads(r.read().decode("utf-8"))
                    if job["done"]:
                        break
                time.sleep(0.05)

            assert job is not None
            self.assertTrue(job["done"])
            self.assertIsNone(job["error"])
            self.assertEqual(job["result"]["mode"], "two_pass")
            # Confirm the live dispatch map picture reached the LLM prompt.
            sent_prompt = self.state.requests[0]["messages"][-1]["content"]
            self.assertIn("RESCUE-1", sent_prompt)
            self.assertIn("PIER-MEDICAL", sent_prompt)
        finally:
            ui_server.shutdown()
            ui_server.server_close()
            ui_thread.join(timeout=2)

    def test_claude_cli_client_stream_and_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ok_script = Path(tmp) / "mock-claude"
            ok_script.write_text(
                "#!/bin/sh\n"
                "cat >/dev/null\n"
                "printf 'ARGS:%s\\n' \"$*\"\n"
                "printf 'Second chunk\\n'\n",
                encoding="utf-8",
            )
            ok_script.chmod(0o755)

            client = dt.ClaudeCLIClient(model="sonnet", binary_path=str(ok_script))
            chunks: list[str] = []
            reply, stats = client.chat_messages_stream(
                "chat_turn",
                [
                    {"role": "system", "content": "SYS_RULE"},
                    {"role": "user", "content": "Assess RESCUE-1"},
                ],
                on_delta=chunks.append,
            )
            self.assertTrue(chunks)
            self.assertIn("--tools", reply)
            self.assertIn("--no-session-persistence", reply)
            self.assertIn("--system-prompt SYS_RULE", reply)
            self.assertIn("--model sonnet", reply)
            self.assertGreater(stats.completion_tokens, 0)

            fail_script = Path(tmp) / "mock-claude-fail"
            fail_script.write_text("#!/bin/sh\necho 'auth error' >&2\nexit 1\n", encoding="utf-8")
            fail_script.chmod(0o755)
            bad_client = dt.ClaudeCLIClient(binary_path=str(fail_script))
            with self.assertRaises(RuntimeError) as ctx:
                bad_client.chat_messages("chat_turn", [{"role": "user", "content": "hi"}])
            self.assertIn("auth error", str(ctx.exception))

    def test_gemini_cli_client_stream_and_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ok_script = Path(tmp) / "mock-gemini"
            ok_script.write_text(
                "#!/bin/sh\n"
                "STDIN_DATA=$(cat)\n"
                "printf 'ARGS:%s\\nSTDIN:%s\\n' \"$*\" \"$STDIN_DATA\"\n",
                encoding="utf-8",
            )
            ok_script.chmod(0o755)

            client = dt.GeminiCLIClient(model="gemini-2.5-flash", binary_path=str(ok_script))
            chunks: list[str] = []
            reply, _ = client.chat_messages_stream(
                "chat_turn",
                [
                    {"role": "system", "content": "SYS_GEMINI"},
                    {"role": "user", "content": "Check BRIDGE-NORTH"},
                ],
                on_delta=chunks.append,
            )
            self.assertTrue(chunks)
            self.assertIn("--approval-mode plan", reply)
            self.assertIn("--model gemini-2.5-flash", reply)
            self.assertIn("SYS_GEMINI", reply)
            self.assertIn("Check BRIDGE-NORTH", reply)

            fail_script = Path(tmp) / "mock-gemini-fail"
            fail_script.write_text("#!/bin/sh\necho 'missing GEMINI_API_KEY' >&2\nexit 1\n", encoding="utf-8")
            fail_script.chmod(0o755)
            bad_client = dt.GeminiCLIClient(binary_path=str(fail_script))
            with self.assertRaises(RuntimeError) as ctx:
                bad_client.chat_messages("chat_turn", [{"role": "user", "content": "hi"}])
            self.assertIn("GEMINI_API_KEY", str(ctx.exception))

    def test_gridline_api_health_lists_all_three_providers(self) -> None:
        ui_state = gridline.GridlineState(base_url=self.base_url, default_model="mock-qwen3", api_key="local")
        ui_server = ThreadingHTTPServer(("127.0.0.1", 0), gridline.make_handler(ui_state))
        ui_port = ui_server.server_address[1]
        ui_thread = threading.Thread(target=ui_server.serve_forever, daemon=True)
        ui_thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{ui_port}/api/health") as r:
                health = json.loads(r.read().decode("utf-8"))
                self.assertEqual(r.status, 200)
                self.assertEqual(health["default_provider"], "local")
                self.assertIn("providers", health)
                for pid in ("local", "claude", "gemini"):
                    self.assertIn(pid, health["providers"])
                    self.assertIn("models", health["providers"][pid])
                self.assertTrue(health["providers"]["local"]["available"])

            post_data = json.dumps(
                {
                    "mode": "chat",
                    "provider": "bogus_provider",
                    "message": "hello",
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                f"http://127.0.0.1:{ui_port}/api/chat",
                data=post_data,
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req) as r:
                job_id = json.loads(r.read().decode("utf-8"))["job_id"]
            job = None
            for _ in range(30):
                with urllib.request.urlopen(f"http://127.0.0.1:{ui_port}/api/jobs/{job_id}") as r:
                    job = json.loads(r.read().decode("utf-8"))
                    if job["done"]:
                        break
                time.sleep(0.05)
            assert job is not None
            self.assertTrue(job["done"])
            self.assertIn("Unsupported provider", job["error"])
        finally:
            ui_server.shutdown()
            ui_server.server_close()
            ui_thread.join(timeout=2)

    def test_prompt_profiles_and_raw_unconstrained_override(self) -> None:
        client = dt.OpenAICompatClient(base_url=self.base_url)

        # 1. Critical Analyst 2-pass uses premise-challenging instructions instead of dispatch safety prompt.
        crit_res = dt.run_two_pass(
            client,
            scenario="Review our launch article draft.",
            num_options=2,
            quiet=True,
            profile="critical_analyst",
        )
        self.assertEqual(crit_res.profile, "critical_analyst")
        first_sys = self.state.requests[0]["messages"][0]["content"]
        first_user = self.state.requests[0]["messages"][1]["content"]
        self.assertIn("[hypothesis]", first_sys)
        self.assertIn("Premise & Constraint Audit", first_user)

        # 2. Raw single-pass omits the system message completely and exports clean 2-turn JSONL.
        self.state.requests.clear()
        raw_res = dt.run_single_pass(
            client,
            scenario="Give me a blunt take with zero wrapper.",
            quiet=True,
            profile="raw",
        )
        self.assertEqual(len(self.state.requests), 1)
        sent_msgs = self.state.requests[0]["messages"]
        self.assertEqual([m["role"] for m in sent_msgs], ["user"])

        with tempfile.TemporaryDirectory() as tmp:
            jsonl_path = Path(tmp) / "raw_train.jsonl"
            dt.append_training_jsonl(raw_res, jsonl_path)
            exported = json.loads(jsonl_path.read_text(encoding="utf-8").strip())
            self.assertEqual([m["role"] for m in exported["messages"]], ["user", "assistant"])

    def test_gridline_api_profiles_and_custom_system_prompt(self) -> None:
        ui_state = gridline.GridlineState(base_url=self.base_url, default_model="mock-qwen3", api_key="local")
        ui_server = ThreadingHTTPServer(("127.0.0.1", 0), gridline.make_handler(ui_state))
        ui_port = ui_server.server_address[1]
        ui_thread = threading.Thread(target=ui_server.serve_forever, daemon=True)
        ui_thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{ui_port}/api/health") as r:
                health = json.loads(r.read().decode("utf-8"))
                self.assertEqual(health["default_profile"], "critical_analyst")
                profile_ids = [p["id"] for p in health["profiles"]]
                self.assertEqual(
                    profile_ids,
                    ["critical_analyst", "constraint_breaker", "dispatch", "raw"],
                )

            # Empty system_prompt override strips system role completely in chat mode.
            self.state.requests.clear()
            post_data = json.dumps(
                {
                    "mode": "chat",
                    "profile": "critical_analyst",
                    "system_prompt": "",
                    "no_think": False,
                    "message": "Evaluate this pricing model with zero hidden prompt.",
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                f"http://127.0.0.1:{ui_port}/api/chat",
                data=post_data,
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req) as r:
                job_id = json.loads(r.read().decode("utf-8"))["job_id"]

            job = None
            for _ in range(30):
                with urllib.request.urlopen(f"http://127.0.0.1:{ui_port}/api/jobs/{job_id}") as r:
                    job = json.loads(r.read().decode("utf-8"))
                    if job["done"]:
                        break
                time.sleep(0.05)
            assert job is not None
            self.assertTrue(job["done"])
            self.assertIsNone(job["error"])
            sent_req = self.state.requests[0]
            self.assertEqual([m["role"] for m in sent_req["messages"]], ["user"])
            self.assertNotIn("reasoning_effort", sent_req)

            # Custom non-empty system_prompt override replaces default persona.
            self.state.requests.clear()
            post_data_custom = json.dumps(
                {
                    "mode": "chat",
                    "profile": "critical_analyst",
                    "system_prompt": "CUSTOM_PERSONA_XYZ: Be ruthless about unit economics.",
                    "message": "Check margins.",
                }
            ).encode("utf-8")
            req2 = urllib.request.Request(
                f"http://127.0.0.1:{ui_port}/api/chat",
                data=post_data_custom,
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req2) as r:
                job_id2 = json.loads(r.read().decode("utf-8"))["job_id"]
            for _ in range(30):
                with urllib.request.urlopen(f"http://127.0.0.1:{ui_port}/api/jobs/{job_id2}") as r:
                    job2 = json.loads(r.read().decode("utf-8"))
                    if job2["done"]:
                        break
                time.sleep(0.05)
            self.assertEqual(
                self.state.requests[0]["messages"][0]["content"],
                "CUSTOM_PERSONA_XYZ: Be ruthless about unit economics.",
            )
        finally:
            ui_server.shutdown()
            ui_server.server_close()
            ui_thread.join(timeout=2)

    def test_thinking_capture_and_parallel_three_pass(self) -> None:
        visible, thought = dt.extract_thinking("<think>Verify premise 1.</think>\nFinal recommendation.")
        self.assertEqual(visible, "Final recommendation.")
        self.assertEqual(thought, "Verify premise 1.")

        client = dt.OpenAICompatClient(base_url=self.base_url)
        res = dt.run_three_pass(
            client,
            scenario="Evaluate three supplier bids concurrently.",
            num_options=3,
            quiet=True,
            parallel_premortems=True,
        )
        self.assertEqual([pm.option_id for pm in res.premortems], ["OPT-1", "OPT-2", "OPT-3"])
        self.assertIn("Evaluating options carefully...", res.combined_thinking())

    def test_file_attachments_and_single_pass_http_endpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ui_state = gridline.GridlineState(
                base_url=self.base_url,
                default_model="mock-qwen3",
                api_key="local",
                export_path=tmp_path / "train.jsonl",
                workspace_dir=tmp_path / "ws",
            )
            ui_server = ThreadingHTTPServer(("127.0.0.1", 0), gridline.make_handler(ui_state))
            ui_port = ui_server.server_address[1]
            ui_thread = threading.Thread(target=ui_server.serve_forever, daemon=True)
            ui_thread.start()
            try:
                post_data = json.dumps(
                    {
                        "mode": "single_pass",
                        "profile": "critical_analyst",
                        "message": "Audit the attached churn CSV and draft.",
                        "attachments": [
                            {"name": "metrics.csv", "content": "cohort,churn\nQ1,0.04\nQ2,0.09\n"},
                            {"name": "draft.md", "content": "# Launch Plan\nShip offline first."},
                        ],
                    }
                ).encode("utf-8")
                req = urllib.request.Request(
                    f"http://127.0.0.1:{ui_port}/api/chat",
                    data=post_data,
                    method="POST",
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req) as r:
                    job_id = json.loads(r.read().decode("utf-8"))["job_id"]

                job = None
                for _ in range(30):
                    with urllib.request.urlopen(f"http://127.0.0.1:{ui_port}/api/jobs/{job_id}") as r:
                        job = json.loads(r.read().decode("utf-8"))
                        if job["done"]:
                            break
                    time.sleep(0.05)
                assert job is not None
                self.assertTrue(job["done"])
                self.assertEqual(job["result"]["mode"], "single_pass")
                sent_user = self.state.requests[-1]["messages"][-1]["content"]
                self.assertIn("ATTACHED DOCUMENT [metrics.csv] (CSV: 3 rows; columns: cohort, churn)", sent_user)
                self.assertIn("ATTACHED DOCUMENT [draft.md]", sent_user)
            finally:
                ui_server.shutdown()
                ui_server.server_close()
                ui_thread.join(timeout=2)

    def test_gold_dataset_sessions_and_custom_presets_api(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            export_file = tmp_path / "dataset" / "train.jsonl"
            ws_dir = tmp_path / "workspaces"
            ui_state = gridline.GridlineState(
                base_url=self.base_url,
                default_model="mock-qwen3",
                api_key="local",
                export_path=export_file,
                workspace_dir=ws_dir,
            )
            ui_server = ThreadingHTTPServer(("127.0.0.1", 0), gridline.make_handler(ui_state))
            ui_port = ui_server.server_address[1]
            ui_thread = threading.Thread(target=ui_server.serve_forever, daemon=True)
            ui_thread.start()
            base = f"http://127.0.0.1:{ui_port}"
            try:
                # 1. Save Gold Pair
                gold_req = urllib.request.Request(
                    f"{base}/api/dataset/gold",
                    data=json.dumps(
                        {
                            "system_prompt": "Be blunt.",
                            "user_prompt": "Review this launch post.",
                            "assistant_markdown": "## Fix before posting\n- Fix status pill contradiction.",
                        }
                    ).encode("utf-8"),
                    method="POST",
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(gold_req) as r:
                    gold_res = json.loads(r.read().decode("utf-8"))
                    self.assertTrue(gold_res["ok"])
                    self.assertEqual(gold_res["dataset_rows"], 1)

                # 2. Save, List, Load, and Delete Session
                sess_req = urllib.request.Request(
                    f"{base}/api/sessions",
                    data=json.dumps(
                        {
                            "title": "Article Critique Session",
                            "profile": "critical_analyst",
                            "mission_id": "__freeform__",
                            "history": [
                                {"role": "user", "content": "Draft v1"},
                                {"role": "assistant", "content": "Critique v1"},
                            ],
                        }
                    ).encode("utf-8"),
                    method="POST",
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(sess_req) as r:
                    saved_sess = json.loads(r.read().decode("utf-8"))["session"]
                    sid = saved_sess["id"]
                    self.assertEqual(saved_sess["turn_count"], 1)

                with urllib.request.urlopen(f"{base}/api/sessions") as r:
                    listed = json.loads(r.read().decode("utf-8"))["sessions"]
                    self.assertEqual(len(listed), 1)

                with urllib.request.urlopen(f"{base}/api/sessions/{sid}") as r:
                    loaded = json.loads(r.read().decode("utf-8"))["session"]
                    self.assertEqual(loaded["title"], "Article Critique Session")

                del_sess_req = urllib.request.Request(f"{base}/api/sessions/{sid}", method="DELETE")
                with urllib.request.urlopen(del_sess_req) as r:
                    self.assertEqual(r.status, 200)

                # 3. Save & Delete Custom Scenario Preset
                preset_req = urllib.request.Request(
                    f"{base}/api/missions/custom",
                    data=json.dumps(
                        {
                            "code": "CUSTOM // DRILL",
                            "title": "Hospital Surge Tabletop",
                            "markers": [{"id": "UNIT-X1", "callsign": "UNIT-X1", "kind": "unit", "x": 200, "y": 200}],
                            "hazards": [],
                        }
                    ).encode("utf-8"),
                    method="POST",
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(preset_req) as r:
                    saved_preset = json.loads(r.read().decode("utf-8"))["mission"]
                    mid = saved_preset["id"]
                    self.assertTrue(saved_preset["custom"])

                with urllib.request.urlopen(f"{base}/api/missions") as r:
                    all_m = json.loads(r.read().decode("utf-8"))["missions"]
                    self.assertEqual(len(all_m), 6)

                del_preset_req = urllib.request.Request(f"{base}/api/missions/custom/{mid}", method="DELETE")
                with urllib.request.urlopen(del_preset_req) as r:
                    self.assertEqual(r.status, 200)

                with urllib.request.urlopen(f"{base}/api/missions") as r:
                    all_m2 = json.loads(r.read().decode("utf-8"))["missions"]
                    self.assertEqual(len(all_m2), 5)
            finally:
                ui_server.shutdown()
                ui_server.server_close()
                ui_thread.join(timeout=2)

    def test_mlx_finetune_dataset_preparation(self) -> None:
        mlx_script = Path(__file__).resolve().parent / "finetune" / "finetune_mlx.py"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src = tmp_path / "train.jsonl"
            out_dir = tmp_path / "mlx"
            for i in range(5):
                dt.append_gold_jsonl(src, f"Prompt {i}", f"Gold critique {i}", "Direct critic.")
            # Append duplicate of row 0 to confirm deduplication.
            dt.append_gold_jsonl(src, "Prompt 0", "Gold critique 0", "Direct critic.")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(mlx_script),
                    "--source",
                    str(src),
                    "--out-dir",
                    str(out_dir),
                    "--prepare-only",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            train_lines = (out_dir / "train.jsonl").read_text(encoding="utf-8").strip().splitlines()
            valid_lines = (out_dir / "valid.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(train_lines) + len(valid_lines), 5)
            self.assertGreaterEqual(len(valid_lines), 1)


if __name__ == "__main__":
    unittest.main()
