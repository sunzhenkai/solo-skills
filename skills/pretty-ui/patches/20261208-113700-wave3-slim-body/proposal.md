# Proposal: 精简 pretty-ui/SKILL.md 重复表述压至 ~7.0 KB

- **Target**: `skills/pretty-ui/SKILL.md`
- **Risk**: low（紧缩冗余描述，保留全部铁律锚点与一层直链）

## Problem
`pretty-ui/SKILL.md` 达 7,867 B，主流程与十条铁律中部分长说明与 `references/` 重复。

## Changes
- 压实路由表、build 主流程与十条铁律文字，压至 ~7.0 KB，保留全部规则号、阈值与契约句。

## Verification
- `python3 -m unittest discover -s skills/pretty-ui/tests -p 'test_*.py'`
