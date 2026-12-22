"""flow-atlas 契约与端到端脚本测试（仅依赖 Python 3 标准库）。"""
from __future__ import annotations

import ast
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
LOGICAL_EXAMPLE_SPEC = SKILL_DIR / "examples" / "order-payment-flow.logical.spec.json"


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
            SCRIPTS_DIR / "_geom.py",
            SCRIPTS_DIR / "layout_flow.py",
            SCRIPTS_DIR / "validate_flow.py",
            SCRIPTS_DIR / "render_flow.py",
            SCRIPTS_DIR / "build_atlas.py",
            SCRIPTS_DIR / "export_md.py",
            SCRIPTS_DIR / "verify_html.py",
            EXAMPLE_SPEC,
            LOGICAL_EXAMPLE_SPEC,
        ]
        for path in required:
            self.assertTrue(path.is_file(), f"缺少必需文件: {path}")

    def test_skill_md_references_and_workflow(self) -> None:
        skill_md = SKILL_DIR / "SKILL.md"
        text = skill_md.read_text(encoding="utf-8")
        self.assertLessEqual(len(skill_md.read_bytes()), 8192, "SKILL.md 不应超过 8KB 指导线")
        for token in (
            "references/spec-schema.md",
            "references/ui-principles.md",
            "build_atlas.py",
            "layout_flow.py",
            "validate_flow.py",
            "render_flow.py",
            "export_md.py",
            "verify_html.py",
            "standard",
            "deep",
        ):
            self.assertIn(token, text)

    def test_open_source_docs_are_domain_agnostic(self) -> None:
        doc_paths = [
            SKILL_DIR / "SKILL.md",
            SKILL_DIR / "README.md",
            SKILL_DIR / "references" / "spec-schema.md",
            SKILL_DIR / "references" / "ui-principles.md",
            EXAMPLE_SPEC,
            LOGICAL_EXAMPLE_SPEC,
        ]
        forbidden_patterns = (
            r"\b[a-z0-9-]+\.lan\b",
            r"\b(?:10|192\.168)\.\d+\.\d+\.\d+\b",
            r"gh[pousr]_[A-Za-z0-9]{20,}",
            r"AKIA[0-9A-Z]{16}",
        )
        import re as _re
        for p in doc_paths:
            txt = p.read_text(encoding="utf-8")
            for pat in forbidden_patterns:
                self.assertIsNone(_re.search(pat, txt), f"{p.name} 包含疑似内网地址或密钥模式: {pat}")

    def test_scripts_python39_annotation_compatibility(self) -> None:
        """All scripts must declare `from __future__ import annotations` so PEP 604 unions work on Python 3.9."""
        for script_path in sorted(SCRIPTS_DIR.glob("*.py")):
            tree = ast.parse(script_path.read_text(encoding="utf-8"), filename=str(script_path))
            has_future_annotations = any(
                isinstance(node, ast.ImportFrom)
                and node.module == "__future__"
                and any(alias.name == "annotations" for alias in node.names)
                for node in tree.body
            )
            self.assertTrue(
                has_future_annotations,
                f"{script_path.name} 缺少 `from __future__ import annotations`（Python 3.9 兼容必需）",
            )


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
            self.assertIn("cfg-tbtn", content_gz)
            self.assertIn("仅看命中", content_gz)
            self.assertIn("op-out", content_gz)
            self.assertIn("上下游流向", content_gz)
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
            ent_page = out_dir / "entities" / "order-draft.md"
            self.assertTrue(ent_page.is_file())
            ent_text = ent_page.read_text(encoding="utf-8")
            self.assertIn("## 保存位置", ent_text)
            self.assertIn("commerce.orders", ent_text)
            self.assertIn("## 核心字段", ent_text)
            self.assertIn("`payable_cents`", ent_text)
            svc_flow_text = (out_dir / "order-payment-flow-services-and-flow.md").read_text(encoding="utf-8")
            self.assertIn("## 核心节点处理步骤", svc_flow_text)
            self.assertIn("`[产出]`", svc_flow_text)
            self.assertIn("[OrderDraft](entities/order-draft.md)", svc_flow_text)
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

    def test_validator_warns_on_quality_antipatterns(self) -> None:
        base = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))
        bad_q = copy.deepcopy(base)
        # 1. Mixed deployed services in one box
        bad_q["services"][0]["name"] = "order-service + payment-service"
        # 2. Meaningless StepN label, depth jump (0 -> 2), and redundant iterator-callback phrasing
        bad_q["nodes"][0]["flow"] = [
            {"depth": 0, "tag": "Step1", "text": "先读取上游请求"},
            {"depth": 2, "tag": "内层处理", "text": "在迭代器回调内执行核价"},
        ]
        # 3. Mainline process missing flow
        bad_q["nodes"][3].pop("flow", None)
        # 4. Misleading *Id concept name describing a Map
        bad_q["concepts"].append(
            {
                "id": "c_bad_map_name",
                "cat": "entity",
                "name": "ValidRuleId",
                "alias": "valid_rule_map",
                "source": "internal/rule/index.go",
                "nodes": ["order_draft"],
                "plain": "运行期规则映射表（map[string]*Rule）",
                "desc": "以规则键为索引的内存映射表",
            }
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "quality_warn.json"
            p.write_text(json.dumps(bad_q, ensure_ascii=False), encoding="utf-8")
            res = run_py("validate_flow.py", str(p))
            self.assertEqual(res.returncode, 0, f"质量告警不应阻断退出码:\n{res.stderr}")
            for tok in (
                "appears to mix multiple deployed services",
                "jumps depth 0->2",
                "repeats iterator-callback phrasing",
                "meaningless 'StepN' label",
                "mainline process node inventory_lock missing 'flow'",
                "ends with 'Id' but describes a Map",
            ):
                self.assertIn(tok, res.stdout, f"缺少预期质量告警 '{tok}':\n{res.stdout}")

    def test_single_service_with_embedded_library_repo_does_not_warn_mixed_services(self) -> None:
        base = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))
        spec = copy.deepcopy(base)
        spec["services"][0]["name"] = "order-service"
        spec["services"][0]["repo"] = "services/order-service + libs/payment-client"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "embedded_lib.json"
            p.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            res = run_py("validate_flow.py", str(p))
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertNotIn("appears to mix multiple deployed services", res.stdout)

    def test_spine_and_legend_fallback_to_dark_fg_when_lane_badge_fg_is_white(self) -> None:
        base = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))
        spec = copy.deepcopy(base)
        spec["lanes"][0]["bg"] = "#eff6ff"
        spec["lanes"][0]["badgeBg"] = "#1d4ed8"
        spec["lanes"][0]["badgeFg"] = "#ffffff"
        spec["lanes"][1]["bg"] = "#f0fdf4"
        spec["lanes"][1]["badgeBg"] = "#dcfce7"
        spec["lanes"][1]["badgeFg"] = "#15803d"
        spec["spine"] = [
            {"title": "阶段一", "sub": "深色标签泳道", "lane": spec["lanes"][0]["id"]},
            {"title": "阶段二", "sub": "浅色标签泳道", "lane": spec["lanes"][1]["id"]},
            {"title": "阶段三", "sub": "显式文字色", "lane": spec["lanes"][0]["id"], "fg": "#7c3aed"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "spine_contrast.json"
            out_html = Path(tmp) / "spine_contrast.html"
            p.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            res = run_py("render_flow.py", str(p), str(out_html))
            self.assertEqual(res.returncode, 0, res.stderr)
            html_txt = out_html.read_text(encoding="utf-8")
            self.assertIn('fill="#1d4ed8">阶段一</text>', html_txt)
            self.assertNotIn('fill="#ffffff">阶段一</text>', html_txt)
            self.assertIn('fill="#15803d">阶段二</text>', html_txt)
            self.assertIn('fill="#7c3aed">阶段三</text>', html_txt)
            self.assertNotIn('class="leg-dot" style="background:#ffffff"', html_txt)

    def test_validator_blocks_plaintext_secrets_and_allows_redacted(self) -> None:
        base = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))

        leaked = copy.deepcopy(base)
        leaked["configs"]["promo_rules"]["content"] = (
            '{"dsn":"mongodb://appuser:S3cr3tPass99@10.0.0.8:27017/commerce"}'
        )
        fake_jwt = ".".join(["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9", "payload", "sig"])
        leaked["nodes"][0]["code"] = "Authorization: " + "Bearer " + fake_jwt

        redacted = copy.deepcopy(base)
        redacted["configs"]["promo_rules"]["content"] = (
            '{"dsn":"mongodb://appuser:<redacted>@10.0.0.8:27017/commerce"}'
        )
        redacted["nodes"][0]["code"] = "Authorization: Bearer <redacted>"

        with tempfile.TemporaryDirectory() as tmp:
            p_bad = Path(tmp) / "leaked.json"
            p_bad.write_text(json.dumps(leaked, ensure_ascii=False), encoding="utf-8")
            res_bad = run_py("validate_flow.py", str(p_bad))
            self.assertNotEqual(res_bad.returncode, 0, "明文凭据应当触发硬 ERROR")
            self.assertIn("plaintext credential in connection URI", res_bad.stderr)
            self.assertIn("plaintext Bearer token", res_bad.stderr)

            p_ok = Path(tmp) / "redacted.json"
            p_ok.write_text(json.dumps(redacted, ensure_ascii=False), encoding="utf-8")
            res_ok = run_py("validate_flow.py", str(p_ok))
            self.assertEqual(res_ok.returncode, 0, f"脱敏占位符不应误报:\n{res_ok.stderr}")

    def test_validator_detects_badge_collision_tight_label_and_mode_filtering(self) -> None:
        base = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))

        # 1. Service badge collides with lane badge (ERROR) + tight horizontal edge label (WARN)
        bad_geom = copy.deepcopy(base)
        bad_geom["nodes"][0]["y"] = 152  # svc_order top = 152-36=116, badge y=[105..126] -> overlaps lane_order badge [100..126]
        bad_geom["nodes"][1]["y"] = 152
        bad_geom["edges"][0]["label"] = "超长水平短段连线标签测试文本"
        bad_geom["edges"][0]["points"] = [[274, 367], [340, 367]]

        # 2. standard mode quiets non-milestone process flow warning & intra-service unlabeled edge warning
        std = copy.deepcopy(base)
        std["meta"]["mode"] = "standard"
        std["nodes"][3].pop("flow", None)
        std["nodes"][3].pop("inputs", None)
        std["edges"][0].pop("flow", None)
        std["edges"][0].pop("desc", None)
        std["edges"][0].pop("plain", None)
        std["edges"][0].pop("label", None)  # intra-service (both in svc_order), unlabeled

        # Cross-service edge with no flow/desc/plain still warns
        cross_empty = copy.deepcopy(std)
        cross_empty["edges"][2].pop("flow", None)
        cross_empty["edges"][2].pop("desc", None)
        cross_empty["edges"][2].pop("plain", None)

        with tempfile.TemporaryDirectory() as tmp:
            p_geom = Path(tmp) / "geom.json"
            p_geom.write_text(json.dumps(bad_geom, ensure_ascii=False), encoding="utf-8")
            res_geom = run_py("validate_flow.py", str(p_geom), "--json")
            self.assertNotEqual(res_geom.returncode, 0)
            rep_geom = json.loads(res_geom.stdout)
            self.assertTrue(any("collides with lane badge" in e for e in rep_geom["errors"]), rep_geom)
            self.assertTrue(any("tight for horizontal segment" in w for w in rep_geom["warnings"]), rep_geom)

            p_std = Path(tmp) / "std.json"
            p_std.write_text(json.dumps(std, ensure_ascii=False), encoding="utf-8")
            res_std = run_py("validate_flow.py", str(p_std), "--json")
            self.assertEqual(res_std.returncode, 0, res_std.stdout)
            rep_std = json.loads(res_std.stdout)
            self.assertEqual(rep_std["mode"], "standard")
            self.assertFalse(any("inventory_lock missing 'flow'" in w for w in rep_std["warnings"]), rep_std)
            self.assertFalse(any("e_cart_to_order" in w for w in rep_std["warnings"]), rep_std)

            p_cross = Path(tmp) / "cross.json"
            p_cross.write_text(json.dumps(cross_empty, ensure_ascii=False), encoding="utf-8")
            res_cross = run_py("validate_flow.py", str(p_cross), "--json")
            rep_cross = json.loads(res_cross.stdout)
            self.assertTrue(any("e_order_to_inv" in w for w in rep_cross["warnings"]), rep_cross)

    def test_auto_layout_and_build_atlas_pipeline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_html = Path(tmp) / "logical.html"
            out_layout = Path(tmp) / "logical.layout.json"
            out_md = Path(tmp) / "md-docs"
            res = run_py(
                "build_atlas.py",
                str(LOGICAL_EXAMPLE_SPEC),
                str(out_html),
                "--auto-layout",
                "--write-layout",
                str(out_layout),
                "--skip-verify",
                "--export-md",
                str(out_md),
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            report = json.loads(res.stdout)
            self.assertEqual(report["status"], "rendered")
            self.assertTrue(report["layout"]["applied"])
            self.assertEqual(report["validation"]["mode"], "standard")
            self.assertEqual(report["validation"]["error_count"], 0, report)
            self.assertEqual(report["validation"]["warning_count"], 0, report)
            self.assertTrue(out_html.is_file())
            self.assertTrue(out_layout.is_file())
            self.assertTrue((out_md / "INDEX.md").is_file())

            laid = json.loads(out_layout.read_text(encoding="utf-8"))
            for n in laid["nodes"]:
                for k in ("x", "y", "w", "h"):
                    self.assertIn(k, n)
            fb_edge = next(e for e in laid["edges"] if e["id"] == "e_ledger_to_inv_confirm")
            self.assertGreaterEqual(len(fb_edge.get("points", [])), 4)
            self.assertIn("labelPos", fb_edge)

            # Explicit coordinates preserved when force=False
            sys.path.insert(0, str(SCRIPTS_DIR))
            try:
                import layout_flow
                import validate_flow
            finally:
                sys.path.pop(0)
            explicit_orig = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))
            preserved = layout_flow.layout_spec(explicit_orig, force=False)
            self.assertEqual(preserved["nodes"][0]["x"], explicit_orig["nodes"][0]["x"])
            self.assertEqual(preserved["nodes"][0]["y"], explicit_orig["nodes"][0]["y"])

            # Container + inferred columns + cross-column feedback edge passes with 0 errors/warnings
            mini = {
                "meta": {"title": "容器与自动推导列测试", "mode": "standard"},
                "lanes": [{"id": "l1", "label": "主处理阶段"}],
                "services": [{"id": "s1", "name": "core-svc", "nodes": ["n1", "n2", "n3"]}],
                "nodes": [
                    {"id": "box_c", "entity": "WorkerGroup", "name": "分组容器", "kind": "process", "lane": "l1", "container": True},
                    {"id": "n1", "entity": "IngestReq", "name": "入口", "kind": "entity", "lane": "l1", "parent": "box_c", "plain": "入口请求"},
                    {"id": "n2", "entity": "RuleEval", "name": "规则计算", "kind": "process", "lane": "l1", "parent": "box_c", "plain": "执行规则"},
                    {"id": "n3", "entity": "ResultOut", "name": "输出", "kind": "entity", "lane": "l1", "plain": "最终结果"},
                ],
                "edges": [
                    {"id": "e1", "from": "n1", "to": "n2"},
                    {"id": "e2", "from": "n2", "to": "n3"},
                    {"id": "e3", "from": "n3", "to": "n1", "label": "重试回流", "plain": "失败回流重试"},
                ],
                "concepts": [],
            }
            mini_laid = layout_flow.layout_spec(mini)
            mini_val = validate_flow.validate_spec(mini_laid)
            self.assertTrue(mini_val["valid"], mini_val)
            self.assertEqual(mini_val["warnings"], [], mini_val)

            # build_atlas short-circuits on validation ERROR (exit 1, no HTML created)
            broken_spec = Path(tmp) / "broken.json"
            broken_spec.write_text(json.dumps({"meta": {}, "lanes": [], "nodes": []}), encoding="utf-8")
            broken_html = Path(tmp) / "broken.html"
            res_err = run_py("build_atlas.py", str(broken_spec), str(broken_html), "--skip-verify")
            self.assertEqual(res_err.returncode, 1)
            self.assertEqual(json.loads(res_err.stdout)["status"], "validation_failed")
            self.assertFalse(broken_html.exists())

            # build_atlas returns exit 2 when HTML renders cleanly but browser is unavailable
            unver_html = Path(tmp) / "unver.html"
            res_unver = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "build_atlas.py"),
                    str(LOGICAL_EXAMPLE_SPEC),
                    str(unver_html),
                    "--auto-layout",
                    "--engine",
                    "chrome",
                    "--no-default-paths",
                ],
                capture_output=True,
                text=True,
                check=False,
                env={"PATH": tmp},
            )
            self.assertEqual(res_unver.returncode, 2, res_unver.stdout + res_unver.stderr)
            self.assertEqual(json.loads(res_unver.stdout)["status"], "rendered_unverified")
            self.assertTrue(unver_html.is_file())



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

    def test_find_chrome_platform_fallbacks_and_override(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        try:
            import verify_html
        finally:
            sys.path.pop(0)
        darwin_paths = verify_html.default_chrome_paths(platform_name="darwin", env={"HOME": "/Users/demo"})
        self.assertIn("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", darwin_paths)
        win_paths = verify_html.default_chrome_paths(
            platform_name="win32",
            env={"PROGRAMFILES": r"C:\Program Files", "PROGRAMFILES(X86)": r"C:\Program Files (x86)", "LOCALAPPDATA": r"C:\Users\demo\AppData\Local"},
        )
        self.assertTrue(any(p.endswith("chrome.exe") for p in win_paths), win_paths)
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "fake-chrome"
            fake.write_text("#!/bin/sh\n", encoding="utf-8")
            found = verify_html.find_chrome(allow_default_paths=False, env={"PATH": "", "FLOW_ATLAS_CHROME_BIN": str(fake)})
            self.assertEqual(found, str(fake))

    def test_chrome_engine_without_binary_is_unverified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            html = Path(tmp) / "x.html"
            html.write_text("<html></html>", encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "verify_html.py"), str(html), "--engine", "chrome", "--no-default-paths"],
                capture_output=True, text=True, check=False, env={"PATH": tmp},
            )
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertEqual(json.loads(res.stdout)["status"], "unverified")

    def test_rendered_example_passes_with_playwright_and_chrome_cdp(self) -> None:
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

            # Verify unified build_atlas.py --auto-layout with Playwright on logical example
            logical_html = Path(tmp) / "logical.html"
            res_logical = run_py("build_atlas.py", str(LOGICAL_EXAMPLE_SPEC), str(logical_html), "--auto-layout")
            self.assertEqual(res_logical.returncode, 0, res_logical.stdout + res_logical.stderr)
            rep_logical = json.loads(res_logical.stdout)
            self.assertEqual(rep_logical["status"], "passed")
            self.assertEqual(rep_logical["verify"]["concept_count"], "8")
            self.assertTrue(rep_logical["verify"]["hud_checked"])

            # Verify single-process pure-stdlib Chrome CDP engine using Playwright's Chromium binary
            probe = subprocess.run(
                [sys.executable, "-c", "from playwright.sync_api import sync_playwright\nwith sync_playwright() as p: print(p.chromium.executable_path)"],
                capture_output=True, text=True, check=False,
            )
            chrome_exe = probe.stdout.strip().splitlines()[0] if probe.stdout.strip() else ""
            if chrome_exe and Path(chrome_exe).is_file():
                cdp_shot = Path(tmp) / "cdp.png"
                res_cdp = run_py(
                    "verify_html.py", str(logical_html),
                    "--engine", "chrome", "--chrome-bin", chrome_exe, "--screenshot", str(cdp_shot),
                )
                self.assertEqual(res_cdp.returncode, 0, res_cdp.stdout + res_cdp.stderr)
                rep_cdp = json.loads(res_cdp.stdout)
                self.assertEqual(rep_cdp["engine"], "chrome-cdp")
                self.assertTrue(rep_cdp["hud_checked"])
                self.assertEqual(rep_cdp["concept_count"], "8")
                self.assertTrue(cdp_shot.is_file())

            broken = Path(tmp) / "broken.html"
            broken.write_text(out_html.read_text(encoding="utf-8").replace("<script>", "<script>throw new Error('boom');", 1), encoding="utf-8")
            res_bad = run_py("verify_html.py", str(broken), "--engine", "playwright")
            self.assertEqual(res_bad.returncode, 1, res_bad.stdout)
            self.assertTrue(any("boom" in r for r in json.loads(res_bad.stdout)["reasons"]))

    def test_hidden_tab_open_large_configref_renders_toolbar_and_passes_runtime(self) -> None:
        spec = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))
        large_json = json.dumps({f"key_{i}": {"enabled": True, "threshold": i * 10} for i in range(20)}, indent=2)
        spec.setdefault("configs", {})["large_demo_cfg"] = {
            "title": "Large Demo Config",
            "source": "demo/config.json",
            "verifiedAt": "2026-12-12",
            "content": large_json,
        }
        spec["logicExplainers"] = [
            {
                "id": "tab-first",
                "tab": "Tab 1",
                "tldr": "First tab summary",
                "demos": [],
            },
            {
                "id": "tab-second",
                "tab": "Tab 2",
                "tldr": "Second hidden tab with open large configRef",
                "demos": [
                    {
                        "title": "Demo with open large configRef",
                        "foldableConfigs": [{"configRef": "large_demo_cfg", "open": True}],
                    }
                ],
            },
        ]
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "hidden_open.spec.json"
            html_path = Path(tmp) / "hidden_open.html"
            spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")

            val_res = run_py("validate_flow.py", str(spec_path), "--json")
            self.assertEqual(val_res.returncode, 0, val_res.stdout + val_res.stderr)
            val_json = json.loads(val_res.stdout)
            self.assertTrue(any("non-first hidden tab" in w for w in val_json["warnings"]))

            ren_res = run_py("render_flow.py", str(spec_path), str(html_path))
            self.assertEqual(ren_res.returncode, 0, ren_res.stdout + ren_res.stderr)
            html_text = html_path.read_text(encoding="utf-8")
            self.assertIn('<div class="cfg-tools" style="display:none"></div>', html_text)
            self.assertIn('<div class="cfg-tree-wrap" style="display:none"></div>', html_text)

            if _playwright_ready():
                ver_res = run_py("verify_html.py", str(html_path), "--engine", "playwright", "--check-modals")
                self.assertEqual(ver_res.returncode, 0, ver_res.stdout + ver_res.stderr)
                ver_json = json.loads(ver_res.stdout)
                self.assertEqual(ver_json["status"], "passed")
                self.assertTrue(ver_json["modal_checked"])
                self.assertTrue(ver_json["modal_check"]["node_modal_ok"])
                self.assertTrue(ver_json["modal_check"]["logic_modal_ok"])

    def test_strict_config_use_ref_diagram_type_and_long_token_warning(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        try:
            import layout_flow
            import validate_flow
        finally:
            sys.path.pop(0)

        # 1. layout_spec defaults meta.diagramType = "flow" and preserves explicit values
        logical = json.loads(LOGICAL_EXAMPLE_SPEC.read_text(encoding="utf-8"))
        logical["meta"].pop("diagramType", None)
        laid = layout_flow.layout_spec(logical)
        self.assertEqual(laid["meta"].get("diagramType"), "flow")

        custom = copy.deepcopy(logical)
        custom["meta"]["diagramType"] = "custom-flow"
        self.assertEqual(layout_flow.layout_spec(custom)["meta"].get("diagramType"), "custom-flow")

        # 2. uses[kind=config].ref pointing to a concept id (not in configs{}) fails by default, passes with opt-in flag
        spec = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))
        spec["concepts"].append(
            {
                "id": "cfg_concept_only",
                "cat": "config",
                "name": "LocalOnlyCfg",
                "plain": "仅概念未进顶层 configs 的测试配置",
                "source": "demo/local.yaml",
                "nodes": [spec["nodes"][0]["id"]],
                "desc": "测试用概念配置",
                "code": "k: v",
            }
        )
        spec["nodes"][0]["flow"] = [
            {
                "depth": 0,
                "tag": "读取配置",
                "text": "读取本地配置并核对 services/order/internal/handler/checkout_validator.go:120 与 https://example.org/docs/very-long-reference-path-for-testing",
                "uses": [{"kind": "config", "ref": "cfg_concept_only", "op": "读", "note": "读取测试开关"}],
            }
        ]
        strict_res = validate_flow.validate_spec(spec)
        self.assertFalse(strict_res["valid"])
        self.assertTrue(any("points to a concept id" in e for e in strict_res["errors"]), strict_res["errors"])

        compat_res = validate_flow.validate_spec(spec, allow_concept_config_ref=True)
        self.assertTrue(compat_res["valid"], compat_res["errors"])
        # Plain file paths and https URLs must not trigger long non-breaking token warnings
        self.assertFalse(any("long non-breaking token" in w for w in compat_res["warnings"]), compat_res["warnings"])

        # 3. Long packed non-breaking token triggers warning in flow text and uses note
        spec_long = copy.deepcopy(spec)
        spec_long["nodes"][0]["flow"][0]["uses"][0]["ref"] = next(iter(spec_long["configs"].keys()))
        spec_long["nodes"][0]["flow"][0]["uses"][0]["note"] = (
            "1100/1200→%%slot_banner%%/%%slot_insert%%/%%slot_gif%%/%%slot_capture%%"
        )
        long_res = validate_flow.validate_spec(spec_long)
        self.assertTrue(long_res["valid"], long_res["errors"])
        self.assertTrue(any("long non-breaking token" in w for w in long_res["warnings"]), long_res["warnings"])

        # 4. CLI --allow-concept-config-ref matches Python API
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "concept_cfg_ref.json"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            cli_strict = run_py("validate_flow.py", str(sp))
            self.assertEqual(cli_strict.returncode, 1)
            cli_compat = run_py("validate_flow.py", str(sp), "--allow-concept-config-ref")
            self.assertEqual(cli_compat.returncode, 0, cli_compat.stdout + cli_compat.stderr)

    def test_stage_detail_cards_render_and_validate(self) -> None:
        """Lanes with stage-detail fields render clickable badges/spine buttons and validate nodeRef."""
        sys.path.insert(0, str(SCRIPTS_DIR))
        try:
            import _geom
            import render_flow
            import validate_flow
        finally:
            sys.path.pop(0)

        spec = json.loads(EXAMPLE_SPEC.read_text(encoding="utf-8"))
        # 1. Backward compatibility: minimal lanes have no detail and keep baseline badge width
        minimal_lane = copy.deepcopy(spec["lanes"][0])
        self.assertFalse(_geom.has_lane_detail(minimal_lane))
        min_w = _geom.lane_badge_rect(minimal_lane)[2]

        # 2. Enrich lane with stage-detail fields
        spec["spine"] = [
            {
                "title": "阶段1 · 订单处理",
                "sub": "校验 → 状态更新",
                "lane": spec["lanes"][0]["id"],
            }
        ]
        spec["lanes"][0].update(
            {
                "stageCode": "阶段1",
                "subtitle": "从请求入参到订单落库",
                "plain": "完成订单入参校验与规则匹配。",
                "inputs": "OrderRequest 原始请求",
                "outputs": "OrderDraft 已校验草稿",
                "source": "order/service.go",
                "flow": [
                    {
                        "depth": 0,
                        "tag": "校验",
                        "text": "校验请求并调用 ValidateOrder(OrderRequest) → OrderDraft",
                        "nodeRef": spec["nodes"][0]["id"],
                        "uses": [
                            {
                                "kind": "config",
                                "ref": next(iter(spec["configs"].keys())),
                                "op": "读",
                                "note": "读取订单校验规则",
                            }
                        ],
                    }
                ],
                "pseudocode": "草稿 ← ValidateOrder(OrderRequest)\n返回 草稿",
                "details": ["所有校验失败均快速返回错误码"],
            }
        )
        self.assertTrue(_geom.has_lane_detail(spec["lanes"][0]))
        detailed_w = _geom.lane_badge_rect(spec["lanes"][0])[2]
        self.assertGreater(detailed_w, min_w)
        long_lane = copy.deepcopy(minimal_lane)
        long_lane["label"] = "阶段1 · 订单校验与落库"
        long_min_w = _geom.lane_badge_rect(long_lane)[2]
        long_lane["plain"] = "完成订单入参校验。"
        self.assertEqual(_geom.lane_badge_rect(long_lane)[2], long_min_w + 24)

        res = validate_flow.validate_spec(spec)
        self.assertTrue(res["valid"], res["errors"])

        with tempfile.TemporaryDirectory() as tmp:
            out_html = Path(tmp) / "stage_detail.html"
            render_flow.render_spec(spec, out_html, plain=True, quiet=True)
            html = out_html.read_text(encoding="utf-8")
            self.assertIn('class="lane-box" data-lane-id=', html)
            self.assertIn('class="lane-badge" data-lane-id=', html)
            self.assertIn('class="spine-detail-btn" data-open-lane=', html)
            self.assertIn("initStageCards", html)
            self.assertIn("renderLaneModal", html)
            self.assertIn("showLaneOverviewCard", html)
            self.assertIn("linkifyDomContainer", html)
            self.assertIn('class="q-field-type">${linkifyText(f[1] || "")}', html)

        # 3. Invalid lane flow[].nodeRef is rejected
        bad_spec = copy.deepcopy(spec)
        bad_spec["lanes"][0]["flow"][0]["nodeRef"] = "nonexistent_node_id"
        bad_res = validate_flow.validate_spec(bad_spec)
        self.assertFalse(bad_res["valid"])
        self.assertTrue(
            any("nodeRef references unknown node" in e for e in bad_res["errors"]),
            bad_res["errors"],
        )


if __name__ == "__main__":
    unittest.main()
