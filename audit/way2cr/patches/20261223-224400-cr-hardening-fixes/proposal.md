# 收紧 behavior.json 断言避免假失败与过宽匹配（CR 加固）

- target: skills/way2cr
- mode: update
- patch: 20261223-224400-cr-hardening-fixes
- risk: medium
- status: proposed

## Intent

[P2] `evals/behavior.json`：`clean-repo-with-no-diff-stops` 的 `not_match` 收紧为分级条目行（避免误杀「无 P0/P1 问题」等合法解释），拆分干净态与范围询问两条独立 `match` 断言。

非目标：不改动既有合法首次补齐 `criterion` 工作流（保留 `test_task_state.py:348-373` 契约）；不改动 `confirm-protocol.md`。

## Conflict check

叠加于 `20261223-215500-phase2-openai-yaml-and-behavior-evals`。

## Rationale

消除新增行为评测用例的假失败与假通过陷阱。

## Files

- skills/way2cr/evals/behavior.json

## Validation

- 增量 `change.patch` 及全阶段链连续反向 `git apply --check --recount -R` 至 `HEAD` 字节一致
- 受影响测试、`tests/test_behavior_evals.py`、`make check-names`、`make check-style`、`git diff --check`、公开仓隐私扫描
