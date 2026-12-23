# 新增可运行的行为案例

- target: skills/session-wrap
- mode: update
- patch: 20261223-135406-add-behavior-cases
- risk: low
- status: proposed

## Intent

新增 `evals/behavior.json`，由仓级 `scripts/run_behavior_evals.py` 驱动真实 agent CLI 并做确定性检查。非目标：不改 skill 正文，不删现有契约测试。

## Conflict check

none

## Rationale

现有测试只核对正文文字，无法证明 agent 真的照做；案例覆盖该 skill 最贵的几个停点与边界。

## Files

- skills/session-wrap/evals/behavior.json

## Validation

- `change.patch` 对改后文件反向 `git apply --check --recount -R`
- 仓级全量测试（Python 3.13 与 3.11）、`make check-names`、`make check-style`
- 行为评测（claude）：3 条案例通过
