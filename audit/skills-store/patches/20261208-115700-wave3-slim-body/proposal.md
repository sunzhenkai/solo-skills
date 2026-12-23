# Proposal: 精简 skills-store/SKILL.md 重复表述压至 6.8 KB 以内

- **Target**: `skills/skills-store/SKILL.md`
- **Risk**: low（紧缩重复步骤描述，完整保留所有安全门禁与测试锚点）

## Problem
`skills-store/SKILL.md` 达 7,584 B，工作流总览与后续分步章节存在轻度重复。

## Changes
- 压实工作流、待审目录定位、豁免说明与同步关系节至 ~6.7 KB，完整保留所有测试契约句。

## Verification
- `python3 -m unittest discover -s skills/skills-store/tests -p 'test_*.py'`
- `bash skills/skills-store/scripts/audit-skill.sh skills/skills-store`
