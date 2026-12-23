# 为超 300 行 page-types.md 补充顶部紧凑目录（Phase 2）

- target: skills/wiki-data
- mode: update
- patch: 20261223-215500-phase2-long-ref-toc
- risk: low
- status: proposed

## Intent

为 `references/page-types.md`（304 行）顶部新增单行紧凑 Markdown 锚点目录（覆盖 Frontmatter、坑与排查模式、实体 vs 概念、项目 Atlas 入口、模板、链接），不改动既有内容。

非目标：不改写公共契约或业务脚本；不触碰仓外项目或 `skill-upgrader`。

## Conflict check

无冲突；仅在引言后插入单行目录，无外链。

## Rationale

提升长页面类型规范文档的按需定位效率。

## Files

- skills/wiki-data/references/page-types.md

## Validation

- `git apply --check --recount -R` 反向可应用校核通过
- 全仓 29 组单元测试（含 `tests/test_behavior_evals.py`）、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
