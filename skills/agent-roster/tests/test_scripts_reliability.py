"""agent-roster 脚本可靠性回归测试（纯标准库，不调用外部 CLI）。"""

from __future__ import annotations

import io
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
        import json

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


if __name__ == "__main__":
    unittest.main()
