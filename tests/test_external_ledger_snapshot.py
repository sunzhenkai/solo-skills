"""外部存储后端导出的快照根，用 taskrail / taskflow 的同一套门禁判定能否进入 execute 与 done。"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASK_STATE = ROOT / "skills" / "taskrail" / "scripts" / "task_state.py"
CHECK_HANDOFF = ROOT / "skills" / "taskflow" / "scripts" / "check_handoff.py"

TASK_MD = """---
slug: demo
parent: null
status: active
current_ref: plan
confirm_mode: human
execution: openspec
driver: demo-driver
criterion: "接口返回 200"
---
# demo

## 交接
- 交付类别：服务
- 适用门包：无
- 批准：not-required: 局部改动，无契约变化
"""

PREFLIGHT = """## 开工前提
- 验收对照：接口返回 200 → 步骤 1，curl 实测
- 关键前提：无，只改本仓内部函数
- 基线：demo@1a2b3c4，不落后远端
- 出错后果：低，git 还原即可
"""


class ExternalLedgerSnapshotTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.snapshot = Path(tmp.name)
        self.task = self.snapshot / "tasks" / "ongoing" / "demo"
        (self.task / "context").mkdir(parents=True)
        (self.task / "TASK.md").write_text(TASK_MD, encoding="utf-8")
        (self.task / "context" / "current.md").write_text("## 意图\n- 确认状态：confirmed\n", encoding="utf-8")
        self.set_plan("pending")

    def set_plan(self, state: str) -> None:
        (self.task / "PLAN.md").write_text(f"{PREFLIGHT}\n## 实施确认\n- 状态：{state}\n", encoding="utf-8")

    def run_script(self, script: Path, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, check=False)

    def to_execute(self) -> subprocess.CompletedProcess:
        return self.run_script(TASK_STATE, "update", str(self.snapshot), "demo", "--current-ref", "execute")

    def test_pending_plan_blocks_execute(self) -> None:
        proc = self.to_execute()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("实施确认", proc.stdout)

    def test_confirmed_plan_passes_state_and_handoff_gates(self) -> None:
        self.set_plan("confirmed")
        proc = self.to_execute()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        proc = self.run_script(CHECK_HANDOFF, str(self.snapshot), "demo")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_done_needs_summary(self) -> None:
        proc = self.run_script(TASK_STATE, "update", str(self.snapshot), "demo", "--status", "done")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("SUMMARY.md", proc.stdout)

    def test_criterion_change_resets_approval_and_invalidates_summary_in_snapshot(self) -> None:
        self.set_plan("confirmed")
        (self.task / "reviews").mkdir()
        (self.task / "reviews" / "APPROVED.md").write_text("- 结论：已批准\n", encoding="utf-8")
        (self.task / "SUMMARY.md").write_text("# 总结\n\n## 结果与验证\n- 运行 `curl` 返回 200 通过。\n", encoding="utf-8")
        proc = self.run_script(TASK_STATE, "update", str(self.snapshot), "demo", "--criterion", '接口返回 "201"')
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        import json as _json
        payload = _json.loads(proc.stdout)
        self.assertEqual(payload["confirmations_reset"], ["context/current.md", "PLAN.md", "reviews/APPROVED.md"])
        self.assertIn("stale", (self.task / "reviews" / "APPROVED.md").read_text(encoding="utf-8"))
        self.assertIn("invalidated_verify_sha256:", (self.task / "TASK.md").read_text(encoding="utf-8"))
        # 批准失效后 check_handoff 在快照上也必须拦截（即使交接节有 not-required）
        ho = self.run_script(CHECK_HANDOFF, str(self.snapshot), "demo")
        self.assertNotEqual(ho.returncode, 0)

    def test_done_blocks_open_question_and_review_finding_in_snapshot(self) -> None:
        (self.task / "SUMMARY.md").write_text("# 总结\n\n## 结果与验证\n- 运行 `curl` 返回 200 通过。\n", encoding="utf-8")
        (self.task / "context" / "current.md").write_text(
            "## 意图\n- 确认状态：confirmed\n\n## 未决问题\n1. U-1：超时值\n",
            encoding="utf-8",
        )
        proc = self.run_script(TASK_STATE, "update", str(self.snapshot), "demo", "--status", "done")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("U-1", proc.stdout)
        (self.task / "context" / "current.md").write_text("## 意图\n- 确认状态：confirmed\n", encoding="utf-8")
        (self.task / "reviews").mkdir()
        (self.task / "reviews" / "audit.md").write_text(
            "## 处置记录\n| ID | 级别 | 摘要 | 状态 | 依据 |\n|---|---|---|---|---|\n"
            "| RF-1 | Blocker | 越界 | fixed-pending-recheck | commit 1 |\n",
            encoding="utf-8",
        )
        proc2 = self.run_script(TASK_STATE, "update", str(self.snapshot), "demo", "--status", "done")
        self.assertNotEqual(proc2.returncode, 0)
        self.assertIn("RF-1", proc2.stdout)

    def test_approval_fingerprint_is_order_independent_across_snapshots(self) -> None:
        self.set_plan("confirmed")
        (self.task / "design").mkdir()
        (self.task / "design" / "a.md").write_text("# A\n", encoding="utf-8")
        (self.task / "design" / "b.md").write_text("# B\n", encoding="utf-8")
        (self.task / "reviews").mkdir()
        (self.task / "reviews" / "APPROVED.md").write_text("- 结论：已批准\n", encoding="utf-8")
        self.assertNotEqual(self.to_execute().returncode, 0)
        stamped = self.run_script(TASK_STATE, "approval-digest", str(self.snapshot), "demo", "--stamp")
        self.assertEqual(stamped.returncode, 0, stamped.stdout + stamped.stderr)
        # 按相反文件写入顺序导出到另一个临时快照目录，验证零 mtime 依赖且双脚本通过
        with tempfile.TemporaryDirectory() as other:
            dst = Path(other) / "tasks" / "ongoing" / "demo"
            for rel in ("reviews/APPROVED.md", "design/b.md", "design/a.md", "PLAN.md", "context/current.md", "TASK.md"):
                target = dst / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text((self.task / rel).read_text(encoding="utf-8"), encoding="utf-8")
            ok_ts = self.run_script(TASK_STATE, "update", other, "demo", "--current-ref", "execute")
            self.assertEqual(ok_ts.returncode, 0, ok_ts.stdout + ok_ts.stderr)
            ok_ch = self.run_script(CHECK_HANDOFF, other, "demo")
            self.assertEqual(ok_ch.returncode, 0, ok_ch.stdout + ok_ch.stderr)
            # 改 design/a.md 后双脚本同时拦截
            (dst / "design" / "a.md").write_text("# A modified\n", encoding="utf-8")
            self.assertNotEqual(self.run_script(CHECK_HANDOFF, other, "demo").returncode, 0)
            self.assertNotEqual(self.run_script(TASK_STATE, "reconcile", other, "demo").returncode, 0)

    def test_docs_point_external_backends_to_the_snapshot_gate(self) -> None:
        ledger = (ROOT / "skills/taskrail/references/ledger.md").read_text(encoding="utf-8")
        section = ledger.split("## 外部存储后端", 1)[1].split("\n## ", 1)[0]
        for needle in ("task_state.py update <snapshot>", "check_handoff.py <snapshot>", "后端状态保持不变", "后端是唯一状态源", "修改非空 `criterion`"):
            self.assertIn(needle, section)
        for rel in ("skills/taskrail/SKILL.md", "skills/taskflow/SKILL.md", "skills/taskrail/references/handoff.md"):
            self.assertIn("「外部存储后端」", (ROOT / rel).read_text(encoding="utf-8"), rel)


if __name__ == "__main__":
    unittest.main()
