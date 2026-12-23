# Proposal: 收紧 way2better 改 Skill 确认门、前置 references 指针并补齐落地校验闭环

- **Target**: `skills/way2better/SKILL.md`
- **Risk**: low（文档门禁收紧与指针前置）

## Problem
1. L72「修改或演进已有 Skill 必须有明确要求或多次证据」把「明确要求」与「多次证据」用「或」并列，可能误导 agent 凭多次证据绕过用户确认。
2. `friction-diagnosis.md` 与 `leverage-and-routing.md` 指针位置靠后，第 1/3/5 步开头易漏读。
3. 第 5 步缺少 git 动作授权隔离与落地检查失败时的自修/回退闭环。

## Changes
1. 明确修改已有 Skill 必须经用户明确确认，结构性演进同时要求多次真实执行证据。
2. 在第 1、3、5 步前置对应的 `references/` 指针。
3. 在第 5 步补充 git 提交/推送/合入授权隔离与检查失败自修或回退要求。

## Verification
- `python3 -m unittest discover -s skills/way2better/tests -p 'test_*.py'`
- `make check-names && make check-style`
