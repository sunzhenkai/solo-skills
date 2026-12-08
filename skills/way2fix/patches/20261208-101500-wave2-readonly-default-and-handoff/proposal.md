# Proposal: 明确 way2fix 仅报症状默认只读、第 4 步快路径与交付下游衔接

- **Target**: `skills/way2fix/SKILL.md`
- **Risk**: low（明确默认只读与下游衔接，保持全部契约）

## Problem
1. 用户仅报告症状或报错、未明确要求直接改代码时，L14 未给出「默认先只读排查交付方案」的唯一安全默认。
2. 第 4 步举一反三未区分「只给方案」与「孤立手误快路径」。
3. 交付节缺少本地改动未提交提醒及转 `session-wrap` / `way2better` 的出口。

## Changes
1. 在「边界与协作」明确仅报症状未点名改代码时默认先只读排查并交付方案，经确认后再落盘。
2. 在第 4 步补充只读方案边界与单点孤立手误快路径。
3. 在「交付」补充未提交状态提醒及 `commit-push` / `session-wrap` / `way2better` 衔接提示。

## Verification
- `python3 -m unittest discover -s skills/way2fix/tests -p 'test_*.py'`
- `make check-names && make check-style`
