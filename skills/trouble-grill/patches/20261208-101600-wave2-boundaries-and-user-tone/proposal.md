# Proposal: 补齐 trouble-grill 与 way2fix/way2better 双向边界并区分台账标签与用户措辞

- **Target**: `skills/trouble-grill/SKILL.md`
- **Risk**: low（协作边界对齐与输出去黑话）

## Problem
1. L11 未将简单问题与根因坐实后的修复明确指回 `way2fix`，也缺少向 `way2better` 升级系统性防再犯的指针。
2. L46 要求全程对用户带 `[weak]` 等英文标签，与全局面向用户说白话的约定冲突。

## Changes
1. 在顶部边界补充 `way2fix`（简单问题与坐实后最小修复）和 `way2better`（系统性摩擦机制升级）的双向衔接。
2. 将 L46 拆分为「假设板与落盘记录强制带英文等级标签」与「面向用户对话用自然中文表达置信度，仅 `confirmed` 才称根因」。

## Verification
- `python3 -m unittest discover -s skills/trouble-grill/tests -p 'test_*.py'`
- `make check-names && make check-style`
