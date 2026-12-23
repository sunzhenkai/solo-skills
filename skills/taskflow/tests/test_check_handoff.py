"""OpenSpec 入口门：新状态、旧任务兼容、direct 拒绝、批准与载荷校验。"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_handoff.py"
TASK_STATE = ROOT.parent / "taskrail" / "scripts" / "task_state.py"


def _load_mod(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


CH_MOD = _load_mod("check_handoff_mod", SCRIPT)
TS_MOD = _load_mod("task_state_mod", TASK_STATE)


def skill_corpus(root: Path) -> str:
    parts = [(root / "SKILL.md").read_text(encoding="utf-8")]
    parts += [path.read_text(encoding="utf-8") for path in sorted((root / "references").glob("*.md"))]
    return "\n".join(parts)


GOOD_META = """---
slug: demo
status: active
current_ref: execute
confirm_mode: human
execution: openspec
criterion: "demo 接口 p95 < 200ms"
driver: "demo-driver"
---
"""

LEGACY_META = """---
slug: demo
status: handed-off
phase: propose
tier: full
criterion: "demo 接口 p95 < 200ms"
driver: "demo-driver"
---
"""

HANDOFF_SVC = """
# demo

## 交接
- 交付类别：服务 / 后端
- 适用门包：quality-appendix.md「服务 / 后端」
- driver：demo-driver
"""

HANDOFF_UI = """
## 交接
- 交付类别：Web UI
- 适用门包：ui-delivery.md
- Active Instance 根路径：design-system/v1
- contract digest：sha256:aaa
- binding digest：sha256:bbb
- projection digest：sha256:ccc
"""


class TestCheckHandoff(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, text: str, slug: str = "demo", approved: bool = True, approval_dir: str = "reviews", stamp: bool = True) -> None:
        directory = self.root / "tasks" / "ongoing" / slug
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "TASK.md").write_text(text, encoding="utf-8")
        if approved:
            (directory / approval_dir).mkdir(exist_ok=True)
            body = "- 结论：已批准\n"
            if approval_dir == "reviews" and stamp:
                crit = CH_MOD.parse_meta(text).get("criterion", "")
                fp = CH_MOD.compute_approval_fingerprint(directory, crit)["fingerprint"]
                body += f"- 批准指纹：{fp}\n"
            (directory / approval_dir / "APPROVED.md").write_text(body, encoding="utf-8")

    def run_gate(self, slug: str = "demo", json_output: bool = False) -> subprocess.CompletedProcess:
        command = [sys.executable, str(SCRIPT), str(self.root), slug]
        if json_output:
            command.append("--json")
        return subprocess.run(command, capture_output=True, text=True)

    def test_help(self) -> None:
        result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)

    def test_new_openspec_metadata_passes(self) -> None:
        self.write(GOOD_META + HANDOFF_SVC)
        result = self.run_gate(json_output=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["status"], "active")
        self.assertEqual(payload["execution"], "openspec")

    def test_pass_web_ui(self) -> None:
        self.write(GOOD_META + HANDOFF_UI)
        self.assertEqual(self.run_gate().returncode, 0)

    def test_legacy_yaml_block_and_phase_remain_readable(self) -> None:
        self.write("# demo\n\n```yaml\nstatus: handed-off\nphase: apply\ncriterion: x\ndriver: demo-driver\n```\n" + HANDOFF_SVC, approval_dir="approve")
        self.assertEqual(self.run_gate().returncode, 0)

    def test_legacy_frontmatter_remains_readable(self) -> None:
        self.write(LEGACY_META + HANDOFF_SVC, approval_dir="approve")
        self.assertEqual(self.run_gate().returncode, 0)

    def test_requires_approval_or_not_required_reason(self) -> None:
        self.write(GOOD_META + HANDOFF_SVC, approved=False)
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("APPROVED.md", result.stdout)
        self.assertIn("not-required", result.stdout)

    def test_not_required_with_reason_passes_without_approval_file(self) -> None:
        self.write(GOOD_META + HANDOFF_SVC + "- 批准：not-required: 普通可逆改动且用户未要求审批\n", approved=False)
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_not_required_without_reason_fails(self) -> None:
        self.write(GOOD_META + HANDOFF_SVC + "- 批准：not-required:   \n", approved=False)
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("not-required", result.stdout)

    def test_direct_is_rejected_by_openspec_gate(self) -> None:
        self.write(GOOD_META.replace("execution: openspec", "execution: direct") + HANDOFF_SVC)
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("direct 不走本入口门", result.stdout)

    def test_invalid_status_and_current_ref_are_rejected(self) -> None:
        text = GOOD_META.replace("status: active", "status: blocked").replace("current_ref: execute", "current_ref: plan")
        self.write(text + HANDOFF_SVC)
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("status", result.stdout)
        self.assertIn("current_ref", result.stdout)

    def test_requires_criterion(self) -> None:
        self.write(GOOD_META.replace('criterion: "demo 接口 p95 < 200ms"', 'criterion: ""') + HANDOFF_SVC)
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("criterion", result.stdout)

    def test_requires_driver_name(self) -> None:
        self.write(GOOD_META.replace('driver: "demo-driver"', "driver: null") + HANDOFF_SVC)
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("demo-driver", result.stdout)

    def test_child_task_driver_uses_leaf(self) -> None:
        self.write(GOOD_META.replace('driver: "demo-driver"', 'driver: "api-driver"') + HANDOFF_SVC, slug="demo/subtasks/api")
        self.assertEqual(self.run_gate("demo/subtasks/api").returncode, 0)

    def test_child_task_driver_accepts_parent_scoped_name(self) -> None:
        self.write(GOOD_META.replace('driver: "demo-driver"', 'driver: "demo--api-driver"') + HANDOFF_SVC, slug="demo/subtasks/api")
        self.assertEqual(self.run_gate("demo/subtasks/api").returncode, 0)

    def test_child_task_inherits_parent_approval(self) -> None:
        self.write(GOOD_META + HANDOFF_SVC, slug="demo", approved=True)
        child_meta = GOOD_META.replace("slug: demo", "slug: api\nparent: demo").replace('driver: "demo-driver"', 'driver: "api-driver"')
        self.write(child_meta + HANDOFF_SVC, slug="demo/subtasks/api", approved=False)
        result = self.run_gate("demo/subtasks/api")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_empty_approval_file_is_rejected(self) -> None:
        self.write(GOOD_META + HANDOFF_SVC, approved=False)
        reviews = self.root / "tasks" / "ongoing" / "demo" / "reviews"
        reviews.mkdir(parents=True, exist_ok=True)
        (reviews / "APPROVED.md").write_text("  \n", encoding="utf-8")
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("APPROVED.md", result.stdout)

    def test_rejected_approval_file_is_not_an_approval(self) -> None:
        self.write(GOOD_META + HANDOFF_SVC)
        approved = self.root / "tasks" / "ongoing" / "demo" / "reviews" / "APPROVED.md"
        for text in (
            "驳回,不同意\n", "# 批准\n\n- 结论：未批准\n", "## 结论\n\n待批准\n",
            "- 结论：暂缓\n", "- 结论：有条件通过\n", "- 结论：已审批，结论为驳回\n",
            "- 结论：已批准（有条件：联调后生效）\n", "- 结论：approved: false\n",
            "- 结论：已批准\n- 结论：驳回\n", "- 结论：stale\n",
        ):
            with self.subTest(text=text):
                approved.write_text(text, encoding="utf-8")
                result = self.run_gate()
                self.assertEqual(result.returncode, 1)
                self.assertIn("APPROVED.md", result.stdout)
        fp = CH_MOD.compute_approval_fingerprint(self.root / "tasks" / "ongoing" / "demo", "demo 接口 p95 < 200ms")["fingerprint"]
        approved.write_text(f"- 结论：已批准\n- 批准指纹：{fp}\n- 评审结果：异源审无 P0/P1\n", encoding="utf-8")
        self.assertEqual(self.run_gate().returncode, 0)

    def test_unstamped_reviews_blocked_and_legacy_approve_warns(self) -> None:
        meta_u = GOOD_META.replace("slug: demo", "slug: unstamped").replace('driver: "demo-driver"', 'driver: "unstamped-driver"')
        self.write(meta_u + HANDOFF_SVC, slug="unstamped", approved=True, approval_dir="reviews", stamp=False)
        res = self.run_gate("unstamped")
        self.assertEqual(res.returncode, 1)
        self.assertIn("approval-unstamped", res.stdout)

        meta_l = GOOD_META.replace("slug: demo", "slug: legacy-dir").replace('driver: "demo-driver"', 'driver: "legacy-dir-driver"')
        self.write(meta_l + HANDOFF_SVC, slug="legacy-dir", approved=True, approval_dir="approve", stamp=False)
        res_leg = self.run_gate("legacy-dir", json_output=True)
        self.assertEqual(res_leg.returncode, 0, res_leg.stdout)
        self.assertTrue(any("freshness-unverified" in w for w in json.loads(res_leg.stdout)["warnings"]))

    def test_design_edit_breaks_fingerprint_but_openspec_pointer_edit_passes(self) -> None:
        meta_hc = GOOD_META.replace("slug: demo", "slug: hc").replace('driver: "demo-driver"', 'driver: "hc-driver"')
        self.write(meta_hc + HANDOFF_SVC, slug="hc", approved=False)
        d = self.root / "tasks" / "ongoing" / "hc"
        (d / "PLAN.md").write_text(
            "# 计划\n\n## 开工前提\n- 验收对照：\n  - 接口返回 200\n  - 批量限流\n- 出错后果：高：批量改账\n\n## 当前步骤\n- [ ] 原详细步骤\n",
            encoding="utf-8",
        )
        fp = CH_MOD.compute_approval_fingerprint(d, "demo 接口 p95 < 200ms")["fingerprint"]
        (d / "reviews").mkdir()
        (d / "reviews" / "APPROVED.md").write_text(f"- 结论：已批准\n- 批准指纹：{fp}\n", encoding="utf-8")
        # OpenSpec handoff 把 PLAN 步骤改成 driver 指针，指纹不变，必须通过
        (d / "PLAN.md").write_text(
            "# 计划\n\n## 开工前提\n- 验收对照：\n  - 接口返回 200\n  - 批量限流\n- 出错后果：高：批量改账\n\n## 当前步骤\n- [ ] 见 hc-driver\n",
            encoding="utf-8",
        )
        self.assertEqual(self.run_gate("hc").returncode, 0)
        # 新增 design/arch.md 或改出错后果，指纹失配必须拦截
        (d / "design").mkdir()
        (d / "design" / "arch.md").write_text("# changed\n", encoding="utf-8")
        res = self.run_gate("hc")
        self.assertEqual(res.returncode, 1)
        self.assertIn("批准指纹失配", res.stdout)

    def test_shared_fingerprint_matches_task_state_on_quoted_criterion_and_multiline_plan(self) -> None:
        crit_raw = '按钮由 "提交" 改为 "保存" \\ path'
        task_text = (
            f'---\nslug: vec\nstatus: active\ncurrent_ref: execute\nexecution: openspec\n'
            f'driver: "vec-driver"\ncriterion: {json.dumps(crit_raw, ensure_ascii=False)}\n---\n' + HANDOFF_SVC
        )
        self.write(task_text, slug="vec", approved=False)
        d = self.root / "tasks" / "ongoing" / "vec"
        (d / "PLAN.md").write_text(
            "## 开工前提\n- **验收对照**：\n  - 第一行\n  - 第二行\n- 出错后果：高：计费\n",
            encoding="utf-8",
        )
        meta_ch = CH_MOD.parse_meta((d / "TASK.md").read_text(encoding="utf-8"))
        meta_ts, _ = TS_MOD.parse_task(d / "TASK.md")
        self.assertEqual(meta_ch["criterion"], crit_raw)
        self.assertEqual(meta_ts["criterion"], crit_raw)
        self.assertEqual(
            CH_MOD.compute_approval_fingerprint(d, meta_ch["criterion"]),
            TS_MOD.compute_approval_fingerprint(d, meta_ts["criterion"]),
        )

    def test_not_required_blocked_by_design_high_consequence_or_rejected_approval(self) -> None:
        base = GOOD_META + HANDOFF_SVC + "- 批准：not-required: 局部内部改动\n"
        self.write(base, slug="d-block", approved=False)
        d_dir = self.root / "tasks" / "ongoing" / "d-block"
        (d_dir / "design").mkdir()
        (d_dir / "design" / "arch.md").write_text("# arch\n", encoding="utf-8")
        self.assertEqual(self.run_gate("d-block").returncode, 1)

        self.write(base, slug="h-block", approved=False)
        h_dir = self.root / "tasks" / "ongoing" / "h-block"
        (h_dir / "PLAN.md").write_text("## 开工前提\n- 出错后果：高：批量改账\n", encoding="utf-8")
        self.assertEqual(self.run_gate("h-block").returncode, 1)

        self.write(base, slug="r-block", approved=False)
        r_dir = self.root / "tasks" / "ongoing" / "r-block"
        (r_dir / "reviews").mkdir()
        (r_dir / "reviews" / "APPROVED.md").write_text("- 结论：驳回\n", encoding="utf-8")
        self.assertEqual(self.run_gate("r-block").returncode, 1)

    def test_child_roadmap_drift_and_quoted_criterion_unquote(self) -> None:
        self.write(GOOD_META + HANDOFF_SVC, slug="p", approved=True)
        p_dir = self.root / "tasks" / "ongoing" / "p"
        (p_dir / "ROADMAP.md").write_text(
            "| 项 | 类型 | 目标 | 子判据 | 涉及仓库 | 依赖 | 交付边界 |\n"
            "|---|---|---|---|---|---|---|\n"
            '| api | 子任务 | 接口 | 按钮由 "提交" 改为 "保存" | app | 无 | 分支 |\n',
            encoding="utf-8",
        )
        p_fp = CH_MOD.compute_approval_fingerprint(p_dir, "demo 接口 p95 < 200ms")["fingerprint"]
        (p_dir / "reviews" / "APPROVED.md").write_text(f"- 结论：已批准\n- 批准指纹：{p_fp}\n", encoding="utf-8")
        child_meta = (
            GOOD_META.replace("slug: demo", "slug: api\nparent: p")
            .replace('driver: "demo-driver"', 'driver: "api-driver"')
            .replace('criterion: "demo 接口 p95 < 200ms"', 'criterion: "按钮由 \\"提交\\" 改为 \\"保存\\""')
        )
        self.write(child_meta + HANDOFF_SVC, slug="p/subtasks/api", approved=False)
        c_dir = p_dir / "subtasks" / "api"
        (c_dir / "design").mkdir()
        (c_dir / "design" / "api.md").write_text("# api\n", encoding="utf-8")
        self.assertEqual(self.run_gate("p/subtasks/api").returncode, 0)
        # 偏离 ROADMAP 子判据时阻断
        drifted = child_meta.replace('criterion: "按钮由 \\"提交\\" 改为 \\"保存\\""', 'criterion: "另一个判据"')
        (c_dir / "TASK.md").write_text(drifted + HANDOFF_SVC, encoding="utf-8")
        self.assertEqual(self.run_gate("p/subtasks/api").returncode, 1)

    def test_missing_task(self) -> None:
        result = self.run_gate("nope")
        self.assertEqual(result.returncode, 1)
        self.assertIn("taskrail", result.stdout)

    def test_path_traversal_is_rejected(self) -> None:
        result = self.run_gate("../demo")
        self.assertEqual(result.returncode, 1)
        self.assertIn("task path", result.stdout)

    def test_missing_gate_packs(self) -> None:
        self.write(GOOD_META + "\n## 交接\n- 交付类别：Web UI\n")
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("适用门包", result.stdout)

    def test_missing_handoff_section(self) -> None:
        self.write(GOOD_META + "\n## 方案\n- 交付类别：服务\n")
        self.assertEqual(self.run_gate().returncode, 1)

    def test_web_ui_requires_digests(self) -> None:
        self.write(GOOD_META + HANDOFF_UI.replace("- binding digest：sha256:bbb\n", ""))
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("binding digest", result.stdout)

    def test_bypass_requires_user_confirmed(self) -> None:
        for bad in ('agent decided', 'not-user-confirmed: one-off spike', 'user-confirmed: ok'):
            with self.subTest(bad=bad):
                text = GOOD_META.replace('driver: "demo-driver"', f'gate_bypass: "{bad}"\ndriver: "demo-driver"')
                self.write(text + HANDOFF_SVC)
                self.assertEqual(self.run_gate().returncode, 1)

    def test_bypass_user_confirmed(self) -> None:
        self.write('---\nstatus: active\ngate_bypass: "2026-10-12 user-confirmed: one-off spike"\n---\n')
        result = self.run_gate()
        self.assertEqual(result.returncode, 0)
        self.assertIn("BYPASS", result.stdout)
        self.assertNotIn("PASS  OpenSpec handoff 成立", result.stdout)
        j = self.run_gate(json_output=True)
        self.assertTrue(json.loads(j.stdout).get("bypassed"))

    def test_cr_hardening_body_bypass_forged_parent_and_approval_parity(self) -> None:
        # 1) P2: 无 frontmatter 正文 ## 备注 里的 gate_bypass 不得放行；非 active status 也不得放行
        self.write("# Legacy\n\n## 备注\n- gate_bypass: 2026-12-23 user-confirmed: 文档里提到的示例原话\n")
        self.assertEqual(self.run_gate().returncode, 1)
        self.write('---\nstatus: done\ngate_bypass: "2026-12-23 user-confirmed: one-off spike"\n---\n')
        self.assertEqual(self.run_gate().returncode, 1)

        # 2) P1: 根任务伪造 parent 不得借用其他任务批准
        self.write(GOOD_META + HANDOFF_SVC, slug="blessed", approved=True)
        forged_meta = GOOD_META.replace("slug: demo", "slug: forged\nparent: blessed").replace('driver: "demo-driver"', 'driver: "forged-driver"')
        self.write(forged_meta + HANDOFF_SVC, slug="forged", approved=False)
        fdir = self.root / "tasks" / "ongoing" / "forged"
        (fdir / "design").mkdir()
        (fdir / "design" / "d.md").write_text("# risky\n", encoding="utf-8")
        res = self.run_gate("forged")
        self.assertEqual(res.returncode, 1)
        self.assertIn("parent", res.stdout)

        # 3) P1: approval_granted 拦阻附加条件/前置条件与第二行实际结论驳回
        for bad_ap in (
            "- 结论：已批准\n实际结论：驳回，暂缓执行\n",
            "- 结论：已批准（附加条件：联调通过后生效）\n",
            "- 结论：已批准（前置条件：先迁移）\n",
            "- 结论：已批准\n驳回，暂缓执行\n",
        ):
            self.assertFalse(CH_MOD.approval_granted(bad_ap), bad_ap)
        self.assertTrue(CH_MOD.approval_granted("- 结论：已批准\n- 备注：备选方案 B 驳回\n- 范围：修复 token 过期失效\n"))

    def test_usage_error(self) -> None:
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.root / "missing"), "x"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)


class TestEntryGateWiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skill = skill_corpus(ROOT)
        cls.rail = (ROOT.parent / "taskrail" / "SKILL.md").read_text(encoding="utf-8")
        cls.handoff = (ROOT.parent / "taskrail" / "references" / "handoff.md").read_text(encoding="utf-8")

    def test_skill_wires_gate_and_bypass(self) -> None:
        self.assertIn("入口门", self.skill)
        self.assertIn("scripts/check_handoff.py", self.skill)
        self.assertIn("不建 driver", self.skill)
        self.assertIn("gate_bypass", self.skill)
        self.assertIn("不手写省略验收的自由提示词", self.skill)

    def test_taskrail_and_handoff_reference_gate(self) -> None:
        self.assertIn("check_handoff.py", self.rail)
        self.assertIn("check_handoff.py", self.handoff)
        self.assertIn("交付类别", self.handoff)


class TestTemplateCompat(unittest.TestCase):
    def run_on(self, text: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "tasks" / "ongoing" / "demo"
            (directory / "reviews").mkdir(parents=True)
            (directory / "TASK.md").write_text(text, encoding="utf-8")
            crit = CH_MOD.parse_meta(text).get("criterion", "")
            fp = CH_MOD.compute_approval_fingerprint(directory, crit)["fingerprint"]
            (directory / "reviews" / "APPROVED.md").write_text(f"- 结论：已批准\n- 批准指纹：{fp}\n", encoding="utf-8")
            return subprocess.run([sys.executable, str(SCRIPT), tmp, "demo"], capture_output=True, text=True)

    def test_new_template_can_be_prepared_for_gate(self) -> None:
        templates = (ROOT.parent / "taskrail" / "references" / "templates.md").read_text(encoding="utf-8")
        match = re.search(r"## TASK\.md[^\n]*\n\n```markdown\n(.*?)\n```\n", templates, re.S)
        self.assertIsNotNone(match)
        text = match.group(1).replace("current_ref: plan", "current_ref: execute").replace("execution: null", "execution: openspec").replace("driver: null", 'driver: "demo-driver"')
        text += "\n## 交接\n- 交付类别：服务\n- 适用门包：无\n"
        result = self.run_on(text)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_bullet_meta_compat(self) -> None:
        result = self.run_on("# demo\n\n- status: handed-off\n- phase: propose\n- criterion: x\n- driver: demo-driver\n\n## 交接\n- 交付类别：服务\n- 适用门包：无\n")
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
