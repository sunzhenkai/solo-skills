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


VALID_SUMMARY = "# 交付总结\n\n## 结果与验证\n- 运行 `unittest` 全过（exit 0）。\n"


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
        (parent / "SUMMARY.md").write_text(VALID_SUMMARY, encoding="utf-8")
        result = self.run_state("update", str(self.workspace), "parent", "--status", "done")
        self.assertEqual(result.returncode, 1)
        child_path = "parent/subtasks/child"
        result = self.run_state("update", str(self.workspace), child_path, "--status", "done")
        self.assertEqual(result.returncode, 1)
        (parent / "subtasks" / "child" / "SUMMARY.md").write_text(VALID_SUMMARY, encoding="utf-8")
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
        self.run_state("update", str(self.workspace), "parent", "--current-ref", "decompose", "--next", "跟踪子任务进度")
        child = self.workspace / "tasks" / "ongoing" / "parent" / "subtasks" / "child"
        (child / "SUMMARY.md").write_text(VALID_SUMMARY, encoding="utf-8")
        self.run_state("update", str(self.workspace), "parent/subtasks/child", "--status", "done")
        result = self.run_state("reconcile", str(self.workspace), "parent", "--repair")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(json.loads(result.stdout)["recommended_ref"], "verify")
        parent_text = (self.workspace / "tasks" / "ongoing" / "parent" / "TASK.md").read_text(encoding="utf-8")
        self.assertIn("跟踪子任务进度", parent_text)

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

    def write_stamped_approval(self, task_path: str, text: str = "- 结论：已批准\n") -> Path:
        parts = task_path.split("/")
        root = (
            self.workspace / "tasks" / "ongoing" / parts[0] / "subtasks" / parts[2]
            if len(parts) == 3
            else self.workspace / "tasks" / "ongoing" / task_path
        )
        (root / "reviews").mkdir(exist_ok=True)
        approved = root / "reviews" / "APPROVED.md"
        approved.write_text(text, encoding="utf-8")
        res = self.run_state("approval-digest", str(self.workspace), task_path, "--stamp")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        return approved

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
        unstamped = self.run_state("update", str(self.workspace), "major", "--current-ref", "execute")
        self.assertEqual(unstamped.returncode, 1)
        self.assertIn("approval-unstamped", unstamped.stdout)
        self.write_stamped_approval("major", "# approved\n")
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
        self.write_stamped_approval("parent", "# parent approved\n")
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
        for bad in (
            "",
            "   \n",
            "# 交付总结\n\n## 结果与验证\n",
            "# 交付总结\n- TODO\n",
            "# 交付总结\n\n## 结果与验证\n- 已完成\n",
            "# 交付总结\n\n## 结果与验证\n- 尚未运行测试\n",
            "# 交付总结\n\n## 结果与验证\n- 测试全过。\n",
            "# 交付总结\n\n## 结果与验证\n- 运行 `pytest` 失败\n",
            "# 交付总结\n\n## 结果与验证\n- `pytest` 210/220 passed, 10 failures\n",
        ):
            (root / "SUMMARY.md").write_text(bad, encoding="utf-8")
            blocked = self.run_state("update", str(self.workspace), "sumcheck", "--status", "done")
            self.assertEqual(blocked.returncode, 1, f"should block summary={bad!r}")
        for good in (
            "# 交付总结\n\n## 结果与验证\n- 运行 focused tests 全过（exit 0）。\n",
            "# 交付总结\n\n## 结果与验证\n- 人工核对全部 3 项条目与原文一致。\n",
            "# 交付总结\n\n## 结果与验证\n- 实跑 `make check-style` 0 告警。\n",
            "# 交付总结\n\n## 结果与验证\n- `pytest` 220/220 passed, 0 failures\n",
        ):
            (root / "SUMMARY.md").write_text(good, encoding="utf-8")
            ok = self.run_state("update", str(self.workspace), "sumcheck", "--status", "done")
            self.assertEqual(ok.returncode, 0, f"should allow summary={good!r}: {ok.stdout}")
            # reset status back to active without triggering stale_reason for next sub-case
            task_md = root / "TASK.md"
            task_md.write_text(task_md.read_text(encoding="utf-8").replace("status: done", "status: active"), encoding="utf-8")

    def test_criterion_with_quotes_round_trips_cleanly(self) -> None:
        text = '按钮文案由 "提交" 改为 "保存"，且单测全过'
        created = self.run_state("init", str(self.workspace), "quoted", "--title", "quoted", "--criterion", text)
        self.assertEqual(created.returncode, 0, created.stdout)
        for _ in range(2):
            upd = self.run_state("update", str(self.workspace), "quoted", "--current-ref", "explore")
            self.assertEqual(upd.returncode, 0, upd.stdout)
        task_text = (self.workspace / "tasks" / "ongoing" / "quoted" / "TASK.md").read_text(encoding="utf-8")
        self.assertIn(f"criterion: {json.dumps(text, ensure_ascii=False)}", task_text)


    def test_grill_design_doc_exempt_but_design_notes_cannot_use_not_required(self) -> None:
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
        blocked = self.run_state("update", str(self.workspace), "light-design", "--current-ref", "execute")
        self.assertEqual(blocked.returncode, 1, blocked.stdout)
        self.assertIn("APPROVED.md", blocked.stdout)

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
        (gamma / "SUMMARY.md").write_text(VALID_SUMMARY, encoding="utf-8")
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
            "- 结论：暂缓\n", "- 结论：草稿\n", "- 结论：讨论中\n", "- 结论：有条件通过\n",
            "- 结论：TBD\n", "- 结论：WIP\n", "- 结论：stale（criterion 已变更，须重新批准）\n",
            "- 结论：已审批，结论为驳回\n", "- 结论：已批准（有条件：测试通过后生效）\n",
            "- 结论：已批准（待联调后生效）\n", "- 结论：approved: false\n",
            "- 结论：已批准\n- 结论：驳回\n", "- 结论：已批准\n- 状态：驳回\n",
            "- 状态：用户已确认\n", "# APPROVED\n\n还没给用户看\n",
        ):
            with self.subTest(text=text):
                approved.write_text(text, encoding="utf-8")
                self.assert_blocked(self.execute("rejected"), "APPROVED.md")
        # 结论行只写精确状态，被放弃备选方案另起备注行（废除单行混写以堵住尾注绕过）
        for ok_text in (
            "# 批准\n\n- 结论：已批准\n- 备注：备选方案 B 驳回\n",
            "- 结论：已批准\n- 评审结果：异源审无 P0/P1\n- 状态：用户已确认\n",
            "- 结论：已批准\n- 评审结果：无未通过项\n",
            "- 结论：已通过\n",
            "- 结论：已批准（2026-12-23 用户确认）\n",
            "- 审批状态：已批准\n",
        ):
            with self.subTest(ok_text=ok_text):
                self.write_stamped_approval("rejected", ok_text)
                allowed = self.execute("rejected")
                self.assertEqual(allowed.returncode, 0, allowed.stdout)
                self.run_state("update", str(self.workspace), "rejected", "--current-ref", "plan")

    def test_high_consequence_requires_real_approval(self) -> None:
        root = self.ready_root("money")
        plan = root / "PLAN.md"
        plan.write_text(
            plan.read_text(encoding="utf-8").replace("低，git 还原即可", "高：批量改写计费记录")
            + "- 批准：not-required: 内部改动\n",
            encoding="utf-8",
        )
        self.assert_blocked(self.execute("money"), "出错后果", "APPROVED.md")
        self.write_stamped_approval("money", "- 结论：已批准\n")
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
        self.write_stamped_approval("tree", "- 结论：approved\n")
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
        (root / "SUMMARY.md").write_text(VALID_SUMMARY, encoding="utf-8")
        self.assertEqual(self.run_state("archive", str(self.workspace), "again").returncode, 0)
        reopened = self.run_state("reopen", str(self.workspace), "again", "--reason", "边界回归")
        self.assertEqual(reopened.returncode, 0, reopened.stdout)
        self.assertEqual(json.loads(reopened.stdout)["confirmations_reset"], ["context/current.md", "PLAN.md"])
        self.assertIn("current_ref: intent", (root / "TASK.md").read_text(encoding="utf-8"))
        self.assertIn("invalidated_verify_sha256:", (root / "TASK.md").read_text(encoding="utf-8"))
        self.assert_blocked(self.execute("again"), "意图确认状态")
        # 重开后旧 SUMMARY 不能直接再次标 done，须追加新验证
        self.assert_blocked(self.run_state("update", str(self.workspace), "again", "--status", "done"), "旧验证")
        with (root / "SUMMARY.md").open("a", encoding="utf-8") as handle:
            handle.write("\n## 变更后补充验证\n- 实跑边界回归 `unittest` 全部通过（exit 0）。\n")
        self.assertEqual(self.run_state("update", str(self.workspace), "again", "--status", "done").returncode, 0)
        self.assertNotIn("invalidated_verify_sha256:", (root / "TASK.md").read_text(encoding="utf-8"))

    def test_reactivated_child_needs_a_fresh_plan_confirmation(self) -> None:
        parent = self.ready_root("family")
        self.init("child", "family")
        child, child_path = parent / "subtasks" / "child", "family/subtasks/child"
        self.confirm_plan(child)
        (child / "SUMMARY.md").write_text(VALID_SUMMARY, encoding="utf-8")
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

    def test_reviews_approved_shadows_legacy_and_blocks_not_required_override(self) -> None:
        root = self.ready_root("shadow")
        (root / "approve").mkdir()
        (root / "approve" / "APPROVED.md").write_text("- 结论：驳回\n", encoding="utf-8")
        (root / "PLAN.md").write_text(
            (root / "PLAN.md").read_text(encoding="utf-8") + "- 批准：not-required: 内部改动\n",
            encoding="utf-8",
        )
        # 即使无 design 且低后果，已有驳回批准文件不可被 not-required 覆盖
        self.assert_blocked(self.execute("shadow"), "APPROVED.md")
        # 迁到 reviews/APPROVED.md 已批准并补指纹后，新文件唯一生效
        self.write_stamped_approval("shadow", "- 结论：已批准\n")
        self.assertEqual(self.execute("shadow").returncode, 0)
        # 反过来：reviews/APPROVED.md 失效时不可回退读旧 approve/APPROVED.md
        self.run_state("update", str(self.workspace), "shadow", "--current-ref", "plan")
        (root / "approve" / "APPROVED.md").write_text("# APPROVED\n\n- 采纳 D-1。\n", encoding="utf-8")
        (root / "reviews" / "APPROVED.md").write_text("- 结论：stale\n", encoding="utf-8")
        self.assert_blocked(self.execute("shadow"), "APPROVED.md")

    def test_child_parent_approval_checks_roadmap_coverage_and_own_rejection(self) -> None:
        parent = self.ready_root("rm-parent")
        self.init("child", "rm-parent")
        child = parent / "subtasks" / "child"
        child_path = "rm-parent/subtasks/child"
        self.confirm_plan(child)
        (child / "design").mkdir()
        (child / "design" / "detail.md").write_text("# detail\n", encoding="utf-8")
        (parent / "ROADMAP.md").write_text(
            "| 项 | 类型 | 目标 | 子判据 | 涉及仓库 | 依赖 | 交付边界 |\n"
            "|---|---|---|---|---|---|---|\n"
            "| child | 子任务 | 子目标 | verified outcome | app | 无 | 分支 |\n",
            encoding="utf-8",
        )
        self.write_stamped_approval("rm-parent", "- 结论：已批准\n")
        self.assertEqual(self.execute(child_path, "--status", "active").returncode, 0)
        # 子任务判据偏离父 ROADMAP 时不能继承父批准
        self.run_state("update", str(self.workspace), child_path, "--criterion", "expanded outcome")
        self.confirm_plan(child)
        self.assert_blocked(self.execute(child_path), "ROADMAP.md")
        # 子任务自己的驳回批准也不能被父批准覆盖
        self.run_state("update", str(self.workspace), child_path, "--criterion", "verified outcome")
        self.confirm_plan(child)
        (child / "reviews").mkdir()
        (child / "reviews" / "APPROVED.md").write_text("- 结论：驳回\n", encoding="utf-8")
        self.assert_blocked(self.execute(child_path), "APPROVED.md")

    def test_criterion_change_stales_approval_rolls_back_execute_and_blocks_done(self) -> None:
        root = self.ready_root("stale-flow")
        (root / "design").mkdir()
        (root / "design" / "arch.md").write_text("# arch\n", encoding="utf-8")
        self.write_stamped_approval("stale-flow", "- 结论：已批准\n")
        self.assertEqual(self.execute("stale-flow").returncode, 0)
        (root / "SUMMARY.md").write_text(VALID_SUMMARY, encoding="utf-8")
        # 同次修改 criterion 并标 done 或维持 verify/close 必须被拒
        self.assert_blocked(
            self.run_state("update", str(self.workspace), "stale-flow", "--criterion", "new crit", "--status", "done"),
            "不能同次标 done",
        )
        self.assert_blocked(
            self.run_state("update", str(self.workspace), "stale-flow", "--criterion", "new crit", "--current-ref", "verify"),
            "criterion",
        )
        # 单改 criterion：自动将 execute 回退到 intent，APPROVED 标 stale，SUMMARY 不被改写
        changed = self.run_state("update", str(self.workspace), "stale-flow", "--criterion", "new crit")
        self.assertEqual(changed.returncode, 0, changed.stdout)
        self.assertEqual(
            json.loads(changed.stdout)["confirmations_reset"],
            ["context/current.md", "PLAN.md", "reviews/APPROVED.md"],
        )
        self.assertIn("current_ref: intent", (root / "TASK.md").read_text(encoding="utf-8"))
        self.assertIn("stale", (root / "reviews" / "APPROVED.md").read_text(encoding="utf-8"))
        self.assertEqual((root / "SUMMARY.md").read_text(encoding="utf-8"), VALID_SUMMARY)
        self.confirm_intent(root)
        self.confirm_plan(root)
        self.assert_blocked(self.execute("stale-flow"), "APPROVED.md")

    def test_done_blocks_open_questions_various_formats_and_review_findings(self) -> None:
        root = self.ready_root("close-gate")
        (root / "SUMMARY.md").write_text(VALID_SUMMARY, encoding="utf-8")
        # 1) 有序列表与反引号表格中的 U-n 均拦截 done
        for block in (
            "\n## 未决问题\n1. U-1：上游重试语义\n",
            "\n## 未决问题\n| ID | 问题 |\n|---|---|\n| `U-2` | 字段名 |\n",
            "\n## 未决问题\n散文提到 U-3 但没列清单\n",
        ):
            with self.subTest(block=block):
                (root / "context" / "current.md").write_text(
                    "# 当前事实\n\n## 意图\n- 确认状态：confirmed\n" + block,
                    encoding="utf-8",
                )
                self.assert_blocked(self.run_state("update", str(self.workspace), "close-gate", "--status", "done"), "U-")
        self.confirm_intent(root)

        # 2) reviews/*.md 处置表按列校验（防 not fixed 整行绕过）
        (root / "reviews").mkdir()
        rf = root / "reviews" / "code.md"
        for bad_rf in (
            "## 处置记录\n| ID | 级别 | 摘要 | 状态 | 依据 |\n|---|---|---|---|---|\n| RF-1 | Major | 仍然失败；not fixed | open | - |\n",
            "## 处置记录\n| ID | 级别 | 摘要 | 状态 | 依据 |\n|---|---|---|---|---|\n| RF-2 | Blocker | 已修待审 | fixed-pending-recheck | commit abc |\n",
            "## 处置记录\n| ID | 级别 | 摘要 | 状态 | 依据 |\n|---|---|---|---|---|\n| RF-3 | Major | 已修 | fixed | - |\n",
            "正文提到 RF-4 (Blocker) 尚未修复，且没有处置表。\n",
        ):
            with self.subTest(bad_rf=bad_rf):
                rf.write_text(bad_rf, encoding="utf-8")
                self.assert_blocked(self.run_state("update", str(self.workspace), "close-gate", "--status", "done"), "RF-")

        # human 允许带依据的 accepted-recorded；goal 拒绝
        rf.write_text(
            "原始评审：RF-1 (Major) open\n\n"
            "## 处置记录\n| ID | 级别 | 摘要 | 状态 | 依据 |\n|---|---|---|---|---|\n"
            "| RF-1 | Major | 边界延后 | accepted-recorded | 2026-12-23 用户明确接受延后 |\n"
            "| RF-2 | Blocker | 空指针 | fixed | commit abc123 + unittest 全过 |\n",
            encoding="utf-8",
        )
        self.run_state("update", str(self.workspace), "close-gate", "--confirm-mode", "goal")
        self.assert_blocked(self.run_state("update", str(self.workspace), "close-gate", "--status", "done"), "goal")
        self.run_state("update", str(self.workspace), "close-gate", "--confirm-mode", "human")
        self.assertEqual(self.run_state("update", str(self.workspace), "close-gate", "--status", "done").returncode, 0)

    def test_reconcile_protects_close_blocked_replanning_and_flags_known_stale_execute(self) -> None:
        parent = self.ready_root("rec-parent")
        self.init("child", "rec-parent")
        child = parent / "subtasks" / "child"
        (child / "SUMMARY.md").write_text(VALID_SUMMARY, encoding="utf-8")
        self.run_state("update", str(self.workspace), "rec-parent/subtasks/child", "--status", "done")
        for ref, status in (("close", "active"), ("verify", "active"), ("intent", "active"), ("design", "active"), ("decompose", "blocked")):
            with self.subTest(ref=ref, status=status):
                self.run_state("update", str(self.workspace), "rec-parent", "--status", status, "--current-ref", ref)
                res = self.run_state("reconcile", str(self.workspace), "rec-parent")
                self.assertEqual(res.returncode, 0, res.stdout)
                self.assertIsNone(json.loads(res.stdout)["recommended_ref"])

        # execute 态下已知 stale 批准或 pending PLAN 必须判错并回路由
        live = self.ready_root("stale-exec")
        (live / "design").mkdir()
        (live / "design" / "arch.md").write_text("# arch\n", encoding="utf-8")
        self.write_stamped_approval("stale-exec", "- 结论：已批准\n")
        self.assertEqual(self.execute("stale-exec").returncode, 0)
        (live / "reviews" / "APPROVED.md").write_text("- 结论：stale\n", encoding="utf-8")
        rec = self.run_state("reconcile", str(self.workspace), "stale-exec")
        self.assertEqual(rec.returncode, 1)
        payload = json.loads(rec.stdout)
        self.assertEqual(payload["recommended_ref"], "approve")
        # 软预算告警不阻断 ok
        self.write_stamped_approval("stale-exec", "- 结论：已批准\n")
        (live / "context" / "current.md").write_text(
            "# 当前事实\n\n## 意图\n- 确认状态：confirmed\n" + ("x" * 9000) + "\n",
            encoding="utf-8",
        )
        rec_warn = self.run_state("reconcile", str(self.workspace), "stale-exec")
        self.assertEqual(rec_warn.returncode, 0, rec_warn.stdout)
        self.assertTrue(any("软预算" in w for w in json.loads(rec_warn.stdout)["warnings"]))

    def test_approval_fingerprint_scope_stamp_and_reconcile_rules(self) -> None:
        # 1) design + ROADMAP 任务：改 design 或 ROADMAP 立即失配；改 PLAN 步骤/基线/勾选不影响指纹
        root = self.ready_root("fp-design")
        (root / "design").mkdir()
        (root / "design" / "arch.md").write_text("# arch v1\n", encoding="utf-8")
        (root / "ROADMAP.md").write_text("| 项 | 子判据 |\n|---|---|\n| a | ok |\n", encoding="utf-8")
        (root / "reviews").mkdir()
        (root / "reviews" / "APPROVED.md").write_text("- 结论：驳回\n", encoding="utf-8")
        # 驳回文件禁止 --stamp
        self.assertEqual(self.run_state("approval-digest", str(self.workspace), "fp-design", "--stamp").returncode, 1)
        (root / "reviews" / "APPROVED.md").write_text("- 结论：已批准\n", encoding="utf-8")
        self.assert_blocked(self.execute("fp-design"), "approval-unstamped", "--stamp")
        stamped = self.run_state("approval-digest", str(self.workspace), "fp-design", "--stamp")
        self.assertEqual(stamped.returncode, 0, stamped.stdout)
        self.assertTrue(json.loads(stamped.stdout)["stamped"])
        self.assertEqual(self.execute("fp-design").returncode, 0)
        # 在 execute 态修改 design/arch.md → reconcile 必须判错并回 approve
        (root / "design" / "arch.md").write_text("# arch v2 (unapproved)\n", encoding="utf-8")
        rec_mismatch = self.run_state("reconcile", str(self.workspace), "fp-design")
        self.assertEqual(rec_mismatch.returncode, 1)
        self.assertEqual(json.loads(rec_mismatch.stdout)["recommended_ref"], "approve")
        # 存量在途 execute 缺指纹仅报 approval-unstamped warning，不阻断恢复
        (root / "reviews" / "APPROVED.md").write_text("- 结论：已批准\n", encoding="utf-8")
        rec_unstamped = self.run_state("reconcile", str(self.workspace), "fp-design")
        self.assertEqual(rec_unstamped.returncode, 0, rec_unstamped.stdout)
        self.assertTrue(any("approval-unstamped" in w for w in json.loads(rec_unstamped.stdout)["warnings"]))

        # 2) 无 design 高后果任务：改 PLAN 步骤/勾选/OpenSpec 指针不破指纹；改「出错后果」或「验收对照」必失配
        hc = self.ready_root("fp-plan")
        plan = hc / "PLAN.md"
        plan.write_text(
            plan.read_text(encoding="utf-8").replace("低，git 还原即可", "高：批量改账")
            + "\n## 当前步骤\n- [ ] 步骤一\n",
            encoding="utf-8",
        )
        self.write_stamped_approval("fp-plan", "- 结论：已批准\n")
        # 模拟 OpenSpec handoff 把步骤改为 driver 指针 + 勾选 + 更新基线
        plan.write_text(
            plan.read_text(encoding="utf-8")
            .replace("- [ ] 步骤一", "- [x] 指向 fp-plan-driver")
            .replace("app@1a2b3c4", "app@9999999"),
            encoding="utf-8",
        )
        self.assertEqual(self.execute("fp-plan").returncode, 0)
        self.run_state("update", str(self.workspace), "fp-plan", "--current-ref", "plan")
        # 改「出错后果」→ 指纹失配阻断
        plan.write_text(plan.read_text(encoding="utf-8").replace("高：批量改账", "高：跨境结算批量改账"), encoding="utf-8")
        self.assert_blocked(self.execute("fp-plan"), "批准指纹失配")

    def test_unproven_and_carried_reason_precision(self) -> None:
        root = self.ready_root("precision")
        plan = root / "PLAN.md"
        base = plan.read_text(encoding="utf-8")
        # 防误杀：已证描述里含「假设」「估计」应放行
        for ok_prem in ("原假设已由实验推翻，见 evidence/exp.txt", "估计值字段由接口返回，见 curl 输出"):
            plan.write_text(base.replace("无，只改本仓内部函数", ok_prem), encoding="utf-8")
            self.assertEqual(self.execute("precision").returncode, 0, ok_prem)
            self.run_state("update", str(self.workspace), "precision", "--current-ref", "plan")
        for bad_prem in ("仅假设上游会重试", "接口幂等暂未确认", "timeout assumed", "schema TBD"):
            plan.write_text(base.replace("无，只改本仓内部函数", bad_prem), encoding="utf-8")
            self.assert_blocked(self.execute("precision"), "关键前提")

        plan.write_text(base, encoding="utf-8")
        (root / "context" / "current.md").write_text(
            "# 当前事实\n\n## 意图\n- 确认状态：confirmed\n\n## 未决问题\n- U-1：图标配色\n",
            encoding="utf-8",
        )
        for bad_reason in ("U-1：ok", "U-1：后续", "U-1：这没有问题", "U-1：TBD"):
            plan.write_text(base.replace("带入未决：无", f"带入未决：{bad_reason}"), encoding="utf-8")
            self.assert_blocked(self.execute("precision"), "U-1")
        for ok_reason in ("U-1：UI only", "U-1：文案可后补"):
            plan.write_text(base.replace("带入未决：无", f"带入未决：{ok_reason}"), encoding="utf-8")
            self.assertEqual(self.execute("precision").returncode, 0, ok_reason)
            self.run_state("update", str(self.workspace), "precision", "--current-ref", "plan")

    def test_cr_hardening_stamp_parent_approval_and_summary_ratio(self) -> None:
        # 1) P0: approval-digest --stamp 拒绝覆盖已有失配指纹，仅允许首次补印或幂等无变更
        root = self.ready_root("stamp-guard")
        (root / "design").mkdir()
        (root / "design" / "arch.md").write_text("# v1\n", encoding="utf-8")
        (root / "reviews").mkdir()
        (root / "reviews" / "APPROVED.md").write_text("- 结论：已批准\n", encoding="utf-8")
        first = self.run_state("approval-digest", str(self.workspace), "stamp-guard", "--stamp")
        self.assertEqual(first.returncode, 0, first.stdout)
        self.assertTrue(json.loads(first.stdout)["stamped"])
        # 同指纹再次 --stamp 为幂等无变更
        idem = self.run_state("approval-digest", str(self.workspace), "stamp-guard", "--stamp")
        self.assertEqual(idem.returncode, 0, idem.stdout)
        self.assertFalse(json.loads(idem.stdout)["stamped"])
        # 修改 design 后已有旧指纹 → --stamp 必须拒绝覆盖
        (root / "design" / "arch.md").write_text("# v2 tampered\n", encoding="utf-8")
        overwrite = self.run_state("approval-digest", str(self.workspace), "stamp-guard", "--stamp")
        self.assertEqual(overwrite.returncode, 1)
        self.assertIn("失配指纹", overwrite.stdout)
        self.assert_blocked(self.execute("stamp-guard"), "批准指纹失配")

        # 2) P1: 根任务伪造 parent 不得借用其他任务批准；非法 parent ID 也阻断
        blessed = self.ready_root("blessed-parent")
        self.write_stamped_approval("blessed-parent", "- 结论：已批准\n")
        forged = self.ready_root("forged-root")
        (forged / "design").mkdir()
        (forged / "design" / "d.md").write_text("# risky\n", encoding="utf-8")
        tmd = forged / "TASK.md"
        tmd.write_text(tmd.read_text(encoding="utf-8").replace("parent: null", "parent: blessed-parent"), encoding="utf-8")
        self.assert_blocked(self.execute("forged-root"), "parent")
        rec_forged = self.run_state("reconcile", str(self.workspace), "forged-root")
        self.assertEqual(rec_forged.returncode, 1)
        self.assertIn("parent", rec_forged.stdout)
        tmd.write_text(tmd.read_text(encoding="utf-8").replace("parent: blessed-parent", "parent: ../escape"), encoding="utf-8")
        self.assert_blocked(self.execute("forged-root"), "parent")

        # 3) P1: approval_granted 拦阻附加条件/前置条件、实际结论驳回与独立驳回行，不误杀备注与范围
        ap = self.ready_root("ap-edge")
        (ap / "design").mkdir()
        (ap / "design" / "d.md").write_text("# d\n", encoding="utf-8")
        for bad_ap in (
            "- 结论：已批准\n实际结论：驳回，暂缓执行\n",
            "- 结论：已批准\n最终决定：暂缓\n",
            "- 结论：已批准\n驳回，暂缓执行\n",
            "- 结论：已批准（附加条件：联调通过后生效）\n",
            "- 结论：已批准（前置条件：先迁移）\n",
            "- 结论：已批准（须压测后再放行）\n",
        ):
            (ap / "reviews").mkdir(exist_ok=True)
            (ap / "reviews" / "APPROVED.md").write_text(bad_ap, encoding="utf-8")
            self.assert_blocked(self.execute("ap-edge"), "APPROVED.md")
        for ok_ap in (
            "- 结论：已批准\n- 备注：备选方案 B 驳回\n- 范围：修复 token 过期失效\n",
            "- 结论：已批准（2026-12-23 用户确认）\n- 评审意见：无未通过项\n",
        ):
            self.write_stamped_approval("ap-edge", ok_ap)
            self.assertEqual(self.execute("ap-edge").returncode, 0, ok_ap)
            self.run_state("update", str(self.workspace), "ap-edge", "--current-ref", "plan")

        # 4) P1: SUMMARY_OUTCOME 拒 0/10、1/10、9/10 通过、0/0，放行 10/10 与日期 2026/12/23
        sr = self.ready_root("sum-ratio")
        for bad_sum in (
            "# 总结\n\n## 结果与验证\n- 运行 pytest：0/10\n",
            "# 总结\n\n## 结果与验证\n- 运行 pytest：1/10\n",
            "# 总结\n\n## 结果与验证\n- 运行 pytest：9/10 通过\n",
            "# 总结\n\n## 结果与验证\n- 运行 pytest：0/0 通过\n",
        ):
            (sr / "SUMMARY.md").write_text(bad_sum, encoding="utf-8")
            done_bad = self.run_state("update", str(self.workspace), "sum-ratio", "--status", "done")
            self.assertEqual(done_bad.returncode, 1, bad_sum)
        for ok_sum in (
            "# 总结\n\n## 结果与验证\n- 运行 pytest：10/10\n",
            "# 总结\n\n## 结果与验证\n- 2026/12/23 运行 pytest 通过（220/220）\n",
        ):
            (sr / "SUMMARY.md").write_text(ok_sum, encoding="utf-8")
            done_ok = self.run_state("update", str(self.workspace), "sum-ratio", "--status", "done")
            self.assertEqual(done_ok.returncode, 0, ok_sum + done_ok.stdout)
            self.run_state("update", str(self.workspace), "sum-ratio", "--status", "active", "--current-ref", "plan")


if __name__ == "__main__":
    unittest.main()
