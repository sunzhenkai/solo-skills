# Proposal: 修复 anti-lazy 豁免句矛盾、补全同类重扫写边界与 way2fix/way2better 出口

- **Target**: `skills/anti-lazy/SKILL.md`
- **Risk**: low（消歧与写范围护栏）

## Problem
1. L11 同时写「不涉及改文件」与「常规小改」，字面自相矛盾。
2. L27 与 L63 要求「全量重扫同类遗漏 / 同步闭环」，缺少不得未经确认越权改写未授权兄弟文件的护栏。
3. L13 升格出口缺少 `way2fix` 与 `way2better` 边界说明。

## Changes
1. L11 改为「单步确定性问答、信息完整且仅涉及单点显式小改（无需多点核对或改契约行为）的常规任务」。
2. L13 补充 `way2fix` 与 `way2better` 的分工出口。
3. L27 与 L63 补充只读全量重扫、超出已授权范围的兄弟文件列出清单经确认后再改的护栏。

## Verification
- `python3 -m unittest discover -s skills/anti-lazy/tests -p 'test_*.py'`
- `make check-names && make check-style`
