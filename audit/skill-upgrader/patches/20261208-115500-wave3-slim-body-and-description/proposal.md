# Proposal: 精简 skill-upgrader 常驻 description 与 SKILL.md 冗余节

- **Target**: `skills/skill-upgrader/SKILL.md`
- **Risk**: low（精简非锁定散文与 description，完整保留全部门禁与锁定句）

## Problem
`skill-upgrader/SKILL.md` 达 7,664 B，`description` 达 170 字，隐私/安全与模式说明存在轻度重复。

## Changes
- 精简 `description` 至 ~116 字（保留 `skill-evolver`/`evolve`/`patches/` 等核心触发词），压实非锁定段落至 ~6.6 KB。

## Verification
- `python3 -m unittest discover -s skills/skill-upgrader/tests -p 'test_*.py'`
- `make check-style`
