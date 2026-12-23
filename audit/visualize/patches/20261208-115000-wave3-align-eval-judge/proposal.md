# Proposal: 将 visualize/evals/cases.yaml 中非标准 judge: qualitative 对齐为 judge: llm

- **Target**: `skills/visualize/evals/cases.yaml`
- **Risk**: low（仅对齐评估元数据枚举）

## Problem
`visualize/evals/cases.yaml` 有 2 条用例使用 `judge: qualitative`，不符合仓库统一枚举 `{deterministic, llm}`。

## Changes
- 将 2 处 `judge: qualitative` 改为 `judge: llm`。

## Verification
- `python3 -m unittest discover -s tests -p 'test_*.py'`
