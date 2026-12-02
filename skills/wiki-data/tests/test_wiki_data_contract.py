"""wiki-data：本地文档 wiki 的契约与边界。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import lint_wiki  # noqa: E402


class ContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        cls.layout = (ROOT / "references" / "layout.md").read_text(encoding="utf-8")
        cls.types = (ROOT / "references" / "page-types.md").read_text(encoding="utf-8")
        cls.ingest = (ROOT / "references" / "ingest.md").read_text(encoding="utf-8")
        cls.query = (ROOT / "references" / "query.md").read_text(encoding="utf-8")
        cls.lint = (ROOT / "references" / "lint.md").read_text(encoding="utf-8")
        cls.organize = (ROOT / "references" / "organize.md").read_text(encoding="utf-8")
        cls.archive = (ROOT / "references" / "archive-reopen.md").read_text(encoding="utf-8")

    def test_frontmatter_name_matches_directory(self) -> None:
        self.assertIn("name: wiki-data", self.skill)
        self.assertEqual(ROOT.name, "wiki-data")

    def test_default_project_workspace_is_docs_wiki(self) -> None:
        self.assertIn("{PROJECT_ROOT}/docs/wiki", self.skill)
        self.assertIn("{PROJECT_ROOT}/docs/wiki", self.layout)
        self.assertEqual(lint_wiki.parse_args([]).wiki_root, Path("docs/wiki"))
        self.assertEqual(lint_wiki.parse_args(["custom/wiki"]).wiki_root, Path("custom/wiki"))

    def test_reference_and_script_exist(self) -> None:
        for rel in (
            "references/layout.md",
            "references/page-types.md",
            "references/ingest.md",
            "references/query.md",
            "references/lint.md",
            "references/organize.md",
            "references/archive-reopen.md",
            "scripts/lint_wiki.py",
            "agents/openai.yaml",
        ):
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_no_runtime_service_dependency(self) -> None:
        self.assertIn("不依赖 llmwiki 服务、MCP 或 SQLite", self.skill)
        self.assertIn("仅适用于本地 Markdown wiki 工作区", self.skill)
        self.assertIn("不启动 llmwiki 应用", self.skill)
        self.assertNotIn("Call the MCP", self.skill)
        self.assertNotIn(".llmwiki/index.db", self.skill)
        self.assertIn("工作区只含纯 Markdown 目录", self.skill)

    def test_raw_is_readonly(self) -> None:
        self.assertIn("`raw/` 只读", self.skill)
        self.assertIn("不编辑 `raw/`", self.skill)

    def test_init_requires_confirm(self) -> None:
        init = self.skill.split("## `init`", 1)[1].split("## ", 1)[0]
        self.assertIn("必须先获得确认", init)
        self.assertIn("未确认则停止", init)
        self.assertIn("必须先获得确认", self.layout)
        self.assertIn("未确认则停止", self.layout)

    def test_phases_are_named(self) -> None:
        for phase in ("guide", "init", "ingest", "query", "archive", "reopen", "organize", "lint"):
            self.assertIn(f"`{phase}`", self.skill)

    def test_archive_reopen_preserves_history_and_current_query_boundary(self) -> None:
        for field in ("archived_at", "archive_reason", "superseded_by"):
            self.assertIn(field, self.types)
            self.assertIn(field, self.archive)
        self.assertIn("保留原路径", self.archive)
        self.assertIn("确认后再写", self.archive)
        self.assertIn("重新核实", self.archive)
        self.assertIn("归档与重开记录", self.archive)
        self.assertIn("当前知识未覆盖，仅有历史记录", self.query)
        self.assertIn("「已归档」表", self.lint)
        for code in ("archive_metadata_invalid", "archived_reference"):
            self.assertIn(code, self.lint)
        self.assertIn("experience.status", self.archive)
        self.assertIn("ledger.status", self.archive)

    def test_trusted_knowledge_loop_is_deterministic(self) -> None:
        self.assertIn("业务文档默认写入 `{WIKI_ROOT}/wiki/`", self.skill)
        self.assertIn("业务文档默认保存到 `{WIKI_ROOT}/wiki/`", self.layout)
        for field in ("sources", "origin", "captured_at", "content_hash", "aliases"):
            self.assertIn(field, self.types)
        for code in (
            "frontmatter_invalid",
            "source_invalid",
            "ambiguous_link",
            "index_stale",
            "description_missing",
        ):
            self.assertIn(code, self.lint)
        self.assertIn("--check-index", self.query)
        self.assertIn("文件系统", self.query)
        self.assertIn("原替代页关系", self.archive)
        self.assertIn("归档页不再产生 `review_overdue`", self.archive)
        self.assertIn("stats", self.lint)
        self.assertIn("生命周期与健康统计", self.layout)

    def test_handoff_boundaries(self) -> None:
        self.assertIn("原 `project-spec-mirror` 已下线", self.skill)
        self.assertNotIn("archive/skills/", self.skill)
        self.assertIn("project-atlas", self.skill)
        self.assertIn("project-explore", self.skill)
        self.assertIn("用户明确要求查证原因时交给 `trouble-grill`", self.skill)

    def test_atlas_boundary_and_integration(self) -> None:
        self.assertIn("先由 `project-atlas` 更新当前系统事实", self.skill)
        self.assertIn("不转成 wiki 的 `entity` / `concept` / `synthesis` 正文", self.ingest)
        self.assertIn("链接仅作导航，不替代 `sources`", self.types)
        self.assertIn("query 保持只读，不自动创建 Atlas", self.query)
        self.assertIn("以重新核实的代码和 Atlas 为准", self.query)
        self.assertIn("交给 `project-explore` 的 `ask / explore` 取证", self.query)
        self.assertIn("query 自身不读业务源码", self.query)
        self.assertIn("ExplorationBrief、持久化建议和 Atlas 回执", self.ingest)
        self.assertIn("不把这些交接内容视为已批准写入或替代 `sources`", self.ingest)

    def test_trouble_grill_records_use_existing_page_types(self) -> None:
        self.assertIn("用户明确要求归档 `trouble-grill` 记录时", self.ingest)
        self.assertIn("wiki/sources/", self.ingest)
        self.assertIn("wiki/synthesis/", self.ingest)
        self.assertIn("只有 `confirmed` 假设可写成根因", self.ingest)
        for field in ("锚点", "证据等级", "用户输入", "dead-end", "验证盲区", "回退条件"):
            self.assertIn(field, self.ingest)

    def test_context_ingest_extracts_and_lists_before_writing(self) -> None:
        for term in ("当前对话", "自动提取", "知识", "主题", "经验", "踩坑", "操作", "决策", "状态", "对比", "综合", "问答"):
            self.assertIn(term, self.ingest)
        self.assertIn("自动仅指候选提取与保存计划", self.ingest)
        self.assertIn("写盘仍遵守范围确认与隐私门禁", self.ingest)
        self.assertIn("`purpose.md` 的范围和后续复用价值", self.ingest)
        self.assertIn("先向用户展示**归档列表**，再按列表摄入", self.ingest)
        self.assertIn("归档列表即保存计划", self.ingest)
        self.assertIn("保存价值（未来用于什么）", self.ingest)
        self.assertIn("不纳入项及理由", self.ingest)
        self.assertIn("候选 `type`", self.ingest)
        self.assertIn("新建 / 更新 / 合并目标", self.ingest)
        self.assertIn("上下文证据", self.ingest)
        self.assertIn("归档列表即本次写入范围", self.ingest)
        self.assertIn("写盘前完成", self.ingest)

    def test_privacy_gate(self) -> None:
        self.assertIn("摄入前做隐私自查", self.skill)
        self.assertIn("<REDACTED>", self.skill)
        self.assertIn("<REDACTED>", self.ingest)

    def test_log_contract(self) -> None:
        self.assertIn("## [YYYY-MM-DD] action | description", self.skill)
        self.assertIn("仅追加", self.skill)

    def test_typed_plural_directories(self) -> None:
        self.assertIn("wiki/entities/", self.layout)
        self.assertIn("应用复数目录名", self.layout)
        self.assertIn("不是 `entity/`", self.layout)

    def test_entity_concept_split(self) -> None:
        self.assertIn("概念标题保持中性", self.types)
        self.assertIn("渐进披露", self.types)

    def test_experience_and_ledger_contract(self) -> None:
        for path in ("wiki/experiences/", "wiki/ledgers/"):
            self.assertIn(path, self.layout)
            self.assertIn(path, self.types)
        for field in ("适用场景", "证据", "边界与失效条件", "last_verified"):
            self.assertIn(field, self.types)
        self.assertIn("当前状态", self.types)
        self.assertIn("纠正历史也追加新条目", self.ingest)
        self.assertIn("业务台账与操作日志分离", self.skill)

    def test_query_reads_pages_and_preserves_status(self) -> None:
        self.assertIn("references/query.md", self.skill)
        self.assertIn("页面全文才是回答依据", self.query)
        self.assertIn("status: draft", self.query)
        self.assertIn("当前状态", self.query)
        self.assertIn("wiki 尚未覆盖", self.query)

    def test_confidence_and_freshness_are_distinct(self) -> None:
        for field in ("confidence: high | medium | low", "last_verified", "review_after"):
            self.assertIn(field, self.types)
        self.assertIn("证据强度", self.types)
        self.assertIn("复审", self.types)
        self.assertIn("主张级", self.query)
        self.assertIn("页面级高置信度不能覆盖主张级低置信度", self.query)
        self.assertIn("不等于已经证伪", self.query)
        for code in ("confidence_invalid", "verification_missing", "date_invalid", "review_overdue"):
            self.assertIn(code, self.lint)

    def test_experience_supports_prevention_and_reuse(self) -> None:
        for section in ("触发信号", "预防与处理", "验证方式"):
            self.assertIn(section, self.types)
            self.assertIn(section, self.ingest)
            self.assertIn(section, self.query)
        self.assertIn("相似任务执行前查经验", self.skill)
        self.assertIn("执行前预检", self.query)
        self.assertIn("未检索到匹配经验", self.query)
        self.assertIn("只有「验证方式」已有对应结果和来源时才改为 `validated`", self.ingest)

    def test_pitfalls_are_searchable_by_symptom_and_generalize(self) -> None:
        self.assertIn("kind: practice | pitfall | pattern", self.types)
        self.assertIn("「现象 → 根因」", self.types)
        self.assertIn("检索坑以它为主要入口", self.types)
        for section in ("误判与弯路", "最短判别", "复发记录"):
            self.assertIn(section, self.types)
            self.assertIn(section, self.ingest)
        self.assertIn("同一个坑再次出现时，在原页「复发记录」追加", self.ingest)
        self.assertIn("根因未坐实的坑页保持 `status: draft`", self.ingest)
        self.assertIn("去掉专名后仍成立的规律在归档列表中标为模式候选", self.ingest)
        self.assertIn("排查时按现象查坑", self.skill)
        self.assertIn("排查开始或卡住时，用现象词", self.query)
        self.assertIn("把「最短判别」排在检查项第一位", self.query)
        self.assertIn("## 归纳排查模式", self.organize)
        self.assertIn("至少两个活跃的 `kind: pitfall` 页", self.organize)
        self.assertIn("有新实例按其「最短判别」命中并验证，再改为 `validated`", self.organize)
        for code in ("kind_invalid", "symptoms_missing", "pattern_instances_insufficient"):
            self.assertIn(code, self.lint)

    def test_corrections_and_deprecated_knowledge_keep_history(self) -> None:
        self.assertIn("已更正", self.ingest)
        self.assertIn("替代页链接", self.ingest)
        self.assertIn("`deprecated` 只作历史参考", self.query)
        self.assertIn("时效缺口", self.query)

    def test_phase_loaded_on_demand(self) -> None:
        self.assertIn("只读该阶段详情", self.skill)
        self.assertIn("其它 reference 等用到时再读", self.skill)
        self.assertIn("references/layout.md", self.skill)
        self.assertIn("references/organize.md", self.skill)

    def test_guide_and_init_live_in_layout(self) -> None:
        self.assertIn("## `guide`", self.layout)
        self.assertIn("真实 `ls`", self.layout)
        self.assertIn("只建上述纯 Markdown 骨架", self.layout)
        guide = self.skill.split("## `guide`", 1)[1].split("## ", 1)[0]
        self.assertNotIn("缺哪个就说哪个", guide)

    def test_organize_procedure_lives_in_reference(self) -> None:
        organize = self.skill.split("## `organize`", 1)[1].split("## ", 1)[0]
        self.assertNotIn("只描述 lint 实际报出的目录", organize)
        self.assertIn("只描述 lint 实际报出的目录", self.organize)
        self.assertIn("确认前不改", self.organize)


if __name__ == "__main__":
    unittest.main()
