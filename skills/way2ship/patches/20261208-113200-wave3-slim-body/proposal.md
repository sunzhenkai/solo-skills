# Proposal: 精简 way2ship/SKILL.md 重复表述压至 6.8 KB 以内

- **Target**: `skills/way2ship/SKILL.md`
- **Risk**: low（去重压实正文，所有自动闭环与高风险硬闸原样保留）

## Problem
`way2ship/SKILL.md` 达 8,110 B（贴近 8KB 线），第 2 节与第 3 节仍存在表述冗余。

## Changes
- 紧缩入口分诊、第 1–3 节与交付汇报的重复措辞，压至 ~6.7 KB，全部硬闸与契约断言原样保留。

## Verification
- `python3 -m unittest discover -s skills/way2ship/tests -p 'test_*.py'`
- `make check-style`
