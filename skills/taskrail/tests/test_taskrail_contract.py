"""taskrail 核心契约：动态 references、正交维度、热状态和完成门。"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "references"


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class ContractTest(unittest.TestCase):
    def test_skill_identity_and_size(self) -> None:
        raw = (ROOT / "SKILL.md").read_bytes()
        self.assertLessEqual(len(raw), 8192)
        text = raw.decode("utf-8")
        self.assertRegex(text, r"(?m)^id: taskrail$")
        self.assertRegex(text, r"(?m)^name: taskrail$")

    def test_entry_triage_precedes_task_binding(self) -> None:
        skill = read("SKILL.md")
        self.assertLess(skill.index("## 入口分诊"), skill.index("## 输入"))
        self.assertLess(skill.index("## 入口分诊"), skill.index("## 绑定与恢复"))
        for text in (
            "持久任务轨道", "跨会话任务台账", "评审、解释或修改 taskrail 自身",
            "agent-docs", "skill-upgrader", "普通问答、只读分析或一次性改动",
            "只有第二项绑定或恢复 TASK", "不写 TASK / INDEX，不建 worktree",
        ):
            self.assertIn(text, skill)

    def test_resume_requires_existing_binding_or_explicit_command(self) -> None:
        ledger = read("references", "ledger.md")
        self.assertIn("当前会话已绑定任务时", ledger)
        self.assertIn("用户只说“继续”就恢复该绑定", ledger)
        self.assertIn("未绑定会话只有显式 `taskrail resume [task-id]` 才恢复", ledger)
        self.assertIn("省略 task-id 时取最近更新任务", ledger)

    def test_references_exist_and_old_pipeline_is_removed(self) -> None:
        for name in (
            "contract.md", "router.md", "plan.md", "explore.md",
            "diagnose.md", "grill.md", "design.md", "approve.md", "decompose.md",
            "review.md", "verify.md", "close.md", "done.md", "intent.md", "handoff.md",
            "ledger.md", "templates.md", "user-report.md",
            "confirm-protocol.md", "ui-delivery.md", "quality-appendix.md",
        ):
            self.assertTrue((REF / name).is_file(), name)
        for merged_or_removed in (
            "phase-wizard.md", "large-scope.md", "ref-contract.md",
            "ledger-concurrency.md", "external-precedent.md",
            "archive-reopen.md", "design-detail.md",
        ):
            self.assertFalse((REF / merged_or_removed).exists(), merged_or_removed)

    def test_dynamic_state_and_no_tier(self) -> None:
        contract = read("references", "contract.md")
        self.assertIn("current_ref: intent | plan | explore | diagnose", contract)
        self.assertIn("confirm_mode: human | goal", contract)
        self.assertIn("execution: direct | openspec | null", contract)
        self.assertIn("enter / continue / skip / reopen", contract)
        self.assertNotIn("tier:", contract)
        self.assertNotIn("status: ongoing", contract)

    def test_dimensions_are_orthogonal(self) -> None:
        contract = read("references", "contract.md")
        self.assertIn("分别判断", contract)
        self.assertIn("direct / OpenSpec", contract)
        self.assertIn("不拆 / 切片 / 子任务", contract)
        skill = read("SKILL.md")
        self.assertIn("只改变确认方式，不改变路由", skill)

    def test_handoff_is_openspec_only(self) -> None:
        contract = read("references", "contract.md")
        handoff = read("references", "handoff.md")
        skill = read("SKILL.md")
        self.assertIn("只有 OpenSpec 路径", contract)
        self.assertIn("direct 路径不建 driver", contract)
        self.assertIn("check_handoff.py", handoff)
        self.assertIn("check_handoff.py", skill)
        self.assertIn("not-required", contract)

    def test_user_report_and_intent_boundary(self) -> None:
        report = read("references", "user-report.md")
        intent = read("references", "intent.md")
        self.assertIn("唯一出处", report)
        self.assertIn("说决定，不提问", report)
        self.assertIn("真阻塞才停", report)
        self.assertIn("注意任务边界", intent)

    def test_done_is_single_source(self) -> None:
        done = read("references", "done.md")
        self.assertIn("唯一真源", done)
        self.assertIn("driver 归档、checkbox 全勾、目录已归档都不能代替", done)
        self.assertIn("## 观感验收", done)
        self.assertIn("pretty-ui/references/direction.md", done)
        self.assertIn("SUMMARY.md", done)

    def test_context_budget_and_lazy_loading(self) -> None:
        contract = read("references", "contract.md")
        router = read("references", "router.md")
        self.assertIn("6 KB", contract)
        self.assertIn("8 KB", contract)
        self.assertIn("不默认加载", contract)
        self.assertIn("每次只加载选中的 reference", router)
        self.assertIn("不把兄弟子任务、历史和原始日志带入", router)

    def test_review_findings_prefix_avoids_fog_collision(self) -> None:
        review = read("references", "review.md")
        self.assertIn("`RF-n`", review)
        self.assertNotIn("`F-n`", review)

    def test_review_forbids_author_unilateral_closure(self) -> None:
        review = read("references", "review.md")
        self.assertIn("fixed-pending-recheck", review)
        self.assertIn("不得由作者单方面宣称已彻底闭合", review)

    def test_hub_soft_links_in_on_demand_references(self) -> None:
        review = read("references", "review.md")
        self.assertIn("role-review", review)
        self.assertIn("way2cr", review)
        self.assertIn("agent-roster", review)
        self.assertIn("agent-roster", read("references", "confirm-protocol.md"))
        self.assertIn("project-patterns", read("references", "design.md"))
        close = read("references", "close.md")
        self.assertIn("project-patterns", close)
        self.assertIn("session-wrap", close)

    def test_review_is_explicit_only_and_never_auto_triggers_way2cr(self) -> None:
        router = read("references", "router.md")
        review = read("references", "review.md")
        close = read("references", "close.md")
        self.assertIn("用户 / 方案明确要求独立评审", router)
        self.assertIn("不自动触发 code review 或 `way2cr`", router)
        self.assertNotIn("复杂 diff", router)
        self.assertIn("默认跳过", review)
        self.assertIn("纯 Git diff / MR / PR 自动化代码审查不纳入本环节", review)
        self.assertIn("提示用户另行调用 `way2cr`", review)
        self.assertNotIn("复杂或高风险 diff", review)
        self.assertIn("可另行运行 `way2cr`", close)
        self.assertIn("不自动调用 `way2cr`", close)

    def test_no_deleted_compat_shells_in_skill(self) -> None:
        skill = read("SKILL.md")
        self.assertNotIn("decide", skill)
        self.assertNotIn("plan-review", skill)
        self.assertNotIn("gate-packs", skill)
        self.assertFalse((REF / "commands.md").exists())


    def test_local_markdown_links_exist(self) -> None:
        link = re.compile(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)")
        files = [
            path
            for skill in (ROOT, ROOT.parent / "taskflow")
            for path in [skill / "SKILL.md", *sorted((skill / "references").glob("*.md"))]
        ]
        missing = [
            f"{path}: {target}"
            for path in files
            for target in link.findall(path.read_text(encoding="utf-8"))
            if "://" not in target and not (path.parent / target).resolve().is_file()
        ]
        self.assertEqual([], missing)


if __name__ == "__main__":
    unittest.main()
