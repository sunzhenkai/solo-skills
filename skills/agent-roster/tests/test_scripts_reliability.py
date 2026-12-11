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


if __name__ == "__main__":
    unittest.main()
