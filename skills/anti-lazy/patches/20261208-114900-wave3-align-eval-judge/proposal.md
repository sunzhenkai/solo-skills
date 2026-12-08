# Proposal: 将 anti-lazy/evals/cases.yaml 中非标准 judge: rubric 对齐为 judge: llm

- **Target**: `skills/anti-lazy/evals/cases.yaml`
- **Risk**: low（仅对齐评估元数据枚举）

## Problem
`anti-lazy/evals/cases.yaml` 有 5 条用例使用 `judge: rubric`，不符合仓库统一枚举 `{deterministic, llm}`。

## Changes
- 将 5 处 `judge: rubric` 改为 `judge: llm`。

## Verification
- `python3 -m unittest discover -s tests -p 'test_*.py'`
