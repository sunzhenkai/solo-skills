# Proposal: 补齐 way2ship 两轮止损、可观测分支保护判据、脏主工作区唯一默认与节间去重

- **Target**: `skills/way2ship/SKILL.md`
- **Risk**: low（收紧安全默认、补止损条件并去重）

## Problem
1. 第 1 节验证失败「回退或重查直至收敛」缺少两轮无新证据止损，存在死循环风险。
2. 第 2 节分支保护判据缺少可观测检查方式与无法核实时的安全默认。
3. 脏默认分支主工作区无重叠改动时给两条路径未定唯一默认，且未说明 `stash pop` 冲突兜底。
4. 第 3 节与第 2 节重复度高，且 L49「读取并遵守 `commit-push`」与后半句「按内联推进」表述矛盾。

## Changes
1. 第 1 节补充两轮无新证据止损规则。
2. 第 2 节明确分支保护的可观测核实方式（权限不足或无法核实时按有保护处理，安全默认推送并提 MR/PR），以及无重叠脏主工作区的唯一默认（优先临时集成 worktree，纯本地再回退 `stash → merge → pop` 且 pop 冲突保留 stash 停下）。
3. 第 3 节精简与第 2 节的重复表述，理顺先读取 `commit-push`、遇冲突再展开冲突细则的口径。

## Verification
- `python3 -m unittest discover -s skills/way2ship/tests -p 'test_*.py'`
- `make check-names && make check-style`
