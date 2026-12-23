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

    def test_docs_point_external_backends_to_the_snapshot_gate(self) -> None:
        ledger = (ROOT / "skills/taskrail/references/ledger.md").read_text(encoding="utf-8")
        section = ledger.split("## 外部存储后端", 1)[1].split("\n## ", 1)[0]
        for needle in ("task_state.py update <snapshot>", "check_handoff.py <snapshot>", "后端状态保持不变", "后端是唯一状态源"):
            self.assertIn(needle, section)
        for rel in ("skills/taskrail/SKILL.md", "skills/taskflow/SKILL.md", "skills/taskrail/references/handoff.md"):
            self.assertIn("「外部存储后端」", (ROOT / rel).read_text(encoding="utf-8"), rel)


if __name__ == "__main__":
    unittest.main()
