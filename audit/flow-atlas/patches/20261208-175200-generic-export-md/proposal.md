# Proposal: 通用化改造 `export_md.py`（移除特定知识库 ingest manifest 耦合）

- **时间**：2026-12-08
- **目标**：移除 `scripts/export_md.py` 中面向私有/特定 wiki ingest 接口的 `manifest.json`（`space_id`、`archive_folder`、`mode`、`target_path`、`on_conflict`、`hints`）与强制 2~4 级 `--domain` 参数，改造为平台无关的独立 Markdown 文档包导出器。
- **变更范围**：
  - `scripts/export_md.py`：改为 `--prefix`（可选）与 `--link-style md|wiki`（默认标准相对链接），输出 `INDEX.md` + `entities/<slug>.md` + 主题综合页。
  - `SKILL.md`、`README.md`、`evals/cases.yaml`、`tests/test_flow_atlas.py`：同步更新命令示例、评审标准与端到端断言。
