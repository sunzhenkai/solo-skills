"""way2better 文本契约：锁定五类场景、四维摩擦诊断、L1-L6 杠杆阶梯与路由落地。"""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")
DIAG = (ROOT / "references" / "friction-diagnosis.md").read_text(encoding="utf-8")
ROUTE = (ROOT / "references" / "leverage-and-routing.md").read_text(encoding="utf-8")


class Way2BetterContractTest(unittest.TestCase):
    def test_model_invocation_frontmatter_and_triggers(self) -> None:
        head = SKILL.split("---", 2)[1]
        self.assertIn("id: way2better", head)
        self.assertIn("name: way2better", head)
        self.assertIn("description: 复利改进引擎", head)
        for trigger in ("复盘提效", "避免再踩坑", "优化研发或 agent 协作流程", "way2better"):
            self.assertIn(trigger, head)
        self.assertNotIn("disable-model-invocation: true", head)

    def test_boundaries_cover_adjacent_skills_and_readonly_default(self) -> None:
        self.assertIn("## 定位与相邻 Skill 边界", SKILL)
        for partner in (
            "session-wrap",
            "way2fix",
            "trouble-grill",
            "agent-docs",
            "skill-upgrader",
            "project-patterns",
            "project-atlas",
            "way2ship",
            "taskrail",
            "anti-lazy",
        ):
            self.assertIn(partner, SKILL)
        self.assertIn("既有知识库", SKILL)
        self.assertIn("既有知识库", ROUTE)
        for doc in (SKILL, DIAG, ROUTE):
            self.assertNotIn("wiki-data", doc)
        self.assertIn("默认只读起手，止步于方案与拍板", SKILL)
        self.assertIn("仅用户显式点名 `/way2ship` 时才走其自动闭环", SKILL)
        self.assertIn("仅用户显式点名时走 `/way2ship`", SKILL)
        self.assertIn("仅用户显式点名时走 `/way2ship`", ROUTE)

    def test_entry_triage_covers_five_scenarios(self) -> None:
        self.assertIn("## 入口场景分流", SKILL)
        for scenario in (
            "A. 单次高代价事后复盘",
            "B. 跨次高频痛点提效",
            "C. 仓库/研发链路主动体检",
            "D. 排障修复后防再犯深化",
            "E. Agent 协作自身优化",
        ):
            self.assertIn(scenario, SKILL)

    def test_five_step_loop_covers_four_dimensions_and_six_leverage_tiers(self) -> None:
        self.assertIn("## 五步闭环", SKILL)
        for dim in ("更快", "更少踩坑", "更少返工", "更低负担"):
            self.assertIn(dim, SKILL)
        for tier in (
            "L1 消除与简化",
            "L2 机械防呆与自动化",
            "L3 流程与能力固化",
            "L4 仓库常驻指令",
            "L5 按需知识与坑库",
            "L6 克制门（暂不固化）",
        ):
            self.assertIn(tier, SKILL)
            self.assertIn(tier, ROUTE)
        self.assertIn("再升级阈值", SKILL)
        self.assertIn("skill-upgrader", SKILL)
        self.assertIn("下次可观察的验效标准", SKILL)

    def test_references_are_linked_one_hop_and_complete(self) -> None:
        self.assertIn("[references/friction-diagnosis.md](references/friction-diagnosis.md)", SKILL)
        self.assertIn("[references/leverage-and-routing.md](references/leverage-and-routing.md)", SKILL)
        self.assertIn("空泛建议转换对照", DIAG)
        self.assertIn("下游落地路由与无装降级表", ROUTE)
        self.assertIn("下次可观察验效标准", ROUTE)

    def test_existing_skill_routing_pairs_agent_docs_with_skill_upgrader(self) -> None:
        self.assertIn("以 `agent-docs` 指导与审阅正文，经 `skill-upgrader` 走", SKILL)
        self.assertIn("`agent-docs`（内容指导与审阅）+ `skill-upgrader`（审计流程）", ROUTE)

    def test_l6_guards_reusable_first_run_workflow_fallback_to_l5(self) -> None:
        self.assertIn("未达 L3 门槛时的保底落点", ROUTE)
        self.assertIn("因未满 L3 证据直接丢进 L6 而未回落 L5", ROUTE)


if __name__ == "__main__":
    unittest.main()
