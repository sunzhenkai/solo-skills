# Proposal: 为 skill-upgrader 补齐声明式评估用例 evals/cases.yaml

- **Target**: `skills/skill-upgrader/evals/cases.yaml` (new)
- **Risk**: low（新增声明式 evals 案例，不改运行正文）

## Problem
`skills/skill-upgrader` 缺少 `evals/cases.yaml`，无法纳入全仓 `test_evals_structure.py` 与人工/agent 行为回归基线。

## Changes
- 新增 `skills/skill-upgrader/evals/cases.yaml`，覆盖 basic / core / failure / boundary 四类真实行为契约案例，均采用合法 `judge` 枚举（`deterministic` / `llm`）。

## Verification
- `python3 -m unittest discover -s tests -p 'test_*.py'`
- `make check-names && make check-style`
