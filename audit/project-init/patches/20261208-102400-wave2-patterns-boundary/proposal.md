# Proposal: 在 project-init 补充与 project-patterns 的协作边界

- **Target**: `skills/project-init/SKILL.md`
- **Risk**: low（补一行相邻边界说明）

## Problem
`project-init` 未说明与 `project-patterns` 的分工边界，用户在新建项目并同时需要应用集成模式时缺少清晰衔接。

## Changes
- 在「范围」一节补充 `project-patterns` 负责跨项目通用的功能/集成模式卡，可在脚手架就绪后按需叠加。

## Verification
- `python3 -m unittest discover -s skills/project-init/tests -p 'test_*.py'`
- `make check-names && make check-style`
