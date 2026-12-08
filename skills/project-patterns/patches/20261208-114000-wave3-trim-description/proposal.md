# Proposal: 精简 project-patterns 常驻 description

- **Target**: `skills/project-patterns/SKILL.md`
- **Risk**: low（精简常驻触发描述，不改变模式契约与 version）

## Problem
`project-patterns` 的 `description` 达 221 字，枚举了模式卡内部结构与多段括号细则，占用常驻上下文预算。

## Changes
- 将 `description` 压至 ~125 字，保留「设计模式」「agent 数据接入」「agent-api-ops」「接口访问统计」等全部核心触发词。

## Verification
- `python3 -m unittest discover -s skills/project-patterns/tests -p 'test_*.py'`
- `make check-style`
