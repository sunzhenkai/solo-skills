# 为超 300 行 spec-schema.md 补充顶部紧凑目录（Phase 2）

- target: skills/flow-atlas
- mode: update
- patch: 20261223-215500-phase2-long-ref-toc
- risk: low
- status: proposed

## Intent

为 `references/spec-schema.md`（327 行）顶部新增单行紧凑 Markdown 锚点目录（覆盖档位模式、顶层结构、字段说明各子节及伪代码规范），不改动既有契约内容。

非目标：不改写公共契约或业务脚本；不触碰仓外项目或 `skill-upgrader`。

## Conflict check

无冲突；仅在引言后插入单行目录，无外链。

## Rationale

提升长 schema 参考文档的按需定位效率。

## Files

- skills/flow-atlas/references/spec-schema.md

## Validation

- `git apply --check --recount -R` 反向可应用校核通过
- 全仓 29 组单元测试（含 `tests/test_behavior_evals.py`）、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
