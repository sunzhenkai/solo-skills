# Proposal: 精简 agent-docs 常驻 description 与 SKILL.md 冗余表述

- **Target**: `skills/agent-docs/SKILL.md`
- **Risk**: low（缩短 description 与第 4 步剪枝准则散文，完整保留所有核心概念锚点）

## Problem
`agent-docs/SKILL.md` 达 7,036 B，`description` 达 158 字，第 4 步可进一步精炼至 6.4 KB 以内。

## Changes
- 将 `description` 精简至 ~118 字，压缩第 3–4 步重复句式，完整保留所有契约概念锚点。

## Verification
- `python3 -m unittest discover -s skills/agent-docs/tests -p 'test_*.py'`
- `make check-style`
