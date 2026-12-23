# Proposal: 精简 role-review 描述并将 388 B 的 severity.md 内联回 SKILL.md

- **Target**:
  - `skills/role-review/SKILL.md`
  - `skills/role-review/references/severity.md` (deleted)
- **Risk**: low（消除过度拆分并精简常驻描述，SKILL.md 仍仅 ~4.3 KB）

## Problem
1. `references/severity.md` 仅 388 B（3 行定义）却是每轮 `mode=review` 必查规则，单独一文件增加一次无必要的文件读取。
2. `description` 达 158 字，列举全部 10 个岗位名占用常驻预算。

## Changes
1. 将 `severity.md` 的 Blocker / Major / Minor-Suggestion 定义直接内联进 `SKILL.md`「流程」末尾，并删除 `references/severity.md`。
2. 将 `description` 压至 ~106 字（保留全部触发分支与岗位评审核心词）。

## Verification
- `python3 -m unittest discover -s skills/role-review/tests -p 'test_*.py'`
- `make check-style`
