"""agent-roster flow 模式（原 agent-roster-flow）：脊柱、Decision Surface 与按需加载的文本契约。"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skill = (ROOT / "references" / "flow.md").read_text(encoding="utf-8")
        cls.main = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        cls.tracks = (ROOT / "references" / "flow-tracks.md").read_text(encoding="utf-8")
        cls.stages = (ROOT / "references" / "flow-stages.md").read_text(encoding="utf-8")
        cls.spine = (ROOT / "references" / "flow-spine.md").read_text(encoding="utf-8")

    def test_main_skill_routes_to_flow(self) -> None:
        self.assertIn("references/flow.md", self.main)
        head = self.main.split("---", 2)[1]
        for trig in ("agent-roster-flow", "Stage", "多 agent 工作流"):
            self.assertIn(trig, head)

    def test_reference_files_exist(self) -> None:
        for rel in (
            "references/flow-context.md",
            "references/flow.md",
            "references/flow-tracks.md",
            "references/flow-stages.md",
            "references/flow-spine.md",
            "references/flow-models-yaml.md",
            "scripts/list_assignments.py",
        ):
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_loads_references_on_demand(self) -> None:
        self.assertIn("其它 Stage 进入时再读", self.skill)
        self.assertIn("确认 Track 之后读", self.skill)
        self.assertNotIn("| Simple | Medium | Complex |", self.skill)

    def test_decisions_stay_on_surface(self) -> None:
        self.assertIn("Decision Surface", self.skill)
        self.assertIn("受派 prompt 只含 Frozen Input", self.skill)
        self.assertIn("不再提问", self.skill)

    def test_does_not_call_acpx_directly(self) -> None:
        self.assertIn("不直接调用 `acpx`", self.skill)
        self.assertIn("委托 `$agent-roster`", self.skill)
        self.assertIn("契约没有 `model` 字段就停下报告", self.skill)

    def test_assignment_comes_from_script(self) -> None:
        self.assertIn("list_assignments.py", self.skill)
        self.assertIn("未收到选择不得发出 Delegation", self.skill)

    def test_code_review_is_optional_and_bound(self) -> None:
        self.assertIn("问是否做代码评审", self.skill)
        self.assertIn("Simple 默认跳过", self.skill)
        self.assertIn("$way2cr", self.stages)
        self.assertIn("不允许 `human`", self.stages)

    def test_complex_explore_does_not_call_grill_with_docs(self) -> None:
        self.assertIn("不调用 `grill-with-docs`", self.tracks)
        self.assertIn("`$taskrail`", self.tracks)

    def test_flow_boundary_and_optional_grill_with_docs(self) -> None:
        self.assertIn("常规单机多阶段任务走 `taskrail`", self.main)
        self.assertIn("可选 `$grill-with-docs`（未安装时在本会话做简要意图复述与自问自答", self.tracks)
        self.assertIn("可选 `$grill-with-docs`（未安装时在本会话做简要意图复述与自问自答", self.stages)
        self.assertLessEqual(len(self.main.encode("utf-8")), 7700)

    def test_complex_follows_taskrail_routing(self) -> None:
        complex_track = self.tracks.split("## Complex", 1)[1]
        self.assertIn("做 `intent` 意图确认", complex_track)
        self.assertIn("按 `$taskrail` 路由产出当前最小计划", complex_track)
        self.assertIn("`$taskflow` 按 direct 或 OpenSpec 实施", complex_track)
        self.assertIn("经 `$taskrail` verify / close 写 `done`", complex_track)
        understand = self.stages.split("## 理解", 1)[1].split("## ", 1)[0]
        self.assertIn("`$taskrail` 的 `intent`", understand)
        for text in (self.tracks, self.stages):
            self.assertNotIn("wizard", text)

    def test_human_only_on_plan_review_and_wrap_up(self) -> None:
        self.assertIn("方案评审与收尾", self.skill)
        self.assertIn("默认推荐 `human`", self.tracks)
        implement = self.stages.split("## 实现", 1)[1].split("## ", 1)[0]
        self.assertIn("不允许 `human`", implement)

    def test_code_review_allows_dirty_tree(self) -> None:
        self.assertIn("允许脏工作树", self.skill)
        self.assertIn("Stage 级例外", self.skill)

    def test_spine_stays_in_cache(self) -> None:
        self.assertIn("~/.cache/agent-roster/flows/", self.skill)
        self.assertIn("不进 git", self.spine)
        self.assertIn("orchestrator/<kind>", self.spine)
    def test_role_slots_batch_confirmation_and_skill_preload(self) -> None:
        roles = (ROOT / "references" / "roles.md").read_text(encoding="utf-8")
        self.assertIn("model=<model-id>", roles)
        self.assertIn("skills=<skill1,skill2>", roles)
        self.assertIn("角色默认槽位批量确认", self.skill)
        self.assertIn("沿用默认槽位", self.skill)
