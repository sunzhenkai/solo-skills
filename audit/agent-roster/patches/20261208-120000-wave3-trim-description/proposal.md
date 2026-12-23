# Proposal: 精简 agent-roster 常驻 description

- **Target**: `skills/agent-roster/SKILL.md`
- **Risk**: low（仅精简 description，完整保留全部触发词与门禁锁）

## Problem
`agent-roster` 的 `description` 达 147 字，可精简至 ~112 字以降低常驻上下文负担。

## Changes
- 精简 `description` 至 ~112 字，保留 `Role`、`Endpoint`、`Stage`、`多 agent 工作流`、`agent-roster-flow` 等全部触发词。

## Verification
- `python3 -m unittest discover -s skills/agent-roster/tests -p 'test_*.py'`
- `make check-style`
