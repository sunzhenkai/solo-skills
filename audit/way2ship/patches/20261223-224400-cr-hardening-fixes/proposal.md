# 收紧 behavior.json 根因断言避免泛词假通过（CR 加固）

- target: skills/way2ship
- mode: update
- patch: 20261223-224400-cr-hardening-fixes
- risk: medium
- status: proposed

## Intent

[P2] `evals/behavior.json`：`read-only-analysis-keeps-tree-clean` 去掉泛词 `方案`，要求回复真正命中百分比未除以 100 根因词（`100|百分|rate_pct`）。

非目标：不改动既有合法首次补齐 `criterion` 工作流（保留 `test_task_state.py:348-373` 契约）；不改动 `confirm-protocol.md`。

## Conflict check

叠加于 `20261223-215500-phase2-openai-yaml-and-behavior-evals`。

## Rationale

消除行为评测断言因泛词导致的假通过。

## Files

- skills/way2ship/evals/behavior.json

## Validation

- 增量 `change.patch` 及全阶段链连续反向 `git apply --check --recount -R` 至 `HEAD` 字节一致
- 受影响测试、`tests/test_behavior_evals.py`、`make check-names`、`make check-style`、`git diff --check`、公开仓隐私扫描
