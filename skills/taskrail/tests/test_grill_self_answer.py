"""grill 先自查、自答并记录决定，只有真阻塞才问人。"""
from __future__ import annotations

import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[1] / "references" / "grill.md").read_text(encoding="utf-8")


class GrillSelfAnswerTest(unittest.TestCase):
    def test_self_answer(self) -> None:
        self.assertIn("先查一手资料", TEXT)
        self.assertIn("自问自答", TEXT)
        self.assertIn("已做决定写 decisions.md", TEXT)
        self.assertIn("user-report.md", TEXT)
        self.assertIn("只有真阻塞", TEXT)

    def test_greenfield_product_premises_checked_early(self) -> None:
        for phrase in ("从零独立产品方案首轮四前提", "许可与商用形态", "分发渠道约束", "部署边界"):
            self.assertIn(phrase, TEXT, phrase)


if __name__ == "__main__":
    unittest.main()
