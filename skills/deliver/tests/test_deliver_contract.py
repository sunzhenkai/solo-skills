"""deliver 文本契约：锁定手动入口、按任务性质实施、动态闭环单次确认与自动无风险清理。"""
from __future__ import annotations

import unittest
from pathlib import Path

SKILL = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")


class DeliverContractTest(unittest.TestCase):
    def test_manual_invocation_and_general_closure_frontmatter(self) -> None:
        head = SKILL.split("---", 2)[1]
        self.assertIn("id: deliver", head)
        self.assertIn("name: deliver", head)
        self.assertIn("disable-model-invocation: true", head)
        self.assertIn("way-to-fix", head)
        self.assertIn("session-wrap", head)

    def test_triage_covers_general_tasks_and_escalates_complex_work(self) -> None:
        self.assertIn("## 入口分诊", SKILL)
        self.assertIn("/deliver <任务或问题描述>", SKILL)
        self.assertIn("修 bug、做改动、调配置、移动/整理文件等", SKILL)
        self.assertIn("升级到 `taskrail`", SKILL)
        self.assertIn("停在只读分析", SKILL)

    def test_stage_one_routes_by_task_nature_and_hands_off_automatically(self) -> None:
        self.assertIn("按 `way-to-fix` 闭环推进", SKILL)
        self.assertIn("明确的任务改动", SKILL)
        self.assertIn("验证通过后无缝进入第 2 步", SKILL)
        self.assertIn("原始场景或生效检查通过并留有命令或观测证据", SKILL)

    def test_stage_two_assembles_closure_dynamically_into_single_choice(self) -> None:
        self.assertIn("按 `session-wrap` 做只读现场核对", SKILL)
        self.assertIn("动态组装本轮闭环链路，未命中的环节直接省略", SKILL)
        self.assertIn("浓缩为一次选择", SKILL)
        self.assertIn("一次闭环（推荐）", SKILL)
        self.assertIn("分步推进（按需提供）", SKILL)
        self.assertIn("暂留本地", SKILL)
        self.assertIn("无需多余拍板", SKILL)
        self.assertIn("高风险拆题例外", SKILL)
        self.assertIn("生产数据变更/迁移", SKILL)

    def test_stage_three_routes_matched_steps_and_auto_cleans_safe_artifacts(self) -> None:
        self.assertIn("读取并遵守 `commit-push`", SKILL)
        self.assertIn("grepom push", SKILL)
        self.assertIn("repo-manager", SKILL)
        self.assertIn("停在异步等待点", SKILL)
        self.assertIn("完成生效验证并记录回滚指向", SKILL)
        self.assertIn("无需再次询问", SKILL)
        self.assertIn("存在脏改动或未知文件时原样保留", SKILL)
        self.assertIn("任一步骤失败、被门禁拦截或遇到冲突时立即停下", SKILL)

    def test_delivery_report_states_terminal_state_concisely(self) -> None:
        self.assertIn("## 交付汇报", SKILL)
        for state in ("彻底收工", "剩外部 MR 等待", "停在某一步"):
            self.assertIn(state, SKILL)


if __name__ == "__main__":
    unittest.main()
