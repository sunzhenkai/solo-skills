# Proposal: 对齐 agent-api-access 版本懒触发语义并补充与 project-init 的边界

- **Target**:
  - `skills/project-patterns/SKILL.md`
  - `skills/project-patterns/references/agent-api-access.md`
- **Risk**: low（文档内部一致与相邻边界补齐，无契约变更）

## Problem
1. `references/agent-api-access.md:31` 仍写「agent 会话首次操作前比对并直接覆盖升级」，与 `references/agent-api-ops.md:18-22` 的响应头 `X-Patterns-Version` 懒触发 + 确认后升级口径冲突。
2. `project-patterns/SKILL.md` 与 `project-init` 缺少双向分工一句。

## Changes
1. 在 `SKILL.md` 补充与 `project-init` 的分工边界。
2. 在 `references/agent-api-access.md:31` 对齐 `agent-api-ops.md` 的 `X-Patterns-Version` 响应头懒触发与确认后升级规则。

## Verification
- `python3 -m unittest discover -s skills/project-patterns/tests -p 'test_*.py'`
- `make check-names && make check-style`
