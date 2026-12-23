from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "task_state.py"
PREFLIGHT = """## 开工前提
- 验收对照：接口返回 200 → 步骤 1，跑 focused tests
- 关键前提：无，只改本仓内部函数
- 基线：app@1a2b3c4，不落后远端
- 出错后果：低，git 还原即可
- 带入未决：无
"""


class TaskStateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.workspace = Path(self.tmp.name) / "workspace"
        self.workspace.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_state(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], text=True, capture_output=True)

    def init(self, task: str, parent: str | None = None) -> None:
        args = ["init", str(self.workspace), task, "--title", task, "--criterion", "verified outcome"]
        if parent:
            args += ["--parent", parent]
        result = self.run_state(*args)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_init_parent_child_and_derived_index(self) -> None:
        self.init("parent")
        self.init("child", "parent")
        child = self.workspace / "tasks" / "ongoing" / "parent" / "subtasks" / "child" / "TASK.md"
        self.assertTrue(child.is_file())
        self.assertIn("status: pending", child.read_text(encoding="utf-8"))
        index = (self.workspace / "tasks" / "INDEX.md").read_text(encoding="utf-8")
        self.assertIn("ongoing/parent/subtasks/child", index)
        self.assertTrue((child.parent / "PLAN.md").is_file())
        self.assertTrue((child.parent / "context" / "current.md").is_file())
        self.assertFalse((child.parent / "history.md").exists())
        self.assertFalse((child.parent / "decisions.md").exists())

    def test_root_starts_at_intent_with_pending_intent_and_plan_confirm(self) -> None:
        for mode in ("human", "goal"):
            with self.subTest(mode=mode):
                task = f"root-{mode}"
                created = self.run_state(
                    "init", str(self.workspace), task, "--title", task,
                    "--criterion", "verified outcome", "--confirm-mode", mode,
                )
                self.assertEqual(created.returncode, 0, created.stdout)
                root = self.workspace / "tasks" / "ongoing" / task
                self.assertIn("current_ref: intent", (root / "TASK.md").read_text(encoding="utf-8"))
                self.assertIn("确认状态：pending", (root / "context" / "current.md").read_text(encoding="utf-8"))
                plan_text = (root / "PLAN.md").read_text(encoding="utf-8")
                self.assertIn("## 实施确认", plan_text)
                self.assertIn("状态：pending", plan_text)

    def test_child_inherits_intent_without_independent_confirmation(self) -> None:
        self.init("parent")
        self.init("child", "parent")
        context = self.workspace / "tasks" / "ongoing" / "parent" / "subtasks" / "child" / "context" / "current.md"
        self.assertIn("确认状态：not-required", context.read_text(encoding="utf-8"))

    def test_done_requires_summary_and_children_done(self) -> None:
        self.init("parent")
        self.init("child", "parent")
        parent = self.workspace / "tasks" / "ongoing" / "parent"
        (parent / "SUMMARY.md").write_text("summary\n", encoding="utf-8")
        result = self.run_state("update", str(self.workspace), "parent", "--status", "done")
        self.assertEqual(result.returncode, 1)
        child_path = "parent/subtasks/child"
        result = self.run_state("update", str(self.workspace), child_path, "--status", "done")
        self.assertEqual(result.returncode, 1)
        (parent / "subtasks" / "child" / "SUMMARY.md").write_text("summary\n", encoding="utf-8")
        result = self.run_state("update", str(self.workspace), child_path, "--status", "done")
        self.assertEqual(result.returncode, 0, result.stdout)
        result = self.run_state("update", str(self.workspace), "parent", "--status", "done")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_reconcile_repairs_false_done(self) -> None:
        self.init("parent")
        task = self.workspace / "tasks" / "ongoing" / "parent" / "TASK.md"
        task.write_text(task.read_text(encoding="utf-8").replace("status: active", "status: done"), encoding="utf-8")
        result = self.run_state("reconcile", str(self.workspace), "parent")
        self.assertEqual(result.returncode, 1)
        self.assertIn("done requires SUMMARY.md", result.stdout)
        repaired = self.run_state("reconcile", str(self.workspace), "parent", "--repair")
        self.assertEqual(repaired.returncode, 0, repaired.stdout)
        text = task.read_text(encoding="utf-8")
        self.assertIn("status: active", text)
        self.assertIn("current_ref: close", text)

    def test_reconcile_routes_completed_children_to_parent_verify(self) -> None:
        self.init("parent")
        self.init("child", "parent")
        child = self.workspace / "tasks" / "ongoing" / "parent" / "subtasks" / "child"
        (child / "SUMMARY.md").write_text("summary\n", encoding="utf-8")
        self.run_state("update", str(self.workspace), "parent/subtasks/child", "--status", "done")
        result = self.run_state("reconcile", str(self.workspace), "parent", "--repair")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(json.loads(result.stdout)["recommended_ref"], "verify")

    def test_update_preserves_unknown_legacy_metadata(self) -> None:
        self.init("parent")
        task = self.workspace / "tasks" / "ongoing" / "parent" / "TASK.md"
        text = task.read_text(encoding="utf-8").replace("updated:", "gate_bypass: \"legacy value\"\nupdated:")
        task.write_text(text, encoding="utf-8")
        result = self.run_state("update", str(self.workspace), "parent", "--current-ref", "explore")
        self.assertEqual(result.returncode, 0, result.stdout)
        updated = task.read_text(encoding="utf-8")
        self.assertIn("gate_bypass: \"legacy value\"", updated)
        self.assertIn("current_ref: explore", updated)


    def test_child_inherits_goal_and_criterion_update_is_consistent(self) -> None:
        created = self.run_state("init", str(self.workspace), "parent", "--title", "parent", "--criterion", "old", "--confirm-mode", "goal")
        self.assertEqual(created.returncode, 0, created.stdout)
        self.init("child", "parent")
        child_path = "parent/subtasks/child"
        child = self.workspace / "tasks" / "ongoing" / "parent" / "subtasks" / "child" / "TASK.md"
        self.assertIn("confirm_mode: goal", child.read_text(encoding="utf-8"))
        override = self.run_state("init", str(self.workspace), "other", "--title", "other", "--parent", "parent", "--confirm-mode", "human")
        self.assertEqual(override.returncode, 0, override.stdout)
        other_md = self.workspace / "tasks" / "ongoing" / "parent" / "subtasks" / "other" / "TASK.md"
        self.assertIn("confirm_mode: human", other_md.read_text(encoding="utf-8"))
        updated = self.run_state("update", str(self.workspace), child_path, "--criterion", "new observable outcome")
        self.assertEqual(updated.returncode, 0, updated.stdout)
        text = child.read_text(encoding="utf-8")
        self.assertIn('criterion: "new observable outcome"', text)
        self.assertIn("## 完成判据\nnew observable outcome", text)
        self.assertNotIn("## 完成判据\nverified outcome", text)

    def test_pending_child_can_be_activated_without_completing_parent(self) -> None:
        self.init("parent")
        self.init("child", "parent")
        child_path = "parent/subtasks/child"
        activated = self.run_state("update", str(self.workspace), child_path, "--status", "active", "--current-ref", "plan")
        self.assertEqual(activated.returncode, 0, activated.stdout)
        parent = self.run_state("reconcile", str(self.workspace), "parent")
        self.assertEqual(parent.returncode, 0, parent.stdout)
        payload = json.loads(parent.stdout)
        self.assertEqual(payload["children"], {"child": "active"})
        self.assertIsNone(payload["recommended_ref"])

    def test_reconcile_does_not_infer_done_from_archived_driver(self) -> None:
        self.init("parent")
        updated = self.run_state("update", str(self.workspace), "parent", "--execution", "openspec", "--current-ref", "review", "--driver", "parent-driver")
        self.assertEqual(updated.returncode, 0, updated.stdout)
        archive = self.workspace / "openspec" / "changes" / "archive" / "parent-driver"
        archive.mkdir(parents=True)
        result = self.run_state("reconcile", str(self.workspace), "parent")
        self.assertEqual(result.returncode, 0, result.stdout)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "active")
        self.assertEqual(payload["current_ref"], "review")
        self.assertIsNone(payload["recommended_ref"])

    def test_driver_identity_is_validated(self) -> None:
        self.init("parent")
        result = self.run_state("update", str(self.workspace), "parent", "--driver", "another-driver")
        self.assertEqual(result.returncode, 1)
        self.assertIn("parent-driver", result.stdout)
        task = self.workspace / "tasks" / "ongoing" / "parent" / "TASK.md"
        self.assertIn("driver: null", task.read_text(encoding="utf-8"))

    def test_concurrent_init_has_one_winner_and_valid_index(self) -> None:
        from concurrent.futures import ThreadPoolExecutor

        args = ("init", str(self.workspace), "race", "--title", "race", "--criterion", "one task")
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda _: self.run_state(*args), range(6)))
        self.assertEqual([result.returncode for result in results].count(0), 1, [r.stdout for r in results])
        self.assertEqual([result.returncode for result in results].count(1), 5)
        for result in results:
            json.loads(result.stdout)
        index = (self.workspace / "tasks" / "INDEX.md").read_text(encoding="utf-8")
        self.assertEqual(index.count("| ongoing/race |"), 1)
        task = self.workspace / "tasks" / "ongoing" / "race" / "TASK.md"
        self.assertTrue(task.is_file())
        self.assertIn("status: active", task.read_text(encoding="utf-8"))

    def test_claim_requires_active_child_and_is_idempotent(self) -> None:
        self.init("parent")
        self.init("child", "parent")
        child_path = "parent/subtasks/child"
        root_claim = self.run_state("claim", str(self.workspace), "parent", "--owner", "worker-one")
        self.assertEqual(root_claim.returncode, 1)
        pending_claim = self.run_state("claim", str(self.workspace), child_path, "--owner", "worker-one")
        self.assertEqual(pending_claim.returncode, 1)
        self.run_state("update", str(self.workspace), child_path, "--status", "active", "--current-ref", "plan")
        claimed = self.run_state("claim", str(self.workspace), child_path, "--owner", "worker-one")
        self.assertEqual(claimed.returncode, 0, claimed.stdout)
        task = self.workspace / "tasks" / "ongoing" / "parent" / "subtasks" / "child" / "TASK.md"
        text = task.read_text(encoding="utf-8")
        self.assertIn("claimed_by: worker-one", text)
        self.assertRegex(text, r"claimed_at: \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00")
        claimed_at = next(line for line in text.splitlines() if line.startswith("claimed_at:"))
        repeated = self.run_state("claim", str(self.workspace), child_path, "--owner", "worker-one")
        self.assertEqual(repeated.returncode, 0, repeated.stdout)
        self.assertIn(claimed_at, task.read_text(encoding="utf-8"))
        other = self.run_state("claim", str(self.workspace), child_path, "--owner", "worker-two")
        self.assertEqual(other.returncode, 1)
        self.assertIn("worker-one", task.read_text(encoding="utf-8"))

    def test_release_checks_owner_and_reconcile_preserves_claim(self) -> None:
        self.init("parent")
        self.init("child", "parent")
        child_path = "parent/subtasks/child"
        self.run_state("update", str(self.workspace), child_path, "--status", "active", "--current-ref", "plan")
        self.run_state("claim", str(self.workspace), child_path, "--owner", "worker-one")
        wrong_owner = self.run_state("release", str(self.workspace), child_path, "--owner", "worker-two")
        self.assertEqual(wrong_owner.returncode, 1)
        reconciled = self.run_state("reconcile", str(self.workspace), child_path, "--repair")
        self.assertEqual(reconciled.returncode, 0, reconciled.stdout)
        payload = json.loads(reconciled.stdout)
        self.assertEqual(payload["claimed_by"], "worker-one")
        task = self.workspace / "tasks" / "ongoing" / "parent" / "subtasks" / "child" / "TASK.md"
        self.assertIn("claimed_by: worker-one", task.read_text(encoding="utf-8"))
        forced = self.run_state("release", str(self.workspace), child_path, "--force")
        self.assertEqual(forced.returncode, 0, forced.stdout)
        text = task.read_text(encoding="utf-8")
        self.assertIn("claimed_by: null", text)
        self.assertIn("claimed_at: null", text)
        reclaimed = self.run_state("claim", str(self.workspace), child_path, "--owner", "worker-two")
        self.assertEqual(reclaimed.returncode, 0, reclaimed.stdout)

    def test_legacy_child_without_claim_fields_can_be_claimed(self) -> None:
        self.init("parent")
        self.init("child", "parent")
        child_path = "parent/subtasks/child"
        self.run_state("update", str(self.workspace), child_path, "--status", "active", "--current-ref", "plan")
        task = self.workspace / "tasks" / "ongoing" / "parent" / "subtasks" / "child" / "TASK.md"
        text = task.read_text(encoding="utf-8")
        text = "\n".join(line for line in text.splitlines() if not line.startswith(("claimed_by:", "claimed_at:"))) + "\n"
        task.write_text(text, encoding="utf-8")
        claimed = self.run_state("claim", str(self.workspace), child_path, "--owner", "legacy-worker")
        self.assertEqual(claimed.returncode, 0, claimed.stdout)
        self.assertIn("claimed_by: legacy-worker", task.read_text(encoding="utf-8"))

    def test_concurrent_claim_has_one_winner(self) -> None:
        from concurrent.futures import ThreadPoolExecutor

        self.init("parent")
        self.init("child", "parent")
        child_path = "parent/subtasks/child"
        self.run_state("update", str(self.workspace), child_path, "--status", "active", "--current-ref", "plan")

        def claim(owner: int) -> subprocess.CompletedProcess:
            return self.run_state("claim", str(self.workspace), child_path, "--owner", f"worker-{owner}")

        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(claim, range(6)))
        self.assertEqual([result.returncode for result in results].count(0), 1, [r.stdout for r in results])
        self.assertEqual([result.returncode for result in results].count(1), 5)
        for result in results:
            json.loads(result.stdout)
        task = self.workspace / "tasks" / "ongoing" / "parent" / "subtasks" / "child" / "TASK.md"
        self.assertRegex(task.read_text(encoding="utf-8"), r"claimed_by: worker-\d")


    def confirm_intent(self, task_root: Path, status: str = "confirmed") -> None:
        (task_root / "context" / "current.md").write_text(
            f"# 当前事实与假设\n\n## 意图\n- 确认状态：{status}\n", encoding="utf-8"
        )

    def confirm_plan(self, task_root: Path, status: str = "confirmed") -> None:
        (task_root / "PLAN.md").write_text(
            f"# plan\n\n{PREFLIGHT}\n## 实施确认\n- 状态：{status}\n", encoding="utf-8"
        )

    def test_execute_blocks_when_design_lacks_approval_or_plan_pending(self) -> None:
        self.init("major")
        root = self.workspace / "tasks" / "ongoing" / "major"
        self.confirm_intent(root)
        (root / "design").mkdir()
        (root / "design" / "arch.md").write_text("# arch\n", encoding="utf-8")
        blocked = self.run_state("update", str(self.workspace), "major", "--current-ref", "execute")
        self.assertEqual(blocked.returncode, 1)
        self.assertIn("APPROVED.md", blocked.stdout)
        (root / "reviews").mkdir()
        (root / "reviews" / "APPROVED.md").write_text("   \n", encoding="utf-8")
        empty_approval = self.run_state("update", str(self.workspace), "major", "--current-ref", "execute")
        self.assertEqual(empty_approval.returncode, 1)
        self.assertIn("APPROVED.md", empty_approval.stdout)
        (root / "reviews" / "APPROVED.md").write_text("# approved\n", encoding="utf-8")
        plan_blocked = self.run_state("update", str(self.workspace), "major", "--current-ref", "execute")
        self.assertEqual(plan_blocked.returncode, 1)
        self.assertIn("pending", plan_blocked.stdout)
        self.confirm_plan(root)
        allowed = self.run_state("update", str(self.workspace), "major", "--current-ref", "execute")
        self.assertEqual(allowed.returncode, 0, allowed.stdout)

    def test_child_execute_accepts_parent_approval(self) -> None:
        self.init("parent")
        self.init("child", "parent")
        parent = self.workspace / "tasks" / "ongoing" / "parent"
        child = parent / "subtasks" / "child"
        self.confirm_plan(child)
        (child / "design").mkdir()
        (child / "design" / "detail.md").write_text("# detail\n", encoding="utf-8")
        blocked = self.run_state("update", str(self.workspace), "parent/subtasks/child", "--status", "active", "--current-ref", "execute")
        self.assertEqual(blocked.returncode, 1)
        (parent / "reviews").mkdir()
        (parent / "reviews" / "APPROVED.md").write_text("# parent approved\n", encoding="utf-8")
        allowed = self.run_state("update", str(self.workspace), "parent/subtasks/child", "--status", "active", "--current-ref", "execute")
        self.assertEqual(allowed.returncode, 0, allowed.stdout)

    def test_legacy_intake_alias_normalizes_to_intent(self) -> None:
        self.init("legacy-ref")
        updated = self.run_state("update", str(self.workspace), "legacy-ref", "--current-ref", "intake")
        self.assertEqual(updated.returncode, 0, updated.stdout)
        task = self.workspace / "tasks" / "ongoing" / "legacy-ref" / "TASK.md"
        self.assertIn("current_ref: intent", task.read_text(encoding="utf-8"))

    def test_plan_and_execute_block_on_pending_intent_missing_plan_confirm_or_empty_criterion(self) -> None:
        created = self.run_state("init", str(self.workspace), "strict", "--title", "strict")
        self.assertEqual(created.returncode, 0, created.stdout)
        root = self.workspace / "tasks" / "ongoing" / "strict"
        plan_blocked = self.run_state("update", str(self.workspace), "strict", "--current-ref", "plan")
        self.assertEqual(plan_blocked.returncode, 1)
        self.assertIn("意图确认状态", plan_blocked.stdout)
        exec_blocked = self.run_state("update", str(self.workspace), "strict", "--current-ref", "execute")
        self.assertEqual(exec_blocked.returncode, 1)
        self.assertIn("意图确认状态", exec_blocked.stdout)
        self.confirm_intent(root)
        plan_ok = self.run_state("update", str(self.workspace), "strict", "--current-ref", "plan")
        self.assertEqual(plan_ok.returncode, 0, plan_ok.stdout)
        no_criterion = self.run_state("update", str(self.workspace), "strict", "--current-ref", "execute")
        self.assertEqual(no_criterion.returncode, 1)
        self.assertIn("criterion", no_criterion.stdout)
        (root / "PLAN.md").write_text("# 计划：没有实施确认节\n", encoding="utf-8")
        missing_confirm = self.run_state(
            "update", str(self.workspace), "strict", "--criterion", "verified", "--current-ref", "execute"
        )
        self.assertEqual(missing_confirm.returncode, 1)
        self.assertIn("missing", missing_confirm.stdout)
        self.confirm_plan(root)
        allowed = self.run_state(
            "update", str(self.workspace), "strict", "--criterion", "verified", "--current-ref", "execute"
        )
        self.assertEqual(allowed.returncode, 0, allowed.stdout)

    def test_done_blocks_on_empty_or_headings_only_summary(self) -> None:
        self.init("sumcheck")
        root = self.workspace / "tasks" / "ongoing" / "sumcheck"
        for bad in ("", "   \n", "# 交付总结\n\n## 结果与验证\n", "# 交付总结\n- TODO\n"):
            (root / "SUMMARY.md").write_text(bad, encoding="utf-8")
            blocked = self.run_state("update", str(self.workspace), "sumcheck", "--status", "done")
            self.assertEqual(blocked.returncode, 1, f"should block summary={bad!r}")
        (root / "SUMMARY.md").write_text("# 交付总结\n\n## 结果与验证\n- 测试全过。\n", encoding="utf-8")
        ok = self.run_state("update", str(self.workspace), "sumcheck", "--status", "done")
        self.assertEqual(ok.returncode, 0, ok.stdout)

    def test_criterion_with_quotes_round_trips_cleanly(self) -> None:
        text = '按钮文案由 "提交" 改为 "保存"，且单测全过'
        created = self.run_state("init", str(self.workspace), "quoted", "--title", "quoted", "--criterion", text)
        self.assertEqual(created.returncode, 0, created.stdout)
        for _ in range(2):
            upd = self.run_state("update", str(self.workspace), "quoted", "--current-ref", "explore")
            self.assertEqual(upd.returncode, 0, upd.stdout)
        task_text = (self.workspace / "tasks" / "ongoing" / "quoted" / "TASK.md").read_text(encoding="utf-8")
        self.assertIn(f"criterion: {json.dumps(text, ensure_ascii=False)}", task_text)


    def test_grill_design_doc_and_not_required_exempt_execute_gate(self) -> None:
        self.init("grill-only")
        root = self.workspace / "tasks" / "ongoing" / "grill-only"
        self.confirm_intent(root)
        self.confirm_plan(root)
        (root / "design").mkdir()
        (root / "design" / "grill.md").write_text("# grill notes\n", encoding="utf-8")
        ok_grill = self.run_state("update", str(self.workspace), "grill-only", "--current-ref", "execute")
        self.assertEqual(ok_grill.returncode, 0, ok_grill.stdout)

        self.init("light-design")
        root2 = self.workspace / "tasks" / "ongoing" / "light-design"
        self.confirm_intent(root2)
        (root2 / "PLAN.md").write_text(
            f"# plan\n\n{PREFLIGHT}\n## 实施确认\n- 状态：confirmed\n- 批准：not-required: 局部内部可逆调整\n",
            encoding="utf-8",
        )
        (root2 / "design").mkdir()
        (root2 / "design" / "notes.md").write_text("# local note\n", encoding="utf-8")
        ok_exempt = self.run_state("update", str(self.workspace), "light-design", "--current-ref", "execute")
        self.assertEqual(ok_exempt.returncode, 0, ok_exempt.stdout)

    def test_archive_and_reopen_subcommands_and_index_archive_date(self) -> None:
        self.init("ship-it")
        root = self.workspace / "tasks" / "ongoing" / "ship-it"
        (root / "SUMMARY.md").write_text(
            "# 交付总结\n\n## 结果与验证\n- pytest pass\n\n## 知识收口\n- 无新增知识\n",
            encoding="utf-8",
        )
        arch = self.run_state("archive", str(self.workspace), "ship-it", "--date", "2026-11-30")
        self.assertEqual(arch.returncode, 0, arch.stdout)
        archived_md = self.workspace / "tasks" / "archive" / "2026-11-30" / "ship-it" / "TASK.md"
        self.assertTrue(archived_md.is_file())
        self.assertIn('archived: "2026-11-30"', archived_md.read_text(encoding="utf-8"))
        index_text = (self.workspace / "tasks" / "INDEX.md").read_text(encoding="utf-8")
        self.assertIn("| ship-it | 2026-11-30 |", index_text)

        reop = self.run_state("reopen", str(self.workspace), "ship-it", "--reason", "发现边界回归")
        self.assertEqual(reop.returncode, 0, reop.stdout)
        reopened_md = self.workspace / "tasks" / "ongoing" / "ship-it" / "TASK.md"
        self.assertTrue(reopened_md.is_file())
        txt = reopened_md.read_text(encoding="utf-8")
        self.assertIn("status: active", txt)
        self.assertIn('reopen_reason: "发现边界回归"', txt)


    def test_summary_aggregates_needs_decision_and_ready_to_merge(self) -> None:
        empty = self.run_state("summary", str(self.workspace), "--json")
        self.assertEqual(empty.returncode, 0, empty.stdout)
        self.assertEqual(json.loads(empty.stdout)["counts"]["total"], 0)

        # 1) pending intent -> needs_decision
        self.init("alpha")
        # 2) blocked task -> needs_decision
        self.init("beta")
        self.run_state("update", str(self.workspace), "beta", "--status", "blocked", "--next", "等待接口文档")
        # 3) close + SUMMARY.md + registered worktree branch -> ready_to_merge
        self.init("gamma")
        gamma = self.workspace / "tasks" / "ongoing" / "gamma"
        self.confirm_intent(gamma)
        self.confirm_plan(gamma)
        (gamma / "SUMMARY.md").write_text("# 交付总结\n\n- 验证全过\n", encoding="utf-8")
        self.run_state("update", str(self.workspace), "gamma", "--current-ref", "close")
        wt_reg = self.workspace / "worktrees" / "gamma" / "registry.json"
        wt_reg.parent.mkdir(parents=True, exist_ok=True)
        wt_reg.write_text(
            json.dumps(
                {
                    "version": 1,
                    "task_id": "gamma",
                    "repos": {"app": {"branch": "task/gamma", "worktree": str(self.workspace / "worktrees/gamma/app")}},
                }
            ),
            encoding="utf-8",
        )

        res_json = self.run_state("summary", str(self.workspace), "--json")
        self.assertEqual(res_json.returncode, 0, res_json.stdout + res_json.stderr)
        payload = json.loads(res_json.stdout)
        self.assertEqual(payload["counts"]["total"], 3)
        self.assertEqual(payload["counts"]["needs_decision"], 2)
        self.assertEqual(payload["counts"]["ready_to_merge"], 1)
        decision_ids = {item["task_path"]: item["reasons"] for item in payload["needs_decision"]}
        self.assertIn("intent-pending", decision_ids["alpha"])
        self.assertIn("blocked", decision_ids["beta"])
        self.assertEqual(payload["ready_to_merge"][0]["task_path"], "gamma")
        self.assertEqual(payload["ready_to_merge"][0]["branches"], ["task/gamma"])

        res_text = self.run_state("summary", str(self.workspace))
        self.assertEqual(res_text.returncode, 0, res_text.stdout + res_text.stderr)
        self.assertIn("任务总览：共 3 项", res_text.stdout)
        self.assertIn("待拍板：", res_text.stdout)
        self.assertIn("待合入：", res_text.stdout)
        self.assertIn("task/gamma", res_text.stdout)

    def test_confirm_state_allows_inline_cjk_parenthetical_note(self) -> None:
        self.init("cjk-note")
        root = self.workspace / "tasks" / "ongoing" / "cjk-note"
        (root / "context" / "current.md").write_text(
            "# 当前事实与假设\n\n## 意图\n- 确认状态：confirmed（2026-12-11 用户回复「确认」）\n",
            encoding="utf-8",
        )
        (root / "PLAN.md").write_text(
            f"# plan\n\n{PREFLIGHT}\n## 实施确认\n- 状态：confirmed（2026-12-11 用户批准）\n",
            encoding="utf-8",
        )
        res = self.run_state("update", str(self.workspace), "cjk-note", "--current-ref", "execute")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def ready_root(self, task: str, mode: str = "human") -> Path:
        created = self.run_state(
            "init", str(self.workspace), task, "--title", task, "--criterion", "verified outcome", "--confirm-mode", mode,
        )
        self.assertEqual(created.returncode, 0, created.stdout)
        root = self.workspace / "tasks" / "ongoing" / task
        self.confirm_intent(root)
        self.confirm_plan(root)
        return root

    def execute(self, task: str, *extra: str) -> subprocess.CompletedProcess:
        return self.run_state("update", str(self.workspace), task, *extra, "--current-ref", "execute")

    def assert_blocked(self, result: subprocess.CompletedProcess, *needles: str) -> None:
        self.assertEqual(result.returncode, 1, result.stdout)
        for needle in needles:
            self.assertIn(needle, json.loads(result.stdout)["error"])

    def test_init_plan_only_flipped_to_confirmed_cannot_execute(self) -> None:
        self.init("flip")
        root = self.workspace / "tasks" / "ongoing" / "flip"
        self.confirm_intent(root)
        plan = root / "PLAN.md"
        self.assertIn("## 开工前提", plan.read_text(encoding="utf-8"))
        plan.write_text(plan.read_text(encoding="utf-8").replace("状态：pending", "状态：confirmed"), encoding="utf-8")
        self.assert_blocked(self.execute("flip"), "占位步骤", "验收对照", "关键前提", "基线", "出错后果")
        self.assertIn("current_ref: intent", (root / "TASK.md").read_text(encoding="utf-8"))

    def test_execute_lists_missing_preflight_fields(self) -> None:
        root = self.ready_root("fields")
        plan = root / "PLAN.md"
        full = plan.read_text(encoding="utf-8")
        plan.write_text(full.replace(PREFLIGHT, ""), encoding="utf-8")
        self.assert_blocked(self.execute("fields"), "开工前提", "基线")
        cases = {
            "- 基线：app@1a2b3c4，不落后远端\n": ("", "基线"),
            "接口返回 200 → 步骤 1，跑 focused tests": ("TBD", "验收对照"),
            "低，git 还原即可": ("可能有影响", "出错后果"),
            "无，只改本仓内部函数": ("status 取值为 1/2，未核实", "关键前提"),
        }
        for old, (new, field) in cases.items():
            with self.subTest(field=field):
                plan.write_text(full.replace(old, new), encoding="utf-8")
                self.assert_blocked(self.execute("fields"), field)
        plan.write_text(full, encoding="utf-8")
        allowed = self.execute("fields")
        self.assertEqual(allowed.returncode, 0, allowed.stdout)

    def test_preflight_fields_accept_nested_items(self) -> None:
        root = self.ready_root("nested")
        plan = root / "PLAN.md"
        plan.write_text(plan.read_text(encoding="utf-8").replace(
            "- 关键前提：无，只改本仓内部函数",
            "- **关键前提**：\n  - status 取值 1/2：`curl` 真实响应，见 evidence/api.txt\n  - 无未核实项",
        ), encoding="utf-8")
        allowed = self.execute("nested")
        self.assertEqual(allowed.returncode, 0, allowed.stdout)

    def test_open_question_blocks_execute_unless_carried_with_reason(self) -> None:
        root = self.ready_root("open-question")
        context = root / "context" / "current.md"
        context.write_text(
            context.read_text(encoding="utf-8")
            + "\n## 未决问题\n| ID | 问题 | 解决形式 | 依赖 |\n|---|---|---|---|\n"
            "| U-1 | 上游是否重试 | 有出处的事实 | 无 |\n| U-12 | 文案用哪句 | D-n 决定 | 无 |\n"
            "\n## 当前结论\nU-3 已解决\n",
            encoding="utf-8",
        )
        blocked = self.execute("open-question")
        self.assert_blocked(blocked, "U-1", "U-12", "带入未决")
        self.assertNotIn("U-3", blocked.stdout)
        plan = root / "PLAN.md"
        full = plan.read_text(encoding="utf-8")
        plan.write_text(full.replace("带入未决：无", "带入未决：U-12：文案可后补，不影响接口"), encoding="utf-8")
        partly = self.execute("open-question")
        self.assert_blocked(partly, "U-1")
        self.assertNotIn("U-12", partly.stdout)
        plan.write_text(full.replace("带入未决：无", "带入未决：U-1、U-12"), encoding="utf-8")
        self.assert_blocked(self.execute("open-question"), "U-12")
        plan.write_text(
            full.replace("带入未决：无", "带入未决：\n  - U-1：先按不重试实现，重试只影响日志\n  - U-12：文案可后补"),
            encoding="utf-8",
        )
        allowed = self.execute("open-question")
        self.assertEqual(allowed.returncode, 0, allowed.stdout)

    def test_rejected_or_pending_approval_does_not_pass(self) -> None:
        root = self.ready_root("rejected")
        (root / "design").mkdir()
        (root / "design" / "arch.md").write_text("# arch\n", encoding="utf-8")
        (root / "reviews").mkdir()
        approved = root / "reviews" / "APPROVED.md"
        for text in (
            "驳回,不同意\n", "# 批准\n\n- 结论：未批准，等用户回复\n", "## 结论\n\n待批准\n",
            "## 结论与依据\n\n驳回\n", "- **审批结论**：rejected\n", "# 方案被驳回\n", "- 日期：2026-12-01\n- 状态：pending\n",
        ):
            with self.subTest(text=text):
                approved.write_text(text, encoding="utf-8")
                self.assert_blocked(self.execute("rejected"), "APPROVED.md")
        approved.write_text("# 批准\n\n- 结论：已批准，备选方案 B 驳回\n", encoding="utf-8")
        allowed = self.execute("rejected")
        self.assertEqual(allowed.returncode, 0, allowed.stdout)

    def test_high_consequence_requires_real_approval(self) -> None:
        root = self.ready_root("money")
        plan = root / "PLAN.md"
        plan.write_text(
            plan.read_text(encoding="utf-8").replace("低，git 还原即可", "高：批量改写计费记录")
            + "- 批准：not-required: 内部改动\n",
            encoding="utf-8",
        )
        self.assert_blocked(self.execute("money"), "出错后果", "APPROVED.md")
        (root / "reviews").mkdir()
        (root / "reviews" / "APPROVED.md").write_text("- 结论：已批准\n", encoding="utf-8")
        allowed = self.execute("money")
        self.assertEqual(allowed.returncode, 0, allowed.stdout)

    def test_criterion_change_invalidates_old_confirmations(self) -> None:
        root = self.ready_root("shift")
        self.assert_blocked(self.execute("shift", "--criterion", "another outcome"), "criterion")
        self.assertIn('criterion: "verified outcome"', (root / "TASK.md").read_text(encoding="utf-8"))
        same = self.execute("shift", "--criterion", "verified outcome")
        self.assertEqual(same.returncode, 0, same.stdout)
        self.assertEqual(json.loads(same.stdout)["confirmations_reset"], [])
        changed = self.run_state("update", str(self.workspace), "shift", "--criterion", "another outcome")
        self.assertEqual(changed.returncode, 0, changed.stdout)
        self.assertEqual(json.loads(changed.stdout)["confirmations_reset"], ["context/current.md", "PLAN.md"])
        self.assertIn("确认状态：pending", (root / "context" / "current.md").read_text(encoding="utf-8"))
        self.assertIn("状态：pending", (root / "PLAN.md").read_text(encoding="utf-8"))
        self.assert_blocked(self.execute("shift"), "意图确认状态")

    def test_human_mode_does_not_accept_not_required(self) -> None:
        root = self.ready_root("human-skip")
        self.confirm_plan(root, "not-required")
        self.assert_blocked(self.execute("human-skip"), "实施确认", "human")
        self.confirm_plan(root)
        self.confirm_intent(root, "not-required")
        self.assert_blocked(self.execute("human-skip"), "意图确认状态", "human")
        goal = self.ready_root("goal-skip", "goal")
        self.confirm_plan(goal, "not-required")
        self.confirm_intent(goal, "not-required")
        allowed = self.execute("goal-skip")
        self.assertEqual(allowed.returncode, 0, allowed.stdout)

    def test_child_execute_requires_active_status_and_approved_parent_design(self) -> None:
        parent = self.ready_root("tree")
        self.init("child", "tree")
        child_path = "tree/subtasks/child"
        self.confirm_plan(parent / "subtasks" / "child")
        self.assert_blocked(self.execute(child_path), "active")
        (parent / "design").mkdir()
        (parent / "design" / "contract.md").write_text("# contract\n", encoding="utf-8")
        self.assert_blocked(self.execute(child_path, "--status", "active"), "父任务", "APPROVED.md")
        (parent / "reviews").mkdir()
        (parent / "reviews" / "APPROVED.md").write_text("- 结论：approved\n", encoding="utf-8")
        allowed = self.execute(child_path, "--status", "active")
        self.assertEqual(allowed.returncode, 0, allowed.stdout)

    def test_abandoned_task_stays_archived(self) -> None:
        self.init("dropped")
        self.init("child", "dropped")
        marked = self.run_state("update", str(self.workspace), "dropped", "--status", "archived")
        self.assertEqual(marked.returncode, 0, marked.stdout)
        arch = self.run_state("archive", str(self.workspace), "dropped", "--date", "2026-12-20")
        self.assertEqual(arch.returncode, 0, arch.stdout)
        text = (self.workspace / "tasks/archive/2026-12-20/dropped/TASK.md").read_text(encoding="utf-8")
        self.assertIn("status: archived", text)

    def test_reopen_invalidates_old_confirmations(self) -> None:
        root = self.ready_root("again")
        (root / "SUMMARY.md").write_text("# 交付总结\n- 测试全过\n", encoding="utf-8")
        self.assertEqual(self.run_state("archive", str(self.workspace), "again").returncode, 0)
        reopened = self.run_state("reopen", str(self.workspace), "again", "--reason", "边界回归")
        self.assertEqual(reopened.returncode, 0, reopened.stdout)
        self.assertEqual(json.loads(reopened.stdout)["confirmations_reset"], ["context/current.md", "PLAN.md"])
        self.assertIn("current_ref: intent", (root / "TASK.md").read_text(encoding="utf-8"))
        self.assert_blocked(self.execute("again"), "意图确认状态")

    def test_reactivated_child_needs_a_fresh_plan_confirmation(self) -> None:
        parent = self.ready_root("family")
        self.init("child", "family")
        child, child_path = parent / "subtasks" / "child", "family/subtasks/child"
        self.confirm_plan(child)
        (child / "SUMMARY.md").write_text("- 测试全过\n", encoding="utf-8")
        self.assertEqual(self.run_state("update", str(self.workspace), child_path, "--status", "done").returncode, 0)
        self.assert_blocked(self.execute(child_path, "--status", "active"), "confirm")
        revived = self.run_state("update", str(self.workspace), child_path, "--status", "active", "--current-ref", "plan")
        self.assertEqual(json.loads(revived.stdout)["confirmations_reset"], ["PLAN.md"])
        self.assert_blocked(self.execute(child_path), "实施确认")
        self.confirm_plan(child)
        self.assertEqual(self.execute(child_path).returncode, 0)

    def test_task_already_in_execute_can_still_be_updated_and_resumed(self) -> None:
        root = self.ready_root("legacy")
        self.assertEqual(self.execute("legacy").returncode, 0)
        (root / "PLAN.md").write_text("# plan\n\n## 实施确认\n- 状态：confirmed\n", encoding="utf-8")
        self.assertEqual(self.run_state("reconcile", str(self.workspace), "legacy").returncode, 0)
        updated = self.run_state("update", str(self.workspace), "legacy", "--next", "继续步骤 2")
        self.assertEqual(updated.returncode, 0, updated.stdout)


if __name__ == "__main__":
    unittest.main()
