"""skill-upgrader 三模式契约（update / self-upgrade / evolve，读 SKILL.md + references 全文）。"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")
CORPUS = "\n".join(
    [SKILL] + [p.read_text(encoding="utf-8") for p in sorted((ROOT / "references").rglob("*.md"))]
)


class ModeGateContract(unittest.TestCase):
    def test_three_modes_in_gate(self) -> None:
        gate = SKILL.split("## 模式门禁（强制）", 1)[1].split("\n## ", 1)[0]
        for mode in ("`update`", "`self-upgrade`", "`evolve`"):
            self.assertIn(mode, gate)

    def test_description_keeps_old_trigger(self) -> None:
        head = SKILL.split("---", 2)[1]
        self.assertIn("skill-evolver", head)
        self.assertIn("evolve", head)

    def test_evolve_reference_loaded_from_skill(self) -> None:
        self.assertIn("references/evolve.md", SKILL)
        self.assertTrue((ROOT / "references" / "evolve.md").is_file())

    def test_creation_routes_to_agent_docs(self) -> None:
        self.assertIn("交给 `agent-docs` 的 `skill` 路径", SKILL)
        self.assertIn("| `agent-docs` | 提示词与文档内容的指导者与审阅者", SKILL)

    def test_content_guidance_and_review_route_to_agent_docs(self) -> None:
        workflow = (ROOT / "references" / "workflow.md").read_text(encoding="utf-8")
        evolve = (ROOT / "references" / "evolve.md").read_text(encoding="utf-8")
        self.assertIn("对照 `agent-docs` 的「选择信息落点」与「起草与剪枝」准则", workflow)
        self.assertIn("按 `agent-docs` 的 `references/review.md` 维度自审", workflow)
        self.assertIn("对照 `agent-docs` 的信息落点与起草剪枝准则", evolve)

    def test_cross_skill_issue_gets_one_patch_per_skill(self) -> None:
        self.assertIn("每个目标 Skill 各建一份 patch 目录", SKILL)
        self.assertIn("互相注明配套 patch", SKILL)


class EvolveContract(unittest.TestCase):
    def test_evolve_writes_evolutions_and_needs_eval_decision(self) -> None:
        evolve = (ROOT / "references" / "evolve.md").read_text(encoding="utf-8")
        self.assertIn("evolutions/", evolve)
        self.assertIn("eval.md", evolve)
        self.assertIn("decision.md", evolve)

    def test_candidate_body_is_not_named_skill_md(self) -> None:
        evolve = (ROOT / "references" / "evolve.md").read_text(encoding="utf-8")
        self.assertIn("SKILL.md.candidate  # 候选正文", evolve)
        self.assertNotIn("  SKILL.md          # 候选正文", evolve)
        self.assertIn("用候选 `SKILL.md.candidate` 覆盖生产稿", evolve)

    def test_repeated_evidence_precedes_benefits(self) -> None:
        evolve = (ROOT / "references" / "evolve.md").read_text(encoding="utf-8")
        criteria = evolve.split("## 2. 判断是否值得进化")[1].split("## 3.")[0]
        self.assertIn("至少两次独立的真实执行支持同一稳定模式", criteria)
        self.assertIn("满足此前提后", criteria)
        self.assertIn("no-evolve", criteria)

    def test_no_auto_evolution(self) -> None:
        self.assertIn("禁止自动进化", CORPUS)
        self.assertIn("禁止单次失败直接改 `SKILL.md`", CORPUS)


class UpdateContract(unittest.TestCase):
    def test_update_uses_patches_and_apply_check(self) -> None:
        self.assertIn("patches/", SKILL)
        self.assertIn("git apply --check", CORPUS)

    def test_draft_checks_before_patch_and_forward_check_before_apply(self) -> None:
        workflow = (ROOT / "references" / "workflow.md").read_text(encoding="utf-8")
        steps = (
            "git worktree add --detach", "git add -N", "跑目标 Skill 自带测试",
            "宿主仓声明的门禁", 'git -C "<draft>" diff', "git apply --check --recount",
            "完成对应风险确认", "git apply --recount", "复跑第 4 步",
        )
        positions = [workflow.index(step) for step in steps]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("回第 4 步修草稿并重测", workflow)
        protocol = (ROOT / "references" / "patch-protocol.md").read_text(encoding="utf-8")
        self.assertIn("草稿测试或正向校验失败时仍为 `proposed`", protocol)
        self.assertIn("一旦应用尝试已经发生，不再改写该目录", protocol)

    def test_audit_dir_follows_host_repo_and_defaults_to_skill_dir(self) -> None:
        protocol = (ROOT / "references" / "patch-protocol.md").read_text(encoding="utf-8")
        self.assertIn("<audit-dir>/patches/<YYYYMMDD-HHMMSS>-<slug>/", protocol)
        self.assertIn("未声明时等于 `<skill-dir>`", protocol)
        self.assertIn("未声明时即 `<skill-dir>`", SKILL)
        for text in (SKILL, CORPUS):
            self.assertNotIn("<skill-dir>/patches/", text)
            self.assertNotIn("<skill-dir>/evolutions/", text)

    def test_readers_outside_target_need_separate_authorized_patches(self) -> None:
        workflow = (ROOT / "references" / "workflow.md").read_text(encoding="utf-8")
        self.assertIn("已获授权的其他 Skill 各建独立 patch", workflow)
        self.assertIn("Conflict check 中互相注明", workflow)

    def test_self_upgrade_layout_separates_audit_records(self) -> None:
        text = (ROOT / "references" / "self-upgrade.md").read_text(encoding="utf-8")
        layout = text.split("升级后：", 1)[1].split("```", 2)[1]
        self.assertNotIn("patches/", layout)
        self.assertIn("<audit-dir>/patches/<patch-id>/", text)

    def test_missing_patches_dir_created_on_demand(self) -> None:
        self.assertIn("mkdir -p", CORPUS)


class VaultProtocolContract(unittest.TestCase):
    def test_vault_protocol_exists_and_referenced(self) -> None:
        vp = ROOT / "references" / "vault-protocol.md"
        self.assertTrue(vp.is_file())
        self.assertIn("references/vault-protocol.md", SKILL)
        text = vp.read_text(encoding="utf-8")
        self.assertIn("受管快照标记", text)
        self.assertNotIn("senv", text)
        self.assertIn("git diff --no-index", text)
        self.assertIn("patches/", text)
        self.assertIn("version", text)


if __name__ == "__main__":
    unittest.main()
