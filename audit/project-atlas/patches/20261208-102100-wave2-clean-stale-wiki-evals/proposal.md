# Proposal: 清理 project-atlas evals 中的过时 wiki-data 硬编码

- **Target**: `skills/project-atlas/evals/cases.yaml`
- **Risk**: low（仅同步评估用例术语为「既有知识库」）

## Problem
`skills/project-atlas/evals/cases.yaml` 仍残留 3 处过时的 `wiki-data` 硬编码，与正文「既有知识库」解耦契约不一致。

## Changes
- 将 `evals/cases.yaml` 中的 `wiki-data` 统一改为「既有知识库」。

## Verification
- `python3 -m unittest discover -s skills/project-atlas/tests -p 'test_*.py'`
- `make check-names && make check-style`
