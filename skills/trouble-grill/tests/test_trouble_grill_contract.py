"""trouble-grill：既有知识库可选归档与独立落盘契约。"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")
PERSIST = (ROOT / "references" / "persistence.md").read_text(encoding="utf-8")
CORPUS = SKILL + "\n" + PERSIST


class WikiDataHandoffContract(unittest.TestCase):
    def test_archive_is_explicit_and_preserves_evidence(self) -> None:
        self.assertIn("](references/persistence.md)", SKILL)
        self.assertLessEqual(len(SKILL.encode("utf-8")), 6800)
        self.assertIn("用户明确要求把排查结果沉淀到知识库时", PERSIST)
        self.assertIn("交既有知识库归档", PERSIST)
        for field in ("锚点", "证据等级", "用户输入", "dead-end", "验证盲区", "回退条件"):
            self.assertIn(field, CORPUS)
        self.assertIn("只有 `confirmed` 可作为根因归档", PERSIST)

    def test_default_persistence_remains_independent(self) -> None:
        self.assertIn("未提出归档或无既有知识库时", PERSIST)
        self.assertIn("仍按上述位置落盘，排查流程不变", PERSIST)

    def test_taskrail_persistence_follows_ledger_contract(self) -> None:
        self.assertIn("`evidence/diagnose.md` 追加每轮记录", PERSIST)
        self.assertIn("tasks/ongoing/<parent>/subtasks/<child>/", PERSIST)
        self.assertIn("写入 `context/current.md` 的结论表", PERSIST)
        self.assertIn("`TASK.md` 只保留热状态，由 taskrail 维护", PERSIST)
        self.assertIn("本 skill 是 diagnose 环节的排查方法", SKILL)

    def test_anchor_triggers_symptom_lookup_of_known_pitfalls(self) -> None:
        self.assertIn("锚点立好后先查已有的坑：用现象词", SKILL)
        self.assertIn("检索既有知识库或经验库", SKILL)
        self.assertNotIn("wiki-data", SKILL)
        self.assertIn("把它的「最短判别」作为第一个验证动作", SKILL)
        self.assertIn("旧根因在本次验证前按 `guess` 上板", SKILL)
        self.assertIn("未命中就说明已查过", SKILL)

    def test_detour_handoff_to_review_and_knowledge(self) -> None:
        self.assertIn("way2better", PERSIST)
        self.assertIn("知识/记忆收尾流程", PERSIST)
        self.assertIn("`session-wrap` 只负责把事做完", PERSIST)

    def test_description_states_positive_trigger(self) -> None:
        head = SKILL.split("---", 2)[1]
        self.assertIn("多轮或易发散的排查", head)
        self.assertNotIn("不走本流程", head)



class CoreGrillGatesContract(unittest.TestCase):
    def test_four_gates_and_evidence_levels_present(self) -> None:
        for marker in ("Gate 1", "Gate 2", "Gate 3", "Gate 4", "fact", "strong", "weak", "guess"):
            self.assertIn(marker, SKILL)

    def test_gate3_readonly_safety_and_mcp_confirm(self) -> None:
        self.assertIn("排查默认只读", SKILL)
        self.assertIn("隔离可逆环境做干预反事实", SKILL)
        self.assertIn("只读或不可干预生产环境", SKILL)
        self.assertIn("同步到外部持久记忆工具（如 MCP 记忆服务）前须经用户要求或明确确认", PERSIST)


if __name__ == "__main__":
    unittest.main()
