# Proposal: 精简 project-explore/SKILL.md 重复指针段与冗余触发示例压至 6.6 KB 以内

- **Target**: `skills/project-explore/SKILL.md`
- **Risk**: low（删重复段与触发示例，保留全部锁定门禁句与经验回灌契约）

## Problem
`project-explore/SKILL.md` 达 7,150 B，末尾含重复的「各阶段详情」节与 5 行触发示例（已前置 `references/phases.md` 指针）。

## Changes
- 删除重复的「各阶段详情」节与「触发示例」节，保留完整「经验回灌」与门禁锁，压至 ~6.6 KB。

## Verification
- `python3 -m unittest discover -s skills/project-explore/tests -p 'test_*.py'`
