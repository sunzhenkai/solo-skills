# 为超 300 行 reference 补充顶部紧凑目录（Phase 2）

- target: skills/project-init
- mode: update
- patch: 20261223-215500-phase2-long-ref-toc
- risk: low
- status: proposed

## Intent

为 `references/frontend.md`（332 行）与 `references/python-api.md`（310 行）顶部新增单行紧凑 Markdown 锚点目录，不改动既有章节内容与锚点。

非目标：不改写公共契约或业务脚本；不触碰仓外项目或 `skill-upgrader`。

## Conflict check

无冲突；仅在引言后插入单行目录，无外链，不影响既有契约测试。

## Rationale

提升长 reference 的按需跳转与检索效率。

## Files

- skills/project-init/references/frontend.md
- skills/project-init/references/python-api.md

## Validation

- `git apply --check --recount -R` 反向可应用校核通过
- 全仓 29 组单元测试（含 `tests/test_behavior_evals.py`）、`make check-names`、`make check-style`、`git diff --check`
- 公开仓隐私扫描通过
