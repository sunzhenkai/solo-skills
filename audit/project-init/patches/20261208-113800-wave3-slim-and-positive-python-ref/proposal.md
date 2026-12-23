# Proposal: 精简 project-init 描述与正文，并将 python-api.md 高频禁令句改为正向表述

- **Target**:
  - `skills/project-init/SKILL.md`
  - `skills/project-init/references/python-api.md`
- **Risk**: low（文档去易过期版本标、正向化改写与精简，不改变任何技术栈选择与门禁语义）

## Problem
1. `description` 含易过期的 `v1` 字样，正文「交付摘要」含「方案是否已经用户确认」机械回显，正文 7,153 B 可进一步压实。
2. `references/python-api.md` 禁令词密度达 3.2/KB（40 处），触发强化版 `check_output_style.py` 告警。

## Changes
1. 移除 `description` 中的 `v1`，压缩 `SKILL.md` 冗余散文并移除交付摘要中的机械确认回显。
2. 将 `references/python-api.md` 中 18 处可正向表达的「不要」改写为正向行为句（保留所有安全与选层硬约束），将禁令词密度降至 2.0/KB 以下。

## Verification
- `python3 -m unittest discover -s skills/project-init/tests -p 'test_*.py'`
- `make check-style`
