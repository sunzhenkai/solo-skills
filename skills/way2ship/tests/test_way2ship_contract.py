"""way2ship 文本契约：锁定严格手动入口、按任务性质实施、自动闭环到底与高风险硬闸。"""
from __future__ import annotations

import unittest
from pathlib import Path

SKILL = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")


class Way2ShipContractTest(unittest.TestCase):
    def test_manual_invocation_and_auto_closure_frontmatter(self) -> None:
        head = SKILL.split("---", 2)[1]
        self.assertIn("id: way2ship", head)
        self.assertIn("name: way2ship", head)
        self.assertIn("disable-model-invocation: true", head)
        self.assertIn("仅手动点名 /way2ship 使用", head)
        self.assertIn("way2fix", head)
        self.assertIn("自动完成提交、合入或提 MR、扫密钥推送与无风险清理", head)

    def test_triage_locks_manual_only_and_escalates_complex_work(self) -> None:
        self.assertIn("## 入口分诊", SKILL)
        self.assertIn("门 1 · 仅手动触发", SKILL)
        self.assertIn("/way2ship <任务或问题描述>", SKILL)
        self.assertIn("模型与其他 skill 均不代用户主动触发本入口", SKILL)
        self.assertIn("升级到 `taskrail`", SKILL)
        self.assertIn("停在只读分析", SKILL)

    def test_stage_one_routes_by_task_nature_and_skips_second_confirm(self) -> None:
        self.assertIn("按 `way2fix` 闭环推进", SKILL)
        self.assertIn("明确的任务改动", SKILL)
        self.assertIn("跳过「拟执行闭环」确认停顿", SKILL)
        self.assertIn("原始场景或生效检查通过并留有命令或观测证据", SKILL)

    def test_stage_two_auto_closes_normal_path_and_keeps_high_risk_gates(self) -> None:
        self.assertIn("按 `session-wrap` 做只读现场核对", SKILL)
        self.assertIn("常规闭环（直接自动执行，不等二次拍板）", SKILL)
        self.assertIn("跳过 `session-wrap` 第一轮只读等待与 `commit-push` 默认分支推送前二次确认", SKILL)
        self.assertIn("高风险硬闸（仅命中以下项时停下确认，常规闭环直接跑完）", SKILL)
        self.assertIn("未获点名的线上/共享环境发布与数据变更", SKILL)
        self.assertIn("安全与冲突拦截", SKILL)
        self.assertIn("路径重叠", SKILL)
        self.assertIn("有风险清理", SKILL)
        self.assertNotIn("浓缩为一次选择", SKILL)
        self.assertNotIn("浓缩为一次确认", SKILL)

    def test_stage_three_runs_end_to_end_and_auto_cleans_safe_artifacts(self) -> None:
        self.assertIn("未命中高风险硬闸时连续自动执行到底", SKILL)
        self.assertIn("读取并遵守 `commit-push`", SKILL)
        self.assertIn("grepom push", SKILL)
        self.assertIn("repo-manager", SKILL)
        self.assertIn("停在异步等待点", SKILL)
        self.assertIn("已由本次 `/way2ship` 明确点名目标", SKILL)
        self.assertIn("直接安全删除已合入的干净临时分支/worktree", SKILL)
        self.assertIn("存在脏改动或未知文件时原样保留", SKILL)
        self.assertIn("cleanup_worktree.py", SKILL)
        self.assertIn("git worktree prune", SKILL)
        self.assertIn("任一步骤失败、被门禁拦截或遇到冲突时立即停下", SKILL)

    def test_delivery_report_states_terminal_state_concisely(self) -> None:
        self.assertIn("## 交付汇报", SKILL)
        for state in ("彻底收工", "剩外部 MR 等待", "代码已闭环，待确认发布", "停在某一步"):
            self.assertIn(state, SKILL)

    def test_anti_stall_guards_and_edge_case_triage(self) -> None:
        for expected in (
            "超出用户明确目标范围",
            "验证未全绿前不提前加载收尾/提交 skill",
            "目标默认分支合入前已领先远端含非本轮既有提交",
            "本轮命令生成的临时副产物",
            "硬闸提问防空壳",
            "同轮发出",
            "相对仓库根的短路径",
        ):
            self.assertIn(expected, SKILL)


if __name__ == "__main__":
    unittest.main()
