# Proposal: 精简 wiki-data 常驻 description 与 SKILL.md 冗余表述

- **Target**: `skills/wiki-data/SKILL.md`
- **Risk**: low（缩短 description 与主文重复散文，保留全部契约与不变量）

## Problem
`wiki-data/SKILL.md` 达 7,391 B，`description` 达 189 字，部分规则与表格表述偏长。

## Changes
1. 将 `description` 从 189 字精简至 ~126 字，保留全部核心触发词。
2. 压实「非目标」「阶段表」「核心不变量」措辞，压至 ~6.4 KB，完整保留所有契约断言。

## Verification
- `python3 -m unittest discover -s skills/wiki-data/tests -p 'test_*.py'`
- `make check-style`
