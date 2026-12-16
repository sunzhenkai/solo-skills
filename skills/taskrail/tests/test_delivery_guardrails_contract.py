import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class DeliveryGuardrailsContractTest(unittest.TestCase):
    def test_explore_reads_target_repo_agent_conventions(self):
        text = (ROOT / "references" / "explore.md").read_text(encoding="utf-8")
        self.assertIn("AGENTS.md", text)
        self.assertIn("交付物与归档规范", text)

    def test_design_requires_blast_radius_hard_caps_for_high_impact_overrides(self):
        text = (ROOT / "references" / "design.md").read_text(encoding="utf-8")
        self.assertIn("高爆破半径", text)
        self.assertIn("代码级硬上限", text)

    def test_verify_requires_race_detection_and_real_local_engine_when_feasible(self):
        text = (ROOT / "references" / "verify.md").read_text(encoding="utf-8")
        self.assertIn("竞态检测", text)
        self.assertIn("真实本地引擎", text)


if __name__ == "__main__":
    unittest.main()
