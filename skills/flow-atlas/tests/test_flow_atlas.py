"""flow-atlas 契约与端到端脚本测试（仅依赖 Python 3 标准库）。"""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
EXAMPLE_SPEC = SKILL_DIR / "examples" / "order-payment-flow.spec.json"


def run_py(script_name: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / script_name), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class FlowAtlasContractTest(unittest.TestCase):
    def test_required_files_exist(self) -> None:
        required = [
            SKILL_DIR / "SKILL.md",
            SKILL_DIR / "README.md",
            SKILL_DIR / "references" / "spec-schema.md",
            SKILL_DIR / "references" / "ui-principles.md",
            SKILL_DIR / "assets" / "canvas_template.html",
            SCRIPTS_DIR / "validate_flow.py",
            SCRIPTS_DIR / "render_flow.py",
            SCRIPTS_DIR / "export_md.py",
            SCRIPTS_DIR / "verify_html.py",
            EXAMPLE_SPEC,
        ]
        for path in required:
            self.assertTrue(path.is_file(), f"缺少必需文件: {path}")

    def test_skill_md_references_and_workflow(self) -> None:
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/spec-schema.md", text)
        self.assertIn("references/ui-principles.md", text)
        self.assertIn("validate_flow.py", text)
        self.assertIn("render_flow.py", text)
        self.assertIn("export_md.py", text)
        self.assertIn("verify_html.py", text)


class FlowAtlasPipelineTest(unittest.TestCase):
    def test_example_spec_passes_validation_with_zero_warnings(self) -> None:
        res = run_py("validate_flow.py", str(EXAMPLE_SPEC))
        self.assertEqual(res.returncode, 0, f"stderr:\n{res.stderr}\nstdout:\n{res.stdout}")
        self.assertIn("Validation PASSED:", res.stdout)
        self.assertIn("(0 warning(s))", res.stdout, f"示例存在告警:\n{res.stdout}")

    def test_example_spec_renders_standalone_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_gz = Path(tmp) / "order-payment-flow.html"
            res_gz = run_py("render_flow.py", str(EXAMPLE_SPEC), str(out_gz))
            self.assertEqual(res_gz.returncode, 0, f"stderr:\n{res_gz.stderr}\nstdout:\n{res_gz.stdout}")
            self.assertTrue(out_gz.is_file())
            content_gz = out_gz.read_text(encoding="utf-8")
            self.assertIn("订单与支付数据流全景", content_gz)
            self.assertIn("OrderDraft", content_gz)
            self.assertIn("PaymentIntent", content_gz)
            self.assertIn("btn-toggle-quick-icons", content_gz)
            self.assertIn('id="modal-tabs"', content_gz)
            self.assertIn('id="btn-toggle-mainline"', content_gz)
            self.assertNotIn('id="quick-backdrop"', content_gz)
            for placeholder in (
                "__TITLE__",
                "__SVG_CONTENT__",
                "__MAINLINE_BTN__",
                "__QUICK_TOGGLE_BTN__",
                "__ATLAS_PAYLOAD_GZ__",
                "__ATLAS_PAYLOAD_PLAIN__",
            ):
                self.assertNotIn(placeholder, content_gz, f"模板占位符未替换: {placeholder}")

            out_plain = Path(tmp) / "order-payment-flow-plain.html"
            res_plain = run_py("render_flow.py", str(EXAMPLE_SPEC), str(out_plain), "--plain")
            self.assertEqual(res_plain.returncode, 0, f"stderr:\n{res_plain.stderr}\nstdout:\n{res_plain.stdout}")
            self.assertIn("核心逻辑解读", out_plain.read_text(encoding="utf-8"))
            self.assertLess(out_gz.stat().st_size, out_plain.stat().st_size, "gzip 压缩模式输出体积应小于 --plain 明文模式")

    def test_example_spec_exports_markdown_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "bundle"
            res = run_py("export_md.py", str(EXAMPLE_SPEC), str(out_dir))
            self.assertEqual(res.returncode, 0, f"stderr:\n{res.stderr}\nstdout:\n{res.stdout}")
            self.assertFalse((out_dir / "manifest.json").exists(), "通用导出不应生成特定系统 manifest.json")
            index_path = out_dir / "INDEX.md"
            self.assertTrue(index_path.is_file())
            index_text = index_path.read_text(encoding="utf-8")
            self.assertIn("[OrderDraft](entities/order-draft.md)", index_text)
            self.assertTrue((out_dir / "entities" / "order-draft.md").is_file())
            self.assertTrue((out_dir / "order-payment-flow-core-logic.md").is_file())

            wiki_dir = Path(tmp) / "bundle-wiki"
            res_wiki = run_py("export_md.py", str(EXAMPLE_SPEC), str(wiki_dir), "--prefix", "checkout", "--link-style", "wiki")
            self.assertEqual(res_wiki.returncode, 0, f"stderr:\n{res_wiki.stderr}\nstdout:\n{res_wiki.stdout}")
            self.assertIn("[[entities/order-draft|OrderDraft]]", (wiki_dir / "INDEX.md").read_text(encoding="utf-8"))
            self.assertTrue((wiki_dir / "checkout-core-logic.md").is_file())

    def test_validator_rejects_hard_errors(self) -> None:
        base = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))

        # 1. Node overlap + forbidden badge
        bad_overlap = copy.deepcopy(base)
        bad_overlap["nodes"][1]["x"] = bad_overlap["nodes"][0]["x"]
        bad_overlap["nodes"][1]["y"] = bad_overlap["nodes"][0]["y"]
        bad_overlap["nodes"][0]["subtitle"] = "[补]临时"

        # 2. Symbol alias collision + dangling configRef + dangling quickEntities/quickConfigs/quickEnums + invalid storage/fields/uses
        bad_refs = copy.deepcopy(base)
        bad_refs["concepts"][1]["alias"] = bad_refs["concepts"][0]["alias"]
        bad_refs["nodes"][1]["configRef"] = "missing_config_key"
        bad_refs["nodes"][2]["quickEntities"] = ["missing_quick_entity"]
        bad_refs["nodes"][2]["quickConfigs"] = ["missing_quick_cfg"]
        bad_refs["nodes"][2]["quickEnums"] = ["missing_quick_enum"]
        bad_refs["concepts"][0]["storage"] = [{"layer": "MySQL"}]
        bad_refs["concepts"][0]["fields"] = [["only_one_col"]]
        bad_refs["nodes"][0]["flow"] = [
            {
                "depth": 0,
                "tag": "校验",
                "text": "测试悬空 uses 引用",
                "uses": [{"kind": "entity", "ref": "missing_step_entity", "op": "读", "note": "测试"}],
            }
        ]

        # 3. Edge crossing a non-endpoint node
        bad_cross = copy.deepcopy(base)
        bad_cross["edges"].append(
            {
                "id": "e_cross_illegal",
                "from": "cart_checkout",
                "to": "order_event_bus",
                "desc": "直接横穿中间节点 OrderDraft",
                "points": [[274, 367], [720, 367]],
            }
        )

        with tempfile.TemporaryDirectory() as tmp:
            for name, payload, expected_tokens in (
                ("overlap.json", bad_overlap, ("nodes overlap", "forbidden canvas badge")),
                (
                    "refs.json",
                    bad_refs,
                    (
                        "symbol alias collision",
                        "unknown configRef",
                        "unknown entity concept",
                        "unknown config key",
                        "unknown enum concept",
                        "non-empty 'location'",
                        "must be [field, type, desc]",
                        "unknown entity ref 'missing_step_entity'",
                    ),
                ),
                ("cross.json", bad_cross, ("crosses node 'order_draft'",)),
            ):
                p = Path(tmp) / name
                p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
                res = run_py("validate_flow.py", str(p))
                self.assertNotEqual(res.returncode, 0, f"{name} 应当校验失败")
                for tok in expected_tokens:
                    self.assertIn(tok, res.stderr, f"{name} 缺少预期错误 '{tok}':\n{res.stderr}")



def _playwright_ready() -> bool:
    probe = subprocess.run(
        [sys.executable, "-c", "from playwright.sync_api import sync_playwright\nwith sync_playwright() as p: p.chromium.launch().close()"],
        capture_output=True, text=True, check=False,
    )
    return probe.returncode == 0


class FlowAtlasVerifyHtmlTest(unittest.TestCase):
    def test_overlap_helper_detects_collision(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        try:
            import verify_html
        finally:
            sys.path.pop(0)
        a = {"sel": ".a", "x": 0, "y": 0, "right": 100, "bottom": 40, "width": 100, "height": 40}
        b = {"sel": ".b", "x": 90, "y": 10, "right": 200, "bottom": 50, "width": 110, "height": 40}
        c = {"sel": ".c", "x": 300, "y": 0, "right": 400, "bottom": 40, "width": 100, "height": 40}
        self.assertEqual(verify_html.hud_overlaps([a, c]), [])
        self.assertEqual(verify_html.hud_overlaps([a, b, None]), [".a overlaps .b"])

    def test_chrome_engine_without_binary_is_unverified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            html = Path(tmp) / "x.html"
            html.write_text("<html></html>", encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "verify_html.py"), str(html), "--engine", "chrome"],
                capture_output=True, text=True, check=False, env={"PATH": tmp},
            )
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertEqual(json.loads(res.stdout)["status"], "unverified")

    def test_rendered_example_passes_with_playwright(self) -> None:
        if not _playwright_ready():
            self.skipTest("playwright + chromium not available")
        with tempfile.TemporaryDirectory() as tmp:
            out_html = Path(tmp) / "order-payment-flow.html"
            self.assertEqual(run_py("render_flow.py", str(EXAMPLE_SPEC), str(out_html)).returncode, 0)
            res = run_py("verify_html.py", str(out_html), "--engine", "playwright")
            report = json.loads(res.stdout)
            self.assertEqual(res.returncode, 0, res.stdout)
            self.assertEqual(report["status"], "passed")
            self.assertEqual(report["concept_count"], "10")
            self.assertTrue(Path(report["screenshot"]).is_file())

            broken = Path(tmp) / "broken.html"
            broken.write_text(out_html.read_text(encoding="utf-8").replace("<script>", "<script>throw new Error('boom');", 1), encoding="utf-8")
            res_bad = run_py("verify_html.py", str(broken), "--engine", "playwright")
            self.assertEqual(res_bad.returncode, 1, res_bad.stdout)
            self.assertTrue(any("boom" in r for r in json.loads(res_bad.stdout)["reasons"]))


if __name__ == "__main__":
    unittest.main()
