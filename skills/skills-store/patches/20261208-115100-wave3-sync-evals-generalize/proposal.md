# Proposal: 泛化 skills-store/evals/cases.yaml 旧同步路径并补齐 remove 确认用例

- **Target**: `skills/skills-store/evals/cases.yaml`
- **Risk**: low（同步 evals 与 Wave 0 泛化正文一致）

## Problem
`skills-store/evals/cases.yaml` 仍残留旧个人仓路径（`agents/skills/`、`scripts/agents/sync.sh`、`dotf agents -c`），且缺少 `remove` 前确认删除范围的评估用例。

## Changes
1. 泛化 `third-party-not-canonical` 与 `this-repo-sync-no-reaudit` 表述，去掉旧同步脚本与私有 CLI 名称。
2. 新增 `remove-requires-scope-and-confirm` 用例对齐 Wave 0 补齐的 `remove` 门禁。

## Verification
- `python3 -m unittest discover -s skills/skills-store/tests -p 'test_*.py'`
- `python3 -m unittest discover -s tests -p 'test_*.py'`
