# Proposal: 精简 project-atlas/SKILL.md 冗余表述压至 6.4 KB 以内

- **Target**: `skills/project-atlas/SKILL.md`
- **Risk**: low（紧缩冗余散文，完整保留全部契约断言）

## Problem
`project-atlas/SKILL.md` 达 7,632 B，部分固定说明与 `references/` 重复。

## Changes
- 压实「建立与渐进扩充」「代码变动后的自愈」与联动表述，压至 ~6.3 KB。

## Verification
- `python3 -m unittest discover -s skills/project-atlas/tests -p 'test_*.py'`
