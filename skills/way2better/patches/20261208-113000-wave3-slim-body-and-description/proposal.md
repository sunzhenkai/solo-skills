# Proposal: 精简 way2better 常驻 description 并压实 SKILL.md 冗余详表

- **Target**: `skills/way2better/SKILL.md`
- **Risk**: low（去除与两份 reference 重复的细节铺陈与 description 括号枚举，保留全部流程与契约）

## Problem
`way2better/SKILL.md` 达 8,158 B 且 `description` 达 170 字（括号枚举 6 层阶梯名），与两份 `references/` 存在表层重复。

## Changes
1. 精简 `description` 至 ~112 字（去除括号内 6 层阶梯枚举，保留全部触发词）。
2. 压缩「定位与相邻 Skill 边界」、五类场景表、L1–L6 阶梯表与第 5 步路由的重复散文，细则保留在两份 reference。

## Verification
- `python3 -m unittest discover -s skills/way2better/tests -p 'test_*.py'`
- `make check-style`
