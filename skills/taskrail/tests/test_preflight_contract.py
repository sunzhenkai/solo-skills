"""开工前提、批准顺序、子任务收口与契约先行的正文约束。"""
from __future__ import annotations

from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "references"
sys.path.insert(0, str(ROOT / "scripts"))
import task_state  # noqa: E402


def read(name: str) -> str:
    return (REF / name).read_text(encoding="utf-8")


class PreflightContractTest(unittest.TestCase):
    def test_plan_and_template_name_the_same_fields_as_the_gate(self) -> None:
        section = read("templates.md").split("## 开工前提\n", 1)[1].split("\n## ", 1)[0]
        for field in (*task_state.PREFLIGHT_FIELDS, task_state.CARRIED_FIELD):
            self.assertIn(f"**{field}**", read("plan.md"))
            self.assertIn(f"- {field}：<", section)

    def test_unproven_premises_need_an_experiment_before_steps(self) -> None:
        plan = read("plan.md")
        for needle in ("实测出处", "先做最小实验", "落后远端的提交数", "代码级硬上限", "资金 / 计费", "批量写入", "流量放大"):
            self.assertIn(needle, plan)

    def test_low_risk_merge_excludes_high_consequence(self) -> None:
        rule = next(line for line in read("confirm-protocol.md").splitlines() if "低风险任务合并为一次" in line)
        self.assertIn("「出错后果」为低", rule)
        for name in ("approve.md", "router.md"):
            self.assertIn("「出错后果」为高", read(name))

    def test_approve_covers_roadmap_draft_before_decompose_creates_children(self) -> None:
        self.assertIn("ROADMAP 草案（此时不建子任务）", read("approve.md"))
        self.assertIn("不拆分就不查 ROADMAP", read("approve.md"))
        self.assertIn("连同 ROADMAP 草案", read("design.md"))
        self.assertIn("放行且未变化时不重复停", read("decompose.md"))

    def test_child_done_does_not_wait_for_merge(self) -> None:
        for name in ("contract.md", "decompose.md"):
            self.assertIn("不要求已合入默认分支", read(name))
        close = read("close.md")
        self.assertIn("以下两条只用于根任务", close)
        self.assertLess(close.index("**子任务**：子判据已验证"), close.index("保持 `status: active`"))

    def test_abandoned_and_reopened_tasks_match_the_script(self) -> None:
        close = read("close.md")
        self.assertIn("脚本保留 archived", close)
        self.assertIn("旧意图与 PLAN 确认重置为 pending", close)
        self.assertIn("confirmations_reset", read("contract.md"))
        self.assertIn("confirmations_reset", read("ledger.md"))

    def test_new_contract_is_proven_before_other_children(self) -> None:
        decompose = read("decompose.md")
        self.assertIn("契约先打通", decompose)
        self.assertIn("让真实调用方与被调方跑通一次", decompose)
        rows = [re.split(r"\s*\|\s*", line.strip("| ")) for line in decompose.splitlines() if re.match(r"\| [a-z-]+ \|", line)]
        self.assertEqual(rows[0][0], "contract")
        children = [row for row in rows if row[1] == "子任务"]
        self.assertTrue(all("," in row[4] for row in children), "示例子任务应贯通两个仓")
        self.assertTrue(all("contract" in row[5] for row in children[1:]))

    def test_self_check_promised_by_review_exists_in_execute(self) -> None:
        self.assertIn("execution-discipline.md", read("review.md"))
        discipline = (ROOT.parent / "taskflow" / "references" / "execution-discipline.md").read_text(encoding="utf-8")
        self.assertIn("提交前读一遍完整 diff", discipline)
        self.assertIn("base_commit", discipline)

    def test_code_is_read_and_verified_against_the_task_baseline(self) -> None:
        self.assertIn("按任务基线读代码", read("explore.md"))
        self.assertIn("remote_behind", read("verify.md"))

    def test_hardening_0a_contracts_in_references(self) -> None:
        design = read("design.md")
        for needle in ("最小改动 / 复用现有实现", "最小可观测信号", "六维非功能边界", "Expand-Contract"):
            self.assertIn(needle, design)
        self.assertIn("Review Focus", read("plan.md"))
        self.assertIn("项目级硬约束", read("templates.md"))
        self.assertIn("## 处置记录", read("review.md"))
        self.assertIn("## 处置记录", read("templates.md"))
        self.assertIn("下游失效范围", read("router.md"))
        self.assertIn("子任务推进期间父任务保持 `current_ref: decompose`", read("decompose.md"))
        self.assertIn("invalidated_verify_sha256", read("contract.md"))
        self.assertIn("invalidated_verify_sha256", read("ledger.md"))
        self.assertIn("修改非空 `criterion`", read("ledger.md"))
        # Phase 0b: 批准指纹、ROADMAP 定稿不重写与 openspec/changes 边界声明
        for name in ("approve.md", "contract.md", "handoff.md", "templates.md"):
            self.assertIn("批准指纹", read(name), name)
            self.assertIn("approval-digest", read(name), name)
        self.assertIn("approval-unstamped", read("approve.md"))
        self.assertIn("approval-unstamped", read("contract.md"))
        self.assertIn("freshness-unverified", read("approve.md"))
        self.assertIn("不重写", read("decompose.md"))
        self.assertIn("不纳入批准指纹", read("contract.md"))
        # Phase 1: 跨子任务签名一致、逃逸借口表、record_evidence.py 与 TOC
        self.assertIn("函数/路由签名", read("decompose.md"))
        self.assertIn("常见逃逸借口与正确做法", read("verify.md"))
        self.assertIn("record_evidence.py", read("verify.md"))
        self.assertIn("**目录**", read("contract.md"))
        self.assertIn("**目录**", read("templates.md"))


if __name__ == "__main__":
    unittest.main()
