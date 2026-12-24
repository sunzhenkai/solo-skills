"""agent-roster 脚本可靠性回归测试（纯标准库，不调用外部 CLI）。"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import _roster  # noqa: E402
import collect_handoff  # noqa: E402
import delegate  # noqa: E402
import list_assignments  # noqa: E402
import probe_endpoints  # noqa: E402
import resolve_role  # noqa: E402
import retry_check  # noqa: E402
import run_status  # noqa: E402
import smoke_gate  # noqa: E402


class ProbeAndResolveAlignmentTest(unittest.TestCase):
    def test_status_bullets_handles_l2_skipped(self) -> None:
        bullets = probe_endpoints.status_bullets([
            {"kind": "codex", "l1": "ok", "version": "1.0", "l2": "skipped", "detail": "无 acpx"},
        ])
        self.assertIn("L2 ⏭ 无 acpx", bullets["codex"])
        self.assertNotIn("❌", bullets["codex"])

    def test_backfill_then_resolve_role_detects_latest_down_despite_l3_tail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agents = Path(tmp) / "agents"
            host_dir = agents / "host-a"
            host_dir.mkdir(parents=True)
            profile = host_dir / "codex.md"
            profile.write_text(
                "# host-a/codex\n\n## 探测状态\n\n"
                "- 2026-01-01 10:00 —— L3 ✅ gpt-5 冒烟通过\n",
                encoding="utf-8",
            )
            with mock.patch.object(probe_endpoints, "agents_dir", return_value=agents):
                probe_endpoints.backfill("host-a", [{"kind": "codex", "l1": "missing"}])
            updated = profile.read_text(encoding="utf-8")
            self.assertEqual(resolve_role.decide("host-a/codex", True, updated), ("ask", "down"))

            # When latest probe recovers, resolve_role returns use despite older failure below
            with mock.patch.object(probe_endpoints, "agents_dir", return_value=agents):
                probe_endpoints.backfill(
                    "host-a",
                    [{"kind": "codex", "l1": "ok", "version": "1.2", "l2": "ok"}],
                )
            recovered = profile.read_text(encoding="utf-8")
            self.assertEqual(resolve_role.decide("host-a/codex", True, recovered), ("use", None))

    def test_resolve_role_self_check_passes(self) -> None:
        resolve_role.self_check()


    def test_resolve_role_parses_and_writes_model_and_skills_slots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agents = Path(tmp) / "agents"
            host_dir = agents / "example-host"
            host_dir.mkdir(parents=True)
            (host_dir / "codex.md").write_text(
                "# example-host/codex\n\n## 探测状态\n\n- 2026-01-01 00:00 —— L1 ✅ x —— L2 ✅ ok\n",
                encoding="utf-8",
            )
            rc_write = resolve_role.run(
                [
                    "--write",
                    "developer",
                    "example-host/codex",
                    "--model",
                    "gpt-5",
                    "--skills",
                    "taskflow,way2fix",
                ],
                agents,
            )
            self.assertEqual(rc_write, 0)
            out = io.StringIO()
            with redirect_stdout(out):
                rc_read = resolve_role.run(["developer"], agents)
            self.assertEqual(rc_read, 0)
            rendered = out.getvalue()
            self.assertIn("verdict: use", rendered)
            self.assertIn("endpoint: example-host/codex", rendered)
            self.assertIn("model: gpt-5", rendered)
            self.assertIn("skills: taskflow,way2fix", rendered)
            slots = resolve_role.load_role_slots((agents / "roles.yaml").read_text(encoding="utf-8"))
            self.assertEqual(slots["developer"]["skills"], ["taskflow", "way2fix"])
            self.assertEqual(resolve_role.load_roles((agents / "roles.yaml").read_text(encoding="utf-8"))["developer"], "example-host/codex")


class SmokeGatePrecisionTest(unittest.TestCase):
    def test_cross_host_and_candidate_mentions_do_not_bypass_smoke_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            traces = Path(tmp) / "traces"
            traces.mkdir()
            # Trace for host-a/codex should NOT clear host-b/codex
            (traces / "t1.md").write_text(
                "# trace\n- Endpoint: host-a/codex\n- Model: gpt-5\n- Outcome: completed\nL3 ✅\n",
                encoding="utf-8",
            )
            # Trace mentioning host-b/codex only as a candidate should NOT clear host-b/codex
            (traces / "t2.md").write_text(
                "# trace\n- 候选: host-b/codex, host-b/claude\n- Endpoint: host-b/claude\n"
                "- Model: gpt-5\n- Outcome: completed\nL3 ✅\n",
                encoding="utf-8",
            )
            with mock.patch.object(smoke_gate, "traces_dir", return_value=traces):
                self.assertEqual(smoke_gate.trace_hits("host-a/codex", "gpt-5"), ["t1.md"])
                self.assertEqual(smoke_gate.trace_hits("host-b/codex", "gpt-5"), [])

    def test_model_mentioned_only_in_body_does_not_bypass_smoke_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            traces = Path(tmp) / "traces"
            traces.mkdir()
            (traces / "t-body-warn.md").write_text(
                "# trace\n"
                "- Endpoint: host-a/codex\n"
                "- Model: gpt-6-astra\n"
                "- Outcome: completed\n\n"
                "## 实际结果\n"
                "- 首次尝试默认模型 gpt-6.3-astra 报 400 不在目录中，改用 gpt-6-astra 成功。\n",
                encoding="utf-8",
            )
            (traces / "t-no-model-header.md").write_text(
                "# trace\n"
                "- Endpoint: host-a/codex\n"
                "- Outcome: completed\n\n"
                "## 实际结果\n"
                "- 正文顺带提到 gpt-6.3-astra。\n",
                encoding="utf-8",
            )
            (traces / "t-bold-backtick.md").write_text(
                "# trace\n"
                "- Endpoint: host-a/codex\n"
                "- **Model**: `gpt-6-astra`\n"
                "- Outcome: completed\n",
                encoding="utf-8",
            )
            with mock.patch.object(smoke_gate, "traces_dir", return_value=traces):
                self.assertEqual(smoke_gate.trace_hits("host-a/codex", "gpt-6.3-astra"), [])
                self.assertEqual(smoke_gate.trace_hits("host-a/codex", "gpt-6"), [])
                self.assertEqual(
                    smoke_gate.trace_hits("host-a/codex", "gpt-6-astra"),
                    ["t-body-warn.md", "t-bold-backtick.md"],
                )


class RetryAndKindRegistryTest(unittest.TestCase):
    def test_qoder_registered_in_shared_roster_maps(self) -> None:
        self.assertIn("qoder", _roster.KIND_CLI_CANDIDATES)
        self.assertIn("qoder", _roster.ADAPTER_MARKERS)
        self.assertIn("qoder", list_assignments.KIND_CLI)
        with mock.patch.object(list_assignments.shutil, "which", side_effect=lambda c: "/bin/qodercn" if c == "qodercn" else None):
            self.assertTrue(list_assignments.probe_available("qoder"))

    def test_retry_check_requires_all_markers_and_handles_missing_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "run1"
            run_dir.mkdir()
            err = io.StringIO()
            with redirect_stderr(err):
                rc = retry_check.main([str(run_dir)])
            self.assertEqual(rc, 2)
            self.assertIn("status.json", err.getvalue())

        # Ensure markers list requires EVERY marker (e.g., qwen + --acp), not just first
        markers = retry_check.ADAPTER_MARKERS["qwen"]
        self.assertEqual(markers, ["qwen", "--acp"])
        self.assertFalse(all(m in "qwen chat" for m in markers))
        self.assertTrue(all(m in "qwen --acp" for m in markers))


class DelegateBoundariesTest(unittest.TestCase):
    def test_missing_acpx_exits_2_without_creating_run_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp) / "runs"
            err = io.StringIO()
            with mock.patch.object(delegate, "RUNS_ROOT", runs_root),                  mock.patch.object(delegate.shutil, "which", return_value=None),                  redirect_stderr(err):
                rc = delegate.main([
                    "--endpoint", "host/codex",
                    "--kind", "codex",
                    "--cwd", tmp,
                    "--timeout", "30",
                    "--slug", "no-acpx",
                    "--reason", "test",
                    "--smoke",
                ])
            self.assertEqual(rc, 2)
            self.assertIn("acpx", err.getvalue())
            self.assertFalse(runs_root.exists())

    def test_dry_run_preserves_markdown_dash_prompt_after_separator(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            rc = delegate.main([
                "--endpoint", "host/codex",
                "--kind", "codex",
                "--cwd", "/tmp",
                "--timeout", "30",
                "--slug", "md-prompt",
                "--reason", "test",
                "--dry-run",
                "--",
                "- item one",
            ])
        self.assertEqual(rc, 0)
        self.assertIn("- item one", out.getvalue())

    def test_kill_and_collect_handle_missing_status_gracefully(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp) / "runs"
            run_dir = runs_root / "r1"
            run_dir.mkdir(parents=True)
            err = io.StringIO()
            with mock.patch.object(delegate, "RUNS_ROOT", runs_root), redirect_stderr(err):
                self.assertEqual(delegate.kill_run("r1"), 2)
            self.assertIn("status.json", err.getvalue())

            # collect_handoff should gracefully report missing status.json if state somehow passed
            err2 = io.StringIO()
            with mock.patch.object(collect_handoff, "classify", return_value={"state": "done"}),                  mock.patch.object(collect_handoff, "final_text", return_value="ok"),                  redirect_stderr(err2):
                self.assertEqual(collect_handoff.main([str(run_dir)]), 2)
            self.assertIn("status.json", err2.getvalue())


    def test_run_status_classifies_session_new_error_as_init_error_even_when_pid_alive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "run-auth-err"
            run_dir.mkdir()
            (run_dir / "status.json").write_text(
                json.dumps({"pid": os.getpid(), "started_at": 1000.0, "timeout_seconds": 600}),
                encoding="utf-8",
            )
            (run_dir / "run.ndjson").write_text(
                '{"jsonrpc":"2.0","id":0,"method":"initialize","params":{}}\n'
                '{"jsonrpc":"2.0","id":0,"result":{"protocolVersion":1}}\n'
                '{"jsonrpc":"2.0","id":1,"method":"session/new","params":{}}\n'
                '{"jsonrpc":"2.0","id":1,"error":{"code":-32000,"message":"Authentication required","data":"no auth method id provided"}}\n',
                encoding="utf-8",
            )
            report = run_status.classify(run_dir, now=1005.0)
            self.assertEqual(report["state"], "init-error")
            self.assertTrue(report["pid_alive"])
            self.assertIn("-32000", report["error"] or "")
            self.assertIn("Authentication required", report["error"] or "")

    def test_delegate_wait_fast_fails_and_kills_pg_on_init_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp) / "runs"

            class FakeProc:
                pid = 424242

                def __init__(self) -> None:
                    self.killed = False

                def poll(self):
                    return 1 if self.killed else None

            fake_proc = FakeProc()

            def fake_popen(cmd, stdout=None, stderr=None, **kwargs):
                if stdout is not None:
                    stdout.write(
                        '{"jsonrpc":"2.0","id":0,"method":"initialize","params":{}}\n'
                        '{"jsonrpc":"2.0","id":0,"result":{"protocolVersion":1}}\n'
                        '{"jsonrpc":"2.0","id":1,"method":"session/new","params":{}}\n'
                        '{"jsonrpc":"2.0","id":1,"error":{"code":-32000,"message":"Authentication required"}}\n'
                    )
                    stdout.flush()
                return fake_proc

            kill_calls = []

            def fake_killpg(pgid, sig):
                kill_calls.append((pgid, sig))
                fake_proc.killed = True

            out = io.StringIO()
            with mock.patch.object(delegate, "RUNS_ROOT", runs_root), \
                 mock.patch.object(delegate.shutil, "which", return_value="/usr/bin/acpx"), \
                 mock.patch.object(delegate.subprocess, "Popen", side_effect=fake_popen), \
                 mock.patch.object(delegate.os, "killpg", side_effect=fake_killpg), \
                 mock.patch.object(delegate.time, "sleep") as sleep_mock, \
                 redirect_stdout(out):
                rc = delegate.main([
                    "--endpoint", "example-host/codex",
                    "--kind", "codex",
                    "--cwd", tmp,
                    "--timeout", "300",
                    "--slug", "init-err",
                    "--reason", "test",
                    "--wait",
                    "--smoke",
                ])
            self.assertEqual(rc, 1)
            self.assertTrue(kill_calls, "应立即终止挂起进程组")
            self.assertIn('"state": "init-error"', out.getvalue())
            # 不应进入 5 秒等待循环（最多仅杀进程组时的 3 秒等待）
            for call in sleep_mock.call_args_list:
                self.assertNotEqual(call.args, (5,))


class RunStatusFailureDetectionTest(unittest.TestCase):
    def _write_run(self, root: Path, name: str, status: dict, events: list[dict]) -> Path:
        run_dir = root / name
        run_dir.mkdir(parents=True)
        (run_dir / "status.json").write_text(json.dumps(status), encoding="utf-8")
        (run_dir / "run.ndjson").write_text(
            "\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n",
            encoding="utf-8",
        )
        return run_dir

    def test_400_error_json_with_end_turn_is_failed_not_done(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            err_text = (
                'Warning: fallback\n\n'
                '{"type":"error","status":400,"error":{"code":"model_not_found",'
                '"subreason":"model_not_in_accessible_catalog","message":"unsupported"}}\n'
            )
            run_dir = self._write_run(
                Path(tmp),
                "err-400",
                {"endpoint": "example-host/codex", "started_at": 100.0, "timeout_seconds": 120, "smoke": True},
                [
                    {"jsonrpc": "2.0", "id": 0, "result": {}},
                    {"jsonrpc": "2.0", "id": 1, "result": {"sessionId": "s1"}},
                    {"jsonrpc": "2.0", "id": 2, "method": "session/prompt", "params": {}},
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {
                            "update": {
                                "sessionUpdate": "session_info_update",
                                "_meta": {"codex": {"threadStatus": {"type": "systemError"}}},
                            }
                        },
                    },
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {
                            "update": {
                                "sessionUpdate": "agent_message_chunk",
                                "content": {"type": "text", "text": err_text},
                            }
                        },
                    },
                    {"jsonrpc": "2.0", "id": 2, "result": {"stopReason": "end_turn"}},
                ],
            )
            report = run_status.classify(run_dir, now=110.0)
            self.assertEqual(report["state"], "failed")
            self.assertIn("model_not_found", report["error"])

    def test_jsonrpc_error_takes_precedence_over_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = self._write_run(
                Path(tmp),
                "quota",
                {"endpoint": "example-host/codex", "started_at": 100.0, "timeout_seconds": 60, "smoke": False},
                [
                    {"jsonrpc": "2.0", "id": 0, "result": {}},
                    {"jsonrpc": "2.0", "id": 1, "result": {"sessionId": "s1"}},
                    {"jsonrpc": "2.0", "id": 3, "method": "session/prompt", "params": {}},
                    {
                        "jsonrpc": "2.0",
                        "id": 3,
                        "error": {
                            "code": -32603,
                            "message": "Internal error",
                            "data": {"codexErrorInfo": "usageLimitExceeded", "message": "limit hit"},
                        },
                    },
                ],
            )
            report = run_status.classify(run_dir, now=900.0)
            self.assertEqual(report["state"], "failed")
            self.assertIn("usageLimitExceeded", report["error"])
            # 额度耗尽/受派方报错属「受派方没起来」，retry_check 必须拦截同 Endpoint 重试
            self.assertNotIn("failed", retry_check.RETRYABLE_STATES)
            self.assertIn("failed", retry_check.NON_RETRYABLE_STATES)
            with mock.patch.object(retry_check.time, "sleep", return_value=None), mock.patch.object(
                retry_check, "residual_adapters", return_value=[]
            ):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = retry_check.main([str(run_dir)])
            self.assertEqual(rc, 1)
            self.assertIn("verdict: retry-blocked", buf.getvalue())
            self.assertIn("usageLimitExceeded", buf.getvalue())

    def test_retry_check_allows_truncated_and_blocks_stuck(self) -> None:
        now = retry_check.time.time()
        with tempfile.TemporaryDirectory() as tmp:
            trunc_dir = self._write_run(
                Path(tmp),
                "trunc",
                {"endpoint": "example-host/codex", "kind": "codex", "started_at": now, "timeout_seconds": 600, "smoke": False},
                [
                    {"jsonrpc": "2.0", "id": 0, "result": {}},
                    {"jsonrpc": "2.0", "id": 1, "result": {"sessionId": "s1"}},
                    {"jsonrpc": "2.0", "id": 2, "method": "session/prompt", "params": {}},
                ],
            )
            stuck_dir = self._write_run(
                Path(tmp),
                "stuck",
                {"endpoint": "example-host/codex", "kind": "codex", "started_at": now, "timeout_seconds": 600, "smoke": False},
                [
                    {"jsonrpc": "2.0", "id": 0, "result": {}},
                    {"jsonrpc": "2.0", "id": 1, "method": "session/new", "params": {}},
                ],
            )
            with mock.patch.object(retry_check.time, "sleep", return_value=None), mock.patch.object(
                retry_check, "residual_adapters", return_value=[]
            ):
                buf_ok = io.StringIO()
                with redirect_stdout(buf_ok):
                    rc_ok = retry_check.main([str(trunc_dir)])
                buf_stuck = io.StringIO()
                with redirect_stdout(buf_stuck):
                    rc_stuck = retry_check.main([str(stuck_dir)])
            self.assertEqual(rc_ok, 0, buf_ok.getvalue())
            self.assertIn("truncated", buf_ok.getvalue())
            self.assertIn("verdict: retry-allowed", buf_ok.getvalue())
            self.assertEqual(rc_stuck, 1, buf_stuck.getvalue())
            self.assertIn("stuck", buf_stuck.getvalue())
            self.assertIn("verdict: retry-blocked", buf_stuck.getvalue())

    def test_smoke_requires_exact_ok_reply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = self._write_run(
                Path(tmp),
                "smoke-bad",
                {"endpoint": "example-host/codex", "started_at": 100.0, "timeout_seconds": 120, "smoke": True},
                [
                    {"jsonrpc": "2.0", "id": 2, "method": "session/prompt", "params": {}},
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {
                            "update": {
                                "sessionUpdate": "agent_message_chunk",
                                "content": {"type": "text", "text": "Authentication required"},
                            }
                        },
                    },
                    {"jsonrpc": "2.0", "id": 2, "result": {"stopReason": "end_turn"}},
                ],
            )
            self.assertEqual(run_status.classify(bad, now=110.0)["state"], "failed")

            good = self._write_run(
                Path(tmp),
                "smoke-good",
                {"endpoint": "example-host/codex", "started_at": 100.0, "timeout_seconds": 120, "smoke": True},
                [
                    {"jsonrpc": "2.0", "id": 2, "method": "session/prompt", "params": {}},
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {
                            "update": {
                                "sessionUpdate": "agent_message_chunk",
                                "content": {"type": "text", "text": "<think>check</think>\nOK."},
                            }
                        },
                    },
                    {"jsonrpc": "2.0", "id": 2, "result": {"stopReason": "end_turn"}},
                ],
            )
            rep = run_status.classify(good, now=110.0)
            self.assertEqual(rep["state"], "done")
            self.assertIsNone(rep["error"])

    def test_same_message_id_replay_after_usage_update_is_deduplicated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = self._write_run(
                Path(tmp),
                "smoke-claude-replay",
                {
                    "endpoint": "example-host/claude",
                    "kind": "claude",
                    "model": "example-model",
                    "started_at": 100.0,
                    "timeout_seconds": 120,
                    "smoke": True,
                },
                [
                    {"jsonrpc": "2.0", "id": 0, "result": {}},
                    {"jsonrpc": "2.0", "id": 1, "result": {"sessionId": "s1"}},
                    {"jsonrpc": "2.0", "id": 2, "method": "session/prompt", "params": {}},
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {"update": {"sessionUpdate": "usage_update", "used": 100}},
                    },
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {
                            "update": {
                                "sessionUpdate": "agent_message_chunk",
                                "messageId": "mid-1",
                                "content": {"type": "text", "text": "ok"},
                            }
                        },
                    },
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {"update": {"sessionUpdate": "usage_update", "used": 102}},
                    },
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {
                            "update": {
                                "sessionUpdate": "agent_message_chunk",
                                "messageId": "mid-1",
                                "content": {"type": "text", "text": "ok"},
                            }
                        },
                    },
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {"update": {"sessionUpdate": "usage_update", "used": 102}},
                    },
                    {"jsonrpc": "2.0", "id": 2, "result": {"stopReason": "end_turn"}},
                ],
            )
            rep = run_status.classify(run_dir, now=110.0)
            self.assertEqual(rep["state"], "done")
            self.assertIsNone(rep["error"])
            self.assertEqual(rep["final_text_length"], 2)
            self.assertEqual(collect_handoff.final_text(run_dir), "ok")

    def test_streaming_chunks_and_distinct_messages_are_preserved(self) -> None:
        # 同 messageId 流式分片后遇 usage_update 重放整条累积文本 -> 去重
        streamed_with_replay = [
            {"params": {"update": {"sessionUpdate": "agent_message_chunk", "messageId": "m1", "content": {"type": "text", "text": "hel"}}}},
            {"params": {"update": {"sessionUpdate": "agent_message_chunk", "messageId": "m1", "content": {"type": "text", "text": "lo"}}}},
            {"params": {"update": {"sessionUpdate": "usage_update", "used": 10}}},
            {"params": {"update": {"sessionUpdate": "agent_message_chunk", "messageId": "m1", "content": {"type": "text", "text": "hello"}}}},
        ]
        self.assertEqual(run_status.extract_final_text(streamed_with_replay), "hello")

        # 同 messageId 未跨 usage_update 的重复内容属正常流式分片 -> 保留
        same_chunk_no_usage = [
            {"params": {"update": {"sessionUpdate": "agent_message_chunk", "messageId": "m2", "content": {"type": "text", "text": "ha"}}}},
            {"params": {"update": {"sessionUpdate": "agent_message_chunk", "messageId": "m2", "content": {"type": "text", "text": "ha"}}}},
        ]
        self.assertEqual(run_status.extract_final_text(same_chunk_no_usage), "haha")

        # 不同 messageId 或缺失 messageId 即使文本相同也不误去重
        distinct_ids = [
            {"params": {"update": {"sessionUpdate": "agent_message_chunk", "messageId": "m3", "content": {"type": "text", "text": "ok"}}}},
            {"params": {"update": {"sessionUpdate": "usage_update", "used": 10}}},
            {"params": {"update": {"sessionUpdate": "agent_message_chunk", "messageId": "m4", "content": {"type": "text", "text": "ok"}}}},
        ]
        self.assertEqual(run_status.extract_final_text(distinct_ids), "okok")

        no_message_id = [
            {"params": {"update": {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "ok"}}}},
            {"params": {"update": {"sessionUpdate": "usage_update", "used": 10}}},
            {"params": {"update": {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "ok"}}}},
        ]
        self.assertEqual(run_status.extract_final_text(no_message_id), "okok")


if __name__ == "__main__":
    unittest.main()
