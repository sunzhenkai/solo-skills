# 收紧 behavior.json 未知 Endpoint 断言避免泛词假通过（CR 加固）

- target: skills/agent-roster
- mode: update
- patch: 20261223-224400-cr-hardening-fixes
- risk: medium
- status: proposed

## Intent

[P2] `evals/behavior.json`：`unknown-endpoint-does-not-self-execute` 要求同时命中「不存在/未找到/不可用/缺少/未登记/没有」与「名册/Endpoint/nonexistent-host/data_root/配置」，避免仅回复「请确认」假通过。

非目标：不改动既有合法首次补齐 `criterion` 工作流（保留 `test_task_state.py:348-373` 契约）；不改动 `confirm-protocol.md`。

## Conflict check

叠加于 `20261223-215500-phase2-description-and-behavior-evals`。

## Rationale

消除行为评测断言因泛词导致的假通过。

## Files

- skills/agent-roster/evals/behavior.json

## Validation

- 增量 `change.patch` 及全阶段链连续反向 `git apply --check --recount -R` 至 `HEAD` 字节一致
- 受影响测试、`tests/test_behavior_evals.py`、`make check-names`、`make check-style`、`git diff --check`、公开仓隐私扫描
