"""双脚本门禁一致性契约测试：锁定 task_state.py 与 check_handoff.py 的共享正则、批准判定、标量解码与指纹计算零漂移。"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TASK_STATE = _load("skills/taskrail/scripts/task_state.py", "parity_task_state")
CHECK_HANDOFF = _load("skills/taskflow/scripts/check_handoff.py", "parity_check_handoff")


class GateParityTest(unittest.TestCase):
    def test_shared_regex_and_constants_are_identical(self) -> None:
        regex_names = (
            "VERDICT_ONLY",
            "STATUS_RESULT",
            "EXACT_APPROVED",
            "DISQUALIFY_VERDICT",
            "STANDALONE_REJECT",
            "NOTE_LINE",
            "LEGACY_APPROVED_HEADING",
            "APPROVAL_FINGERPRINT_LINE",
            "PREFLIGHT_LABEL",
        )
        for name in regex_names:
            with self.subTest(const=name):
                a = getattr(TASK_STATE, name)
                b = getattr(CHECK_HANDOFF, name)
                self.assertEqual(a.pattern, b.pattern, f"{name}.pattern 在双脚本间漂移")
                self.assertEqual(a.flags, b.flags, f"{name}.flags 在双脚本间漂移")

        for name in ("PLAN_APPROVAL_FIELDS", "NON_APPROVAL_DESIGN_DOCS"):
            with self.subTest(const=name):
                self.assertEqual(getattr(TASK_STATE, name), getattr(CHECK_HANDOFF, name))

    def test_unquote_scalar_parity(self) -> None:
        vectors = [
            'plain',
            '"按钮由 \\"提交\\" 改为 \\"保存\\""',
            "'it''s ok'",
            '  "spaced"  ',
            'null',
            '',
        ]
        for raw in vectors:
            with self.subTest(raw=raw):
                self.assertEqual(TASK_STATE.unquote_scalar(raw), CHECK_HANDOFF.unquote_scalar(raw))

    def test_approval_granted_matrix_parity(self) -> None:
        cases = [
            ("- 结论：已批准\n", False, True),
            ("- 结论：已批准（2026-12-23 用户确认）\n- 评审意见：无未通过项\n", False, True),
            ("- 结论：已批准\n- 备注：备选方案 B 驳回\n- 范围：修复 token 过期失效\n", False, True),
            ("- 审批状态：已批准\n", False, True),
            ("# approved\n", False, True),
            ("# approved\n\n历史正文说明\n", False, False),
            ("# approved\n\n历史正文说明\n", True, True),
            ("- 结论：已批准\n实际结论：驳回，暂缓执行\n", False, False),
            ("- 结论：已批准\n最终决定：暂缓\n", False, False),
            ("- 结论：已批准\n驳回，暂缓执行\n", False, False),
            ("- 结论：已批准（附加条件：联调通过后生效）\n", False, False),
            ("- 结论：已批准（前置条件：先迁移）\n", False, False),
            ("- 结论：已批准（有条件：压测通过后）\n", False, False),
            ("- 结论：已批准（须扩容后再放行）\n", False, False),
            ("- 结论：已审批，结论为驳回\n", False, False),
            ("- 状态：用户已确认\n", False, False),
            ("- 状态：stale（判据已变更）\n", False, False),
        ]
        for text, legacy, expected in cases:
            with self.subTest(text=text[:40], legacy=legacy):
                a = TASK_STATE.approval_granted(text, legacy_path=legacy)
                b = CHECK_HANDOFF.approval_granted(text, legacy_path=legacy)
                self.assertEqual(a, expected, f"task_state 判定偏离预期：{text!r}")
                self.assertEqual(b, expected, f"check_handoff 判定偏离预期：{text!r}")
                self.assertEqual(a, b)

    def test_compute_approval_fingerprint_parity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            # 1) 无 design 高后果任务：仅纳入 criterion + PLAN 开工前提(验收对照, 出错后果)
            (tdir / "PLAN.md").write_text(
                "# 计划\n\n## 当前步骤\n- [ ] step 1\n\n## 开工前提\n"
                "- 验收对照：pytest 全绿\n- 关键前提：无\n- 基线：repo@abc\n- 出错后果：高：影响结算\n- 带入未决：无\n",
                encoding="utf-8",
            )
            a1 = TASK_STATE.compute_approval_fingerprint(tdir, '按钮由 "A" 改为 "B"')
            b1 = CHECK_HANDOFF.compute_approval_fingerprint(tdir, '按钮由 "A" 改为 "B"')
            self.assertEqual(a1, b1)

            # 2) 含 design/*.md（排除 grill.md）与 ROADMAP.md
            (tdir / "design").mkdir()
            (tdir / "design" / "grill.md").write_text("# grill notes\n", encoding="utf-8")
            (tdir / "design" / "arch.md").write_text("# arch v1\r\n", encoding="utf-8")
            (tdir / "ROADMAP.md").write_text("| 项 | 子判据 |\n|---|---|\n| a | ok |\n", encoding="utf-8")
            a2 = TASK_STATE.compute_approval_fingerprint(tdir, "criterion v1")
            b2 = CHECK_HANDOFF.compute_approval_fingerprint(tdir, "criterion v1")
            self.assertEqual(a2, b2)
            self.assertNotIn("design/grill.md", a2["inputs"])
            self.assertIn("design/arch.md", a2["inputs"])
            self.assertIn("ROADMAP.md", a2["inputs"])


if __name__ == "__main__":
    unittest.main()
